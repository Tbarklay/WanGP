"""Builds a long sleep video (about an hour) from finished Obi clips and a few calm music takes.

Usage (from the WanGP folder, after the clips and the music are rendered):
    python obi_shorts/tools/sleep_video.py obi_shorts/silent_night_sleep_order.txt \
        --audio obi_shorts/output/obi_silent_night/obi_silent_night_song_PICK.wav \
                obi_shorts/output/obi_silent_night/obi_silent_night_inst_a.wav \
                obi_shorts/output/obi_silent_night/obi_silent_night_inst_b.wav \
        --title "Silent Night Christmas Lullabies" --minutes 60

The order file lists clips one per line as <shot list name>:<shot number> (for example obi_silent_night:05), or as
a path to a video file; blank lines and lines starting with # are skipped. The newest clip of that shot in
obi_shorts/output/<shot list name>/ is used.

What it does:
  1. Every clip is slowed down (--slow 2 = half speed) with motion interpolation, so the slow motion stays smooth,
     scaled to 1080p and darkened a touch (--darken), so nothing in a sleep video is bright.
  2. All clips are cross-faded into one "cycle" (--dissolve seconds between clips).
  3. The cycle is repeated until the video is at least --minutes long (it always ends at the end of a cycle, so
     put the calmest sleeping shot last in the order file).
  4. The music: the first take given to --audio (the sung one) plays only during the first --sung-minutes; after
     that the other takes (instrumentals) take turns. Takes cross-fade into each other (--audio-fade), every take is
     levelled to --loudness LUFS, the whole hour gently gets quieter (--quieter dB by the end), and it fades out.
No goodbye card and no intro card: a sleep video ends quietly.

Writes obi_shorts/final/<title as file name>.mp4. Work files go to obi_shorts/output/_sleep_work/ (safe to delete).
--interp blend is much faster than the default mci motion interpolation, if mci is too slow on a machine.
"""
import argparse
import glob
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tool(name):
    local = os.path.join(os.path.dirname(ROOT), name + (".exe" if os.name == "nt" else ""))
    return local if os.path.isfile(local) else name


