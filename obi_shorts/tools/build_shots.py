"""Builds WanGP batches for animated Obi shorts: 3D references, keyframes, then animated clips.

Usage (from the WanGP folder):
    python obi_shorts/tools/build_shots.py refs                              # 3D versions of Obi and the farmer
    python obi_shorts/tools/build_shots.py keyframes obi_shorts/test_shots.md
    python obi_shorts/tools/build_shots.py animate obi_shorts/test_shots.md   # after the keyframes are rendered
    python obi_shorts/tools/build_shots.py song obi_shorts/obi_farm_parade.md # 3 takes of the song, if the list has lyrics
        (add --seconds 180 for the length, --timbre <channel voice file> for the Reference Timbre, --takes 12,
         and --instrumental for vocal-free takes of the same tune)
    python obi_shorts/tools/build_shots.py sfx obi_shorts/obi_five_ducks.md   # 3 takes of each sound effect, if any

Optional per shot, on lines after its [motion: ...] line:
    `[count: 3]`    a big number 3 pops up on screen during the shot
    `[count: 1-4]`  1, 2, 3, 4 pop up one after another, spread over the shot (counting animals arriving)
    `[sfx: quack]`  plays the sound effect "quack" at the start of the shot; `[sfx: quack @2.5]` 2.5 s into it
    `[voice: doctor @0.4]` plays the spoken line "doctor" there, with the song turned down under it
    `[sing]`  lets the characters' mouths move in this shot (off by default: nobody mouths along unless asked)
    `[lipsync: doctor]`  animates this shot with InfiniteTalk so the character's mouth moves to that spoken line
    `[count: 1-4 @2.0-4.4]`  shows the numbers only between 2.0 and 4.4 s into the shot (set from the sung counts)
    `[title: Sing with Obi]`  the words in big colorful letters over the shot (used by the intro card)
    `[spell: BINGO drop=2 icon=stomp x3 @0.4-6.2]`  giant spelled letters across the top (see assemble_shots.py)
    `[frames: 113]`  a longer clip than the usual 81 frames (about 7 s), for a shot that must cover a long line
    `[end: same]`  the clip ends on its own start picture (a seamless loop, or one action that returns to its pose)
    `[keyframe_of: 13]`  animate shot 13's picture instead of drawing a new one (same scene, another motion)
    `[insert: action]`  a clip that is not placed in the video by itself: beat_cut.py cuts it into another shot
                    where the dropped letters are sung (see obi_shorts/tools/beat_cut.py)
    `[end: the monkey lying on the pillows]`  also renders this end picture, and the clip must travel from the
                    keyframe to it (Wan start + end image), so an action like a fall really happens on screen
Sound effects are described in a '## Sound effects' section as lines like: quack: a real mother duck quacking
Spoken lines go in a '## Voices' section as: doctor: aiden | warm playful delivery | No more bouncing, little piggies!
(name: Qwen3 preset speaker | how to say it | the words). They render with the sound effects (mode sfx).
A '## Negative' section replaces the cast's negative prompt for this list (for example to allow numbers on
clothes, which the default "text, letters" negative fights). A lip-synced line can also be a sung line cut from the
chosen song and saved as <list>_sfx_<line>_pick.wav: InfiniteTalk separates the vocal from the music itself.
Add --refs-only little_monkey_bare to refs to make just that reference.
Check a new shot list against the channel's retention rules (obi_shorts/CLAUDE.md):
    python obi_shorts/tools/build_shots.py check obi_shorts/obi_bingo.md
Add --shots 2,3 to keyframes or animate to redo only some shots with new seeds.

Each mode writes a batch to obi_shorts/batches and prints the command that renders it; keyframes and clips
of a shot list all go to obi_shorts/output/<shot list name>.
"""
import argparse
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "stories", "tools"))
from build_episode import image_task, parse_beat_list  # same keyframe logic as the story episodes

ANIMATE_MODEL = "i2v_2_2_Enhanced_Lightning_v2"   # Wan 2.2 image-to-video, 4 steps, good camera and motion
CLIP_RESOLUTION = "832x480"                       # safe on a 12 GB card; the assembler upscales to 1080p
CLIP_FRAMES = 81                                  # about 5 seconds at 16 fps
SEED = 4100

