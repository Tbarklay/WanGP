"""Turns an episode's rendered images and narration clips into the finished video.

Usage (from the WanGP folder, after the overnight render):
    python stories/tools/assemble_episode.py stories/debt_hunter/ep01_account_opened.md
    python stories/tools/assemble_episode.py stories/debt_hunter/ep01_account_opened.md --music path/to/music.mp3

Each image stays on screen for its narration plus a short pause, with a slow zoom or pan.
Writes stories/<series>/final/<ep>.mp4 and <ep>.srt (captions to upload to YouTube).
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_episode import parse_beats, parse_ui, same_image, section_beats, spoken
import ui_overlay

WIDTH, HEIGHT, FPS = 1920, 1080, 30
PAUSE = 0.35            # silence after each narration line
MUSIC_VOLUME = 0.05     # background music level under the narrator (about 6 dB quieter than 0.10)
LOUDNESS = "loudnorm=I=-14:TP=-1.5:LRA=11"   # YouTube's playback loudness, so the narrator is not quiet
MOVES = ["zoom_in", "pan_right", "zoom_out", "pan_left"]


def tool(name):
    local = os.path.join("ffmpeg_bins", name + (".exe" if os.name == "nt" else ""))
    if os.path.isfile(local):
        return local
    found = shutil.which(name)
    if found is None:
        sys.exit(f"{name} not found. Launch WanGP once (it downloads ffmpeg) or install ffmpeg.")
    return found


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"ffmpeg failed:\n{result.stderr[-2000:]}")


def duration(path):
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def newest(folder, stem):
    # the stem must not run on into more digits: beat 10 is not beat 100-109
    files = [f for f in glob.glob(os.path.join(folder, stem + "*")) if not f.endswith((".json", "_clean.wav"))
             and not os.path.basename(f)[len(stem):len(stem) + 1].isdigit()]
    return max(files, key=os.path.getmtime) if files else None


def voice_clip(folder, stem):
    """The newest narration clip, or its trimmed version when that is up to date: after review_voices.py the
    newest clip is the chosen <ep>_vo_NN_pick.wav, so its <ep>_vo_NN_pick_clean.wav is used."""
    raw = newest(folder, stem)
    if raw is None:
        return None
    clean = os.path.splitext(raw)[0] + "_clean.wav"
    return clean if os.path.isfile(clean) and os.path.getmtime(clean) >= os.path.getmtime(raw) else raw


def motion(move, frames):
    """zoompan expressions for one slow camera move over the whole shot. Only used when OpenCV is missing:
    zoompan moves in whole pixels, so slow pans and zooms shake. render_motion() below is the smooth version."""
    t = f"(on/{max(frames - 1, 1)})"
    if move == "zoom_in":
        z, x, y = f"1+0.12*{t}", "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    elif move == "zoom_out":
        z, x, y = f"1.12-0.12*{t}", "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    elif move == "pan_right":
        z, x, y = "1.12", f"(iw-iw/zoom)*{t}", "(ih-ih/zoom)/2"
    else:
        z, x, y = "1.12", f"(iw-iw/zoom)*(1-{t})", "(ih-ih/zoom)/2"
    return (f"scale={WIDTH * 2}:{HEIGHT * 2}:force_original_aspect_ratio=increase,crop={WIDTH * 2}:{HEIGHT * 2},"
            f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p")


def render_motion(image, move, frames, out):
    """The slow camera move as a smooth clip: every frame is placed with sub-pixel precision (OpenCV warpAffine,
    bicubic) and the move eases in and out, so pans and zooms glide instead of shaking. Returns False if OpenCV
    is not installed (the zoompan fallback is used then)."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return False
    src = cv2.imread(image)
    if src is None:
        return False
    # cover-crop the picture to the frame size
    h, w = src.shape[:2]
    s = max(WIDTH / w, HEIGHT / h)
    src = cv2.resize(src, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    h, w = src.shape[:2]
    src = src[(h - HEIGHT) // 2:(h - HEIGHT) // 2 + HEIGHT, (w - WIDTH) // 2:(w - WIDTH) // 2 + WIDTH]
    zoom = 0.10
    enc = subprocess.Popen([tool("ffmpeg"), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset",
                            "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(frames):
        t = i / max(frames - 1, 1)
        t = t * t * (3 - 2 * t)                       # ease in and out
        if move == "zoom_in":
            z, fx, fy = 1 + zoom * t, 0.5, 0.5
        elif move == "zoom_out":
            z, fx, fy = 1 + zoom * (1 - t), 0.5, 0.5
        elif move == "pan_right":
            z, fx, fy = 1 + zoom, t, 0.5
        else:
            z, fx, fy = 1 + zoom, 1 - t, 0.5
        ox, oy = (WIDTH - WIDTH / z) * fx, (HEIGHT - HEIGHT / z) * fy
        m = np.float32([[z, 0, -ox * z], [0, z, -oy * z]])
        enc.stdin.write(cv2.warpAffine(src, m, (WIDTH, HEIGHT), flags=cv2.INTER_CUBIC,
                                       borderMode=cv2.BORDER_REFLECT).tobytes())
    enc.stdin.close()
    return enc.wait() == 0


def srt_time(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def caption_chunks(text, max_chars=42):
    chunks, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > max_chars:
            chunks.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return chunks + [line] if line else chunks


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script", help="episode script (.md)")
    parser.add_argument("--music", help="background music file, looped under the narration (not used any more: "
                                        "the episodes go out without music, see stories/CLAUDE.md)")
    parser.add_argument("--test", action="store_true", help="assemble the --test render")
    parser.add_argument("--beats", help="only these beats, e.g. 1-107, for a shorter cut from the same render")
    parser.add_argument("--compilation", choices=["first", "next"],
                        help="a version for joining episodes into one long video: drops the 'Next time on...' ending; "
                             "'next' also drops the cold open, so episode 2 follows episode 1 smoothly")
    parser.add_argument("--name", help="output name for a --beats cut, e.g. ep01_day1 (default: <ep>_cut)")
    args = parser.parse_args()

    series = os.path.dirname(args.script)
    ep = os.path.basename(args.script).split("_")[0] + ("_test" if args.test else "")
    beats = parse_beats(args.script)[:3] if args.test else parse_beats(args.script)
    out_name = ep
    if args.compilation:
        drop = {b[0] for b in beats if b[2].startswith("Next time on")}
        if args.compilation == "next":
            drop |= section_beats(args.script, "Cold open")
        beats = [b for b in beats if b[0] not in drop]
        out_name = args.name or ep + "_comp"
    if args.beats:
        from build_episode import parse_beat_list
        wanted = parse_beat_list(args.beats)
        beats = [b for b in beats if b[0] in wanted]
        out_name = args.name or ep + "_cut"
    rendered = os.path.join(series, "output", ep)
    work = os.path.join(series, "output", ep + "_segments")
    final_dir = os.path.join(series, "final")
    os.makedirs(work, exist_ok=True)
    os.makedirs(final_dir, exist_ok=True)

    segments, captions, clock, missing, last_image = [], [], 0.0, [], None
    ui_specs = parse_ui(args.script)
    ui_dir = os.path.join(work, "ui")
    os.makedirs(ui_dir, exist_ok=True)
    for i, (no, prompt, narration) in enumerate(beats):
        narration = spoken(narration)[1]
        image = last_image if same_image(prompt) else newest(rendered, f"{ep}_img_{no:02d}")
        last_image = image or last_image
        voice = voice_clip(rendered, f"{ep}_vo_{no:02d}")
        if image is None or voice is None:
            missing.append(no)
            continue
        length = duration(voice) + PAUSE
        frames = max(1, round(length * FPS))
        length = frames / FPS   # whole frames, so sound and picture stay in step across all segments
        # Uncompressed audio in the segments: AAC adds a little padding to every segment, which builds
        # up over an episode and puts the narration behind the pictures. It is compressed once at the end.
        segment = os.path.join(work, f"seg_{no:02d}.mkv")
        # System, status and ranking windows: exact text drawn over the picture, revealed line by line
        ui_inputs, ui_chain, video = [], "", "[v]"
        if no in ui_specs:
            steps = ui_overlay.render(ui_specs[no], ui_dir, f"{no:03d}")
            for path in steps:
                ui_inputs += ["-loop", "1", "-i", path]
            ui_chain = ";" + ui_overlay.filter_chain(steps, length, 2, base="[v0]", out="[v]")
            video = "[v0]"
        move = MOVES[i % len(MOVES)]
        moving = os.path.join(work, f"move_{no:02d}.mp4")
        if render_motion(image, move, frames, moving):
            picture, chain = ["-i", moving], "format=yuv420p"
        else:
            picture, chain = ["-loop", "1", "-i", image], motion(move, frames)
        run([tool("ffmpeg"), "-y", *picture, "-i", voice, *ui_inputs,
             "-filter_complex", f"[0:v]{chain}{video}{ui_chain};"
                                f"[1:a]aresample=48000,apad=whole_dur={length:.3f}[a]",
             "-map", "[v]", "-map", "[a]", "-frames:v", str(frames), "-t", f"{length:.3f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", segment])
        segments.append(segment)

        chunks = caption_chunks(narration)
        speech = length - PAUSE
        words = sum(len(c.split()) for c in chunks)
        start = clock
        for chunk in chunks:
            end = start + speech * len(chunk.split()) / words
            captions.append((start, end, chunk))
            start = end
        clock += length
        print(f"  beat {no:02d}: {length:.1f}s")

    if missing:
        print(f"WARNING: beats {missing} have no image or narration yet and were left out")
    if not segments:
        sys.exit(f"Nothing to assemble in {rendered}")

    listing = os.path.join(work, f"segments_{out_name}.txt")
    with open(listing, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.abspath(s)}'\n" for s in segments)
    joined = os.path.join(work, f"joined_{out_name}.mkv")
    run([tool("ffmpeg"), "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", joined])

    out = os.path.join(final_dir, f"{out_name}.mp4")
    if args.music:
        run([tool("ffmpeg"), "-y", "-i", joined, "-stream_loop", "-1", "-i", args.music,
             "-filter_complex", f"[1:a]volume={MUSIC_VOLUME},afade=t=out:st={max(clock - 3, 0):.2f}:d=3[m];"
                                f"[0:a][m]amix=inputs=2:duration=first:normalize=0,{LOUDNESS}[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out])
    else:
        run([tool("ffmpeg"), "-y", "-i", joined, "-af", LOUDNESS, "-c:v", "copy",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])

    with open(os.path.join(final_dir, f"{out_name}.srt"), "w", encoding="utf-8") as f:
        for n, (start, end, text) in enumerate(captions, 1):
            f.write(f"{n}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n\n")
    print(f"Wrote {out} ({clock / 60:.1f} minutes) and its captions {out_name}.srt")


if __name__ == "__main__":
    main()