def run(cmd):
    print(" ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd)[:400])
    subprocess.run([str(c) for c in cmd], check=True)


def duration(path):
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout
    return float(out)


def resolve(line):
    if os.path.isfile(line):
        return line
    m = re.fullmatch(r"([\w-]+):(\d+)", line)
    if not m:
        sys.exit(f"Can't read the order line '{line}': use <shot list name>:<shot number> or a file path")
    name, no = m.group(1), int(m.group(2))
    folder = os.path.join(ROOT, "output", name)
    found = glob.glob(os.path.join(folder, f"{name}_beatcut_{no:02d}*")) or \
        glob.glob(os.path.join(folder, f"{name}_clip_{no:02d}*"))
    if not found:
        sys.exit(f"No clip for shot {no} of {name} in {folder}")
    return max(found, key=os.path.getmtime)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("order", help="text file listing the clips in order")
    parser.add_argument("--audio", nargs="+", required=True, help="the sung take first, then the instrumental takes")
    parser.add_argument("--title", required=True, help="video title, also used for the file name")
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--sung-minutes", type=float, default=15, help="the sung take only plays in this first part")
    parser.add_argument("--slow", type=float, default=2.0, help="how much slower the clips play (2 = half speed)")
    parser.add_argument("--dissolve", type=float, default=3.0, help="cross-fade between clips, seconds")
    parser.add_argument("--audio-fade", type=float, default=4.0, help="cross-fade between music takes, seconds")
    parser.add_argument("--loudness", type=float, default=-18, help="each music take is levelled to this (LUFS)")
    parser.add_argument("--quieter", type=float, default=3.0, help="dB quieter at the end than at the start")
    parser.add_argument("--darken", type=float, default=0.03, help="brightness taken off every clip (0 = none)")
    parser.add_argument("--interp", choices=["mci", "blend"], default="mci", help="slow-motion frame interpolation")
    parser.add_argument("--size", default="1920x1080")
    args = parser.parse_args()

    lines = [l.strip() for l in open(args.order, encoding="utf-8")]
    clips = [resolve(l) for l in lines if l and not l.startswith("#")]
    if len(clips) < 2:
        sys.exit("The order file needs at least two clips")
    width, height = (int(x) for x in args.size.split("x"))
    work = os.path.join(ROOT, "output", "_sleep_work")
    os.makedirs(work, exist_ok=True)

    # 1. slow, smooth, 1080p, a touch darker. Interpolate at the clip's own small size (fast), then scale up.
    out_fps = 30
    interp = (f"minterpolate=fps={out_fps * args.slow:g}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
              if args.interp == "mci" else f"minterpolate=fps={out_fps * args.slow:g}:mi_mode=blend")
    slow = []
    for i, clip in enumerate(clips):
        out = os.path.join(work, f"slow_{i:03d}.mp4")
        if not (os.path.isfile(out) and os.path.getmtime(out) > os.path.getmtime(clip)):
            vf = (f"{interp},setpts={args.slow}*PTS,fps={out_fps},"
                  f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},"
                  f"eq=brightness=-{args.darken},setsar=1,format=yuv420p")
            run([tool("ffmpeg"), "-y", "-i", clip, "-an", "-vf", vf, "-c:v", "libx264", "-preset", "medium",
                 "-crf", "18", out])
        slow.append(out)

    # 2. one cycle: every clip cross-faded into the next
    lengths = [duration(s) for s in slow]
    d = min(args.dissolve, min(lengths) / 3)
    chains, prev, offset = [], "0:v", lengths[0] - d
    for i in range(1, len(slow)):
        chains.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={d}:offset={offset:.3f}[x{i}]")
        prev, offset = f"x{i}", offset + lengths[i] - d
    cycle = os.path.join(work, "cycle.mp4")
    cmd = [tool("ffmpeg"), "-y"]
    for s in slow:
        cmd += ["-i", s]
    run(cmd + ["-filter_complex", ";".join(chains), "-map", f"[{prev}]", "-c:v", "libx264", "-preset", "medium",
               "-crf", "19", "-pix_fmt", "yuv420p", "-g", "60", cycle])
    cycle_len = duration(cycle)

    # 3. repeat the cycle (the same file again and again, so a stream copy is safe) to at least --minutes
    repeats = max(1, math.ceil(args.minutes * 60 / cycle_len))
    total = repeats * cycle_len
    listing = os.path.join(work, "cycles.txt")
    with open(listing, "w", encoding="utf-8") as f:
        f.write(f"file '{os.path.abspath(cycle).replace(os.sep, '/')}'\n" * repeats)
    video = os.path.join(work, "video.mp4")
    run([tool("ffmpeg"), "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", video])
    print(f"Cycle {cycle_len / 60:.1f} min x {repeats} = {total / 60:.1f} min")

    # 4. the music playlist: the sung take only in the first part, then the instrumentals take turns
    rest = args.audio[1:] or args.audio[:1]
    takes = [(a, duration(a)) for a in args.audio]
    lens = dict(takes)
    playlist, t, k = [], 0.0, 0
    while t < total + args.audio_fade + 5:
        if t < args.sung_minutes * 60:
            choice = args.audio[k % len(args.audio)]
        else:
            choice = rest[k % len(rest)]
        playlist.append(choice)
        t += lens[choice] - args.audio_fade
        k += 1
    print(f"Music: {len(playlist)} takes")
    cmd, chains = [tool("ffmpeg"), "-y"], []
    for i, a in enumerate(playlist):
        cmd += ["-i", a]
        chains.append(f"[{i}:a]loudnorm=I={args.loudness}:TP=-2:LRA=11,aresample=48000,"
                      f"aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
    prev = "a0"
    for i in range(1, len(playlist)):
        chains.append(f"[{prev}][a{i}]acrossfade=d={args.audio_fade}:c1=tri:c2=tri[m{i}]")
        prev = f"m{i}"
    fade = 15.0
    chains.append(f"[{prev}]atrim=0:{total:.2f},volume='pow(10,-{args.quieter}*t/{total:.2f}/20)':eval=frame,"
                  f"afade=t=out:st={total - fade:.2f}:d={fade}[out]")
    music = os.path.join(work, "music.m4a")
    run(cmd + ["-filter_complex", ";".join(chains), "-map", "[out]", "-c:a", "aac", "-b:a", "192k", music])

    final = os.path.join(ROOT, "final")
    os.makedirs(final, exist_ok=True)
    out = os.path.join(final, re.sub(r"[^\w-]+", "_", args.title).strip("_").lower() + ".mp4")
    run([tool("ffmpeg"), "-y", "-i", video, "-i", music, "-map", "0:v", "-map", "1:a", "-c", "copy",
         "-movflags", "+faststart", "-shortest", out])
    print(f"Wrote {out} ({duration(out) / 60:.1f} min)")


if __name__ == "__main__":
    main()