SHOT = re.compile(r"^\*\*(\d+)\*\*\s*`\[keyframe:\s*(.*?)\]`\s*\n`\[motion:\s*(.*?)\]`", re.M | re.S)

REF_SOURCES = {
    "obi_3d": ("kids_videos/refs/dog.jpg",
               "Recreate the puppy from picture 1 as a 3D animated movie character: the same fluffy shaggy black and "
               "tan coat, white chest patch, floppy ears, big brown eyes and happy pink tongue. Full body, standing on "
               "all four paws, three-quarter front view, friendly smile, plain light gray background, soft studio light."),
    "farmer_3d": ("kids_videos/refs/farmer_and_dog.jpg",
                  "Recreate only the farmer from picture 1, without the dog, as a 3D animated movie character: the same "
                  "kind elderly face with a short white beard and gray hair, dark gray cap, red and brown plaid flannel "
                  "shirt, muddy blue denim overalls and brown work boots. Full body standing, front view, warm smile, "
                  "plain light gray background, soft studio light."),
    "little_monkey_bare": ("obi_shorts/refs/little_monkey.png",
                           "The same cute little brown monkey from picture 1 with the same face, big round ears and long "
                           "curly tail, but wearing no clothes at all. Full body standing, front view, happy smile, plain "
                           "light gray background, soft studio light."),
}


def load_cast():
    path = os.path.join(ROOT, "cast.json")
    cast = json.load(open(path, encoding="utf-8"))
    cast["_path"] = path
    return cast


def parse_shots(path):
    shots = [(int(n), key.strip(), " ".join(motion.split())) for n, key, motion in
             SHOT.findall(open(path, encoding="utf-8").read())]
    if not shots:
        sys.exit(f"No shots found in {path}")
    return shots


EXTRA = re.compile(r"`\[(count|sfx|voice|lipsync|end|title|spell|frames|keyframe_of|insert|sing):?\s*(.*?)\]`")
LIPSYNC_MODEL = "infinitetalk"                    # Wan 2.1 InfiniteTalk: mouth moves to an audio clip


def parse_extras(path):
    """Shot number -> list of (kind, value) for the optional [count: ...] and [sfx: ...] lines."""
    text = open(path, encoding="utf-8").read()
    starts = [(int(m.group(1)), m.start()) for m in re.finditer(r"^\*\*(\d+)\*\*", text, re.M)]
    extras = {}
    for i, (no, start) in enumerate(starts):
        end = starts[i + 1][1] if i + 1 < len(starts) else len(text)
        found = EXTRA.findall(text[start:end])
        if found:
            extras[no] = [(kind, value.strip()) for kind, value in found]
    return extras


def parse_sfx(path):
    """Sound effect name -> description, from the '## Sound effects' section."""
    text = open(path, encoding="utf-8").read()
    section = re.search(r"^## Sound effects\n(.+?)(?=\n## |\Z)", text, re.M | re.S)
    if not section:
        return {}
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\s*[-*]?\s*(\w+):\s*(.+)$", section.group(1), re.M)}


def parse_voices(path):
    """Spoken line name -> (speaker, delivery, words), from the '## Voices' section."""
    text = open(path, encoding="utf-8").read()
    section = re.search(r"^## Voices\n(.+?)(?=\n## |\Z)", text, re.M | re.S)
    voices = {}
    for m in re.finditer(r"^\s*[-*]?\s*(\w+):\s*(.+)$", section.group(1) if section else "", re.M):
        parts = [p.strip() for p in m.group(2).split("|")]
        if len(parts) == 3:
            voices[m.group(1)] = tuple(parts)
    return voices


def sfx_tasks(path, name):
    tasks = []
    for line, (speaker, delivery, words) in parse_voices(path).items():
        for take in range(3):
            tasks.append({
                "model_type": "qwen3_tts_customvoice",
                "prompt": words,
                "alt_prompt": delivery + ", speaks only the given words, no laughing, no whispering",
                "model_mode": speaker,
                "duration_seconds": max(4, round(len(words.split()) * 0.7 + 3)),
                "temperature": 0.7,
                "seed": SEED + 70 + take,
                "output_filename": f"{name}_sfx_{line}_{'abc'[take]}",
            })
    for effect, description in parse_sfx(path).items():
        for take in range(3):
            tasks.append({
                "model_type": "stable_audio3_small_sfx",
                "prompt": description,
                "negative_prompt": "music, singing, speech, voice, poor quality, distorted, noisy",
                "duration_seconds": 3,
                "seed": SEED + 50 + take,
                "output_filename": f"{name}_sfx_{effect}_{'abc'[take]}",
            })
    if not tasks:
        sys.exit(f"{path} has no '## Sound effects' or '## Voices' section")
    return tasks


# The XL 4B music model with the 4B lyric LM: clearly more natural vocals than the 2B turbo + 1.7B LM used before
# (those sounded slightly robotic), slower but fine on a 12 GB card thanks to WanGP's offloading.
SONG_MODEL = "ace_step_v1_5_xl_turbo_lm_4b"
# added to every song's style text, so the singing sounds like a real person in a room
VOCAL_STYLE = ("natural human vocals, warm expressive real singer, clear diction, gentle vibrato, breaths between "
               "phrases, acoustic instruments, live studio recording, no autotune, no vocoder")


# the channel singer (song bake-off winner B3): the default Reference Timbre on every ACE-Step song
CHANNEL_VOICE = "obi_shorts/refs/channel_voice.wav"


def song_tasks(path, name, seconds, takes=3, first=0, model=SONG_MODEL, timbre=None, instrumental=False):
    text = open(path, encoding="utf-8").read()
    music = re.search(r"^## Music\n(.+?)(?=\n## )", text, re.M | re.S)
    lyrics = re.search(r"^## Lyrics\n(.+?)(?=\n## )", text, re.M | re.S)
    if not (music and lyrics):
        sys.exit(f"{path} has no '## Music' and '## Lyrics' sections")
    # ACE-Step ignores a tempo or key written in the caption (it defaults to 120 BPM, C major): pass them as settings
    style = " ".join(music.group(1).split())
    ts = re.search(r"\b([2-7])/4\b", style)
    settings = {"timesignature": int(ts.group(1)) if ts else 4, "language": "en"}
    bpm = re.search(r"(\d{2,3})\s*BPM", style)
    key = re.search(r"\b([A-G][#b]?) (major|minor)\b", style)
    if bpm:
        settings["bpm"] = int(bpm.group(1))
    if key:
        settings["keyscale"] = f"{key.group(1)} {key.group(2)}"
    if timbre is None and model.startswith("ace_step_v1_5") and os.path.exists(CHANNEL_VOICE):
        timbre = CHANNEL_VOICE
    # an instrumental drops the style's singer phrases ("gentle warm female voice singing softly ..."), which
    # otherwise bring humming back in
    inst_style = ", ".join(p for p in style.split(", ") if not re.search(r"voice|vocal|sing|singer|choir", p, re.I))
    tasks = []
    for take in range(first, first + takes):
        task = {
            "model_type": model,
            # --instrumental: the same tune and style with no singing (music-box versions for a sleep video)
            "prompt": "[instrumental]" if instrumental else lyrics.group(1).strip(),
            "alt_prompt": (inst_style + ", instrumental, no vocals, no singing, no humming, no choir") if instrumental
                          else style + ", " + VOCAL_STYLE,
            "custom_settings": settings,
            "duration_seconds": seconds,
            "seed": SEED + take,
            "output_filename": f"{name}_{'inst' if instrumental else 'song'}_{'abcdefghijklmnopqrstuvwxyz'[take]}",
        }
        if timbre and not instrumental:
            # the channel voice as Reference Timbre, so every song sounds like the same singer
            task.update(audio_prompt_type="B", audio_guide2=timbre.replace("\\", "/"))
        tasks.append(task)
    return tasks


def ref_tasks(cast):
    tasks = []
    for name, (source, prompt) in REF_SOURCES.items():
        for take in range(4):
            tasks.append({
                "model_type": "qwen_image_edit_plus2_20B",
                "prompt": f"{cast['style']}. {prompt}",
                "negative_prompt": cast["negative"],
                "resolution": "1024x1024",
                "video_prompt_type": "I",
                "image_refs": [source],
                "remove_background_images_ref": 0,
                "seed": SEED + 100 * len(tasks),
                "output_filename": f"{name}_{'abcd'[take]}",
            })
    return tasks


def newest(folder, stem):
    files = glob.glob(os.path.join(folder, stem + "*"))
    return max(files, key=os.path.getmtime) if files else None


# The video model makes every character mouth along to nothing, which looks bad (owner, Dec 2026): mouths stay still
# unless a shot asks for it with [sing] or is lip-synced with [lipsync: ...]
NO_LIPS = ", talking, singing, lip syncing, mouth moving, mouth opening and closing, chattering, speaking"
QUIET_MOUTH = " The characters do not talk or sing: their mouths stay still, closed in a smile or in one fixed expression."


def clip_task(cast, name, no, motion, keyframe, seed_offset, mouths=False):
    return {
        "model_type": ANIMATE_MODEL,
        "prompt": f"{motion}. {cast['style']}, smooth natural animation, consistent characters."
                  + ("" if mouths else QUIET_MOUTH),
        "negative_prompt": cast["negative"] + ", morphing, melting, flickering, sudden cuts, static image"
                           + ("" if mouths else NO_LIPS),
        "image_prompt_type": "S",
        "image_start": [keyframe.replace("\\", "/")],
        "resolution": CLIP_RESOLUTION,
        "video_length": CLIP_FRAMES,
        "seed": SEED + no + seed_offset,
        "output_filename": f"{name}_clip_{no:02d}",
    }


def write(name, tasks, folder=None):
    out_dir = os.path.join(ROOT, "batches")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{name}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)
    print(f"Wrote {out} ({len(tasks)} tasks)")
    print(f"Render: python wgp.py --process {os.path.relpath(out)} --output-dir "
          f"{os.path.relpath(os.path.join(ROOT, 'output', folder or name))}")


def check_script(path):
    """Warnings for retention mistakes that show in the text of a shot list (see obi_shorts/CLAUDE.md)."""
    text = open(path, encoding="utf-8").read()
    shots = parse_shots(path)
    cast = load_cast()["characters"]
    warnings = []
    if shots and not re.search(r"\{(\w+)\}", shots[0][1]):
        warnings.append(f"shot {shots[0][0]:02d} shows no character: open on a character doing something fun, not scenery")
    first_motion = shots[0][2].lower() if shots else ""
    if any(w in first_motion for w in ("slow camera", "slow push", "slow glide", "establishing")):
        warnings.append(f"shot {shots[0][0]:02d} opens with a slow camera move: start with action instead")
    if not any(re.search(r"\{obi(_\w+)?\}", frame) for _, frame, _ in shots):   # {obi} or a variant like {obi_scarf}
        warnings.append("Obi is in no shot: give him at least a shot or two")
    elif not any(re.search(r"\{obi(_\w+)?\}", frame) for _, frame, _ in shots[:4]):
        warnings.append("Obi first appears after shot 4: bring him in earlier")
    intro = re.search(r"\[Intro[^\]]*?(\d+)\s*(?:s\b|sec)", text, re.I)
    if intro and int(intro.group(1)) > 3:
        warnings.append(f"the song has a {intro.group(1)} s instrumental intro: keep it to 3 s or less")
    music = re.search(r"^## Music\n(.+?)(?=\n## )", text, re.M | re.S)
    if music and re.search(r"(\d+)-second instrumental intro", music.group(1)):
        n = int(re.search(r"(\d+)-second instrumental intro", music.group(1)).group(1))
        if n > 3:
            warnings.append(f"the Music prompt asks for a {n}-second intro: keep it to 3 s or less")
    seen = {}
    extras = parse_extras(path)
    for no, frame, motion in shots:
        if any(k == "keyframe_of" for k, _ in extras.get(no, [])):
            continue   # reusing another shot's picture on purpose (a steady follow-along set, an action insert)
        if (frame, motion) in seen:
            warnings.append(f"shot {no:02d} repeats shot {seen[(frame, motion)]:02d} exactly: vary the angle or the gag")
        seen.setdefault((frame, motion), no)
    for no, frame, _ in shots:
        unknown = [k for k in re.findall(r"\{(\w+)\}", frame) if k not in cast]
        if unknown:
            warnings.append(f"shot {no:02d} uses {unknown}, which cast.json does not have")
    for w in warnings:
        print("WARNING:", w)
    if not warnings:
        print(f"{os.path.basename(path)}: no problems found")
    return warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["refs", "keyframes", "animate", "song", "sfx", "check"])
    parser.add_argument("script", nargs="?", help="shot list (.md), for keyframes and animate")
    parser.add_argument("--takes", type=int, default=3, help="song mode: how many takes (default 3)")
    parser.add_argument("--song-model", default=SONG_MODEL,
                        help=f"song mode: WanGP music model (default {SONG_MODEL}; the old one was "
                             "ace_step_v1_5_turbo_lm_1_7b)")
    parser.add_argument("--first-take", default="a", help="song mode: letter of the first new take, e.g. d to add d, e, f")
    parser.add_argument("--seconds", type=int, help="song mode: length of each take (default: from the number of shots)")
    parser.add_argument("--timbre", help="song mode: the channel voice file, passed as ACE-Step Reference Timbre")
    parser.add_argument("--instrumental", action="store_true",
                        help="song mode: the same tune with no vocals (written as <list>_inst_a, _b, ...)")
    parser.add_argument("--refs-only", help="refs mode: only this reference, for example little_monkey_bare")
    parser.add_argument("--shots", help="only these shots, for example 2,3 (rendered with new seeds)")
    args = parser.parse_args()
    cast = load_cast()

    if args.mode == "refs":
        tasks = ref_tasks(cast)
        if args.refs_only:
            tasks = [t for t in tasks if t["output_filename"].rsplit("_", 1)[0] == args.refs_only]
        write("refs", tasks)
        print("Pick the best obi_3d_* and farmer_3d_* picture and save them as obi_shorts/refs/obi_3d.png "
              "and obi_shorts/refs/farmer_3d.png")
        return
    if not args.script:
        sys.exit("Give the shot list, for example obi_shorts/test_shots.md")

    if args.mode == "check":
        check_script(args.script)
        return
    if args.mode == "keyframes" and not args.shots:
        check_script(args.script)   # warnings only; rendering goes ahead

    name = os.path.splitext(os.path.basename(args.script))[0]
    if args.mode == "song" and args.seconds and not SHOT.search(open(args.script, encoding="utf-8").read()):
        # audio first (obi_shorts/CLAUDE.md): a list may have only its Music and Lyrics before the shots are written
        write(name + ("_inst" if args.instrumental else "_song"),
              song_tasks(args.script, name, args.seconds, args.takes, ord(args.first_take) - ord("a"), args.song_model,
                         args.timbre, args.instrumental), name)
        return
    shots = parse_shots(args.script)
    negative = re.search(r"^## Negative\s*\n(.*?)(?=^## |\Z)", open(args.script, encoding="utf-8").read(), re.M | re.S)
    if negative:
        cast["negative"] = " ".join(negative.group(1).split())
    # a '## Style' section replaces the cast's style line for this list (ABC videos: pure black, no farm)
    style = re.search(r"^## Style\s*\n(.*?)(?=^## |\Z)", open(args.script, encoding="utf-8").read(), re.M | re.S)
    if style:
        cast["style"] = cast["style_scene"] = " ".join(style.group(1).split())
        cast.pop("setting", None)
    seed_offset = 0
    if args.shots:
        wanted = parse_beat_list(args.shots)
        shots, seed_offset = [s for s in shots if s[0] in wanted], 1000

    if args.mode == "song":
        # Long enough to cover every clip; the assembler fits the clips to the song it picks.
        seconds = args.seconds or round(len(shots) * CLIP_FRAMES / 16) + 5
        write(name + ("_inst" if args.instrumental else "_song"),
              song_tasks(args.script, name, seconds, args.takes, ord(args.first_take) - ord("a"), args.song_model,
                         args.timbre, args.instrumental), name)
        return

    if args.mode == "sfx":
        write(name + "_sfx", sfx_tasks(args.script, name), name)
        return

    if args.mode == "keyframes":
        for key in {k for _, frame, _ in shots for k in re.findall(r"\{(\w+)\}", frame)}:
            ref = cast["characters"].get(key, {}).get("ref")
            if ref and not os.path.isfile(os.path.join(ROOT, ref)):
                sys.exit(f"Missing 3D reference {os.path.join(ROOT, ref)}: run the refs step first and save the best one")
        extras = parse_extras(args.script)
        # a shot with [keyframe_of: N] reuses shot N's picture, so it gets no picture of its own
        tasks = [image_task(cast, name, no, frame, seed_offset) for no, frame, _ in shots
                 if not any(k == "keyframe_of" for k, _ in extras.get(no, []))]
        for no, _, _ in shots:
            end = next((v for k, v in extras.get(no, []) if k == "end"), None)
            if end and end.strip().lower() != "same":   # same seed and references as the start picture, so the scene matches
                task = image_task(cast, name, no, end, seed_offset)
                task["output_filename"] = f"{name}_end_{no:02d}"
                tasks.append(task)
        write(name + ("_redo" if args.shots else ""), tasks, name)
        return

    folder = os.path.join(ROOT, "output", name)
    extras = parse_extras(args.script)
    tasks, missing = [], []
    for no, _, motion in shots:
        source = next((int(v) for k, v in extras.get(no, []) if k == "keyframe_of"), no)
        keyframe = newest(folder, f"{name}_img_{source:02d}")
        if keyframe is None:
            missing.append(no)
            continue
        sings = any(k == "sing" for k, _ in extras.get(no, []))
        task = clip_task(cast, name, no, motion, os.path.relpath(keyframe), seed_offset, mouths=sings)
        frames = next((v for k, v in extras.get(no, []) if k == "frames"), None)
        if frames:
            task["video_length"] = int(frames) // 4 * 4 + 1   # Wan needs 4n+1 frames
        end_value = next((v for k, v in extras.get(no, []) if k == "end"), None)
        if end_value is not None:
            # [end: same]: the clip ends on its own start picture, so it can loop or be cut into another clip
            end_frame = keyframe if end_value.strip().lower() == "same" else newest(folder, f"{name}_end_{no:02d}")
            if end_frame is None:
                missing.append(no)
                continue
            task.update(image_prompt_type="SE", image_end=[os.path.relpath(end_frame).replace("\\", "/")])
        line = next((v for k, v in extras.get(no, []) if k == "lipsync"), None)
        if line:
            voice = newest(folder, f"{name}_sfx_{line}_pick") or newest(folder, f"{name}_sfx_{line}_a")
            if voice is None:
                sys.exit(f"Shot {no} lip-syncs to '{line}', which is not rendered yet: run the sfx step first")
            task.update(model_type=LIPSYNC_MODEL, audio_guide=os.path.relpath(voice).replace("\\", "/"),
                        audio_prompt_type="AV", image_prompt_type="S",
                        prompt=f"{motion}, the character talks with clear mouth movements matching the speech. "
                               f"{cast['style']}")
            task.pop("video_length", None)   # InfiniteTalk follows the length of the audio
            # InfiniteTalk refuses image_start ("You must provide at least one Reference Image"): the start picture
            # goes in as a reference image that starts the shot (video "KI", image "T")
            task["image_refs"] = task.pop("image_start")
            task.update(image_prompt_type="T", video_prompt_type="KI")
            # "V" in audio_prompt_type: InfiniteTalk lip-syncs to the separated vocal, so a sung line cut from the
            # song (music and all) works as well as a clean spoken one
        tasks.append(task)
    if missing:
        sys.exit(f"No keyframe yet for shots {missing} in {folder}: render the keyframes batch first")
    write(name + "_clips" + ("_redo" if args.shots else ""), tasks, name)


if __name__ == "__main__":
    main()
