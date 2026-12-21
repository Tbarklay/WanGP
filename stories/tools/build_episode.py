"""Builds the overnight WanGP batch for one story episode: narration clips and illustrations.

Usage (from the WanGP folder):
    python stories/tools/build_episode.py stories/debt_hunter/ep01_account_opened.md
    python stories/tools/build_episode.py stories/debt_hunter/ep01_account_opened.md --test
    python stories/tools/build_episode.py stories/debt_hunter/ep01_account_opened.md --beats 4,41,63-70 --only images

Reads the episode script (beats written as **NN**, an `[image: ...]` line, then the narration) and
the series' cast.json. Writes stories/<series>/batches/<ep>.json; render it with
    python wgp.py --process stories/<series>/batches/<ep>.json --output-dir stories/<series>/output/<ep>
--test keeps only the first 3 beats, to check the voice and the characters before a full night.
--beats redoes only some beats (comma separated, ranges allowed) with new seeds, written to <ep>_redo.json;
--only images or --only voices limits the batch to one kind of task.

A beat whose narration starts with SYSTEM: is read in the System's voice (the "system" section of cast.json), and a
beat with `[image: same]` keeps the previous beat's picture on screen instead of drawing a new one.
"""
import argparse
import json
import os
import re
import sys

TTS_MODEL = "qwen3_tts_customvoice"          # fixed preset voices, so the narrator never changes
EDIT_MODEL = "qwen_image_edit_plus2_20B"     # combines several reference pictures in one scene
T2I_MODEL = "qwen_image_2512_20B"            # same family, for scenes without a recurring character
RESOLUTION = "1280x720"
MAX_REFS = 3                                 # more reference pictures than this blurs identities
SEED = 2026

BEAT = re.compile(r"^\*\*(\d+)\*\*\s*`\[image:\s*(.*?)\]`[^\n]*\n(.+?)(?=\n\s*\n|\Z)", re.M | re.S)
UI = re.compile(r"^\*\*(\d+)\*\*\s*`\[image:.*?\]`\s*`\[ui:\s*(.*?)\]`\s*$", re.M)


def section_beats(path, title):
    """Beat numbers under a '## <title>' heading (for example the cold open)."""
    text = open(path, encoding="utf-8").read()
    m = re.search(r"^## " + re.escape(title) + r"\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return {int(n) for n in re.findall(r"^\*\*(\d+)\*\*", m.group(1), re.M)} if m else set()


def parse_ui(path):
    """Beat number -> the [ui: ...] overlay spec on its image line (see ui_overlay.py)."""
    return {int(n): spec.strip() for n, spec in UI.findall(open(path, encoding="utf-8").read())}
KEY = re.compile(r"\{(\w+)\}")
# optional tags in front of an image description: [image: indoor calm: ...]. indoor/outdoor pick the cast's
# "setting_indoor"/"setting_outdoor" line (so a room never gets a street behind it); calm leaves out ACTING
TAGS = re.compile(r"^((?:indoor|outdoor|calm)(?:\s+(?:indoor|outdoor|calm))*):\s*")


def parse_beats(path):
    text = open(path, encoding="utf-8").read()
    beats = [(int(n), image.strip(), " ".join(narration.split())) for n, image, narration in BEAT.findall(text)]
    if not beats:
        sys.exit(f"No beats found in {path}")
    return beats


# Characters must act, not pose: the owner found most shots were people sitting on the raft with blank faces
ACTING = ("Every character is caught in the middle of a clear action, with a strong readable emotion on their face "
          "that fits the moment (shock, fear, anger, joy, determination, tenderness), an expressive dynamic body pose "
          "and a cinematic camera angle. ")
CALM = "The emotion is readable on the face and in the body language, quiet and natural, no fighting pose. "
LAND_TERMS = {"land", "shore", "beach", "coast", "island", "rocks", "trees", "forest", "jungle", "plants", "flowers",
              "grass", "buildings", "houses", "room"}


def image_task(cast, ep, no, image, seed_offset=0):
    tagged = TAGS.match(image)
    tags = tagged.group(1).split() if tagged else []
    image = image[tagged.end():] if tagged else image
    keys = list(dict.fromkeys(KEY.findall(image)))
    unknown = [k for k in keys if k not in cast["characters"]]
    if unknown:
        sys.exit(f"Beat {no}: unknown character {unknown}, add it to cast.json")
    # people first: props such as rafts (marked "prop": true) only get a reference picture if a slot is left over;
    # otherwise they are described in words
    with_ref = [k for k in keys if cast["characters"][k].get("ref")]
    pictured = sorted(with_ref, key=lambda k: bool(cast["characters"][k].get("prop")))[:MAX_REFS]

    def describe(match):
        key = match.group(1)
        desc = cast["characters"][key]["desc"]
        return f"{desc} (picture {pictured.index(key) + 1})" if key in pictured else desc

    scene = KEY.sub(describe, image)
    negative = cast["negative"].split(", ")
    # a character whose look is a glow (cast entry "glow": true, e.g. Ji-ho's Vanish) keeps it: the no-glow terms
    # are dropped from the negative prompt for that shot only
    if any(cast["characters"][k].get("glow") for k in keys):
        negative = [t for t in negative if not any(w in t for w in ("glow", "rim light", "sparkle", "bloom"))]
    # a shot of a place with land (cast entry "land": true, e.g. a dead island, its ruins or our MC's own island) drops
    # the no-land terms and uses "setting_land" instead of the endless-ocean "setting" line
    land = any(cast["characters"][k].get("land") for k in keys)
    if land:
        negative = [t for t in negative if t not in LAND_TERMS]
    setting = cast.get("setting_land", "") if land else cast.get("setting", "")
    for tag in ("indoor", "outdoor"):
        if tag in tags:
            setting = cast.get("setting_" + tag, setting)
    acting = CALM if "calm" in tags else ACTING
    task = {
        "negative_prompt": ", ".join(negative),
        "resolution": RESOLUTION,
        "seed": SEED + no + seed_offset,
        "output_filename": f"{ep}_img_{no:02d}",
    }
    # a scene without people gets the style line without eyes and hair, or the model paints a face into it
    people = [k for k in keys if not (cast["characters"][k].get("prop") or cast["characters"][k].get("creature"))]
    style = cast["style"] if people else cast.get("style_scene", cast["style"])
    if not pictured:
        task.update(model_type=T2I_MODEL, prompt=f"{style}. {scene}. {setting}".rstrip())
        return task
    series = os.path.dirname(cast["_path"])
    task.update(
        model_type=EDIT_MODEL,
        prompt=f"{style}. {scene}. {setting + '. ' if setting else ''}{acting}Draw a brand new scene: keep each referenced character's face, hair, "
               "outfit and colors exactly as in their picture. Each character appears exactly once, in a natural "
               "pose that fits the action and the camera angle, not standing stiffly facing the viewer. Do not copy "
               "the plain backgrounds or poses of the reference pictures.",
        video_prompt_type="I",
        image_refs=[os.path.join(series, cast["characters"][k]["ref"]).replace("\\", "/") for k in pictured],
        remove_background_images_ref=1,
    )
    return task


def duration_cap(words):
    """Narration length limit: room for the slowest delivery (about 0.55 s per word), but not so much
    that the voice model fills the spare time with whispers and laughter (review_voices.py rejects and re-records those takes)."""
    return max(5, round(words * 0.7 + 3))


CLONE_MODEL = "qwen3_tts_base"               # reads any text in the voice of a reference clip
DESIGN_MODEL = "qwen3_tts_voicedesign"       # makes a voice from a written description
SYSTEM_PREFIX = "SYSTEM:"


def spoken(narration):
    """('system', words) for a line marked SYSTEM: in the script, else ('narrator', words)."""
    if narration.startswith(SYSTEM_PREFIX):
        return "system", narration[len(SYSTEM_PREFIX):].strip()
    return "narrator", narration


def same_image(image):
    """[image: same] reuses the previous beat's picture (a System line over the same scene)."""
    return image.strip().lower() == "same"


def voice_task(cast, ep, no, narration, seed_offset=0):
    who, narration = spoken(narration)
    words = len(narration.split())
    narrator = cast.get(who) or cast["narrator"]
    if who == "system" and not narrator.get("voice"):
        # No voice print chosen yet: describe the voice every time (it can vary a little between lines).
        return {
            "model_type": DESIGN_MODEL,
            "prompt": narration,
            "alt_prompt": narrator["description"] + ". Speaks only the given words, no laughing, no whispering.",
            "model_mode": "english",
            "duration_seconds": duration_cap(words),
            "seed": SEED + seed_offset,
            "temperature": 0.7,
            "output_filename": f"{ep}_vo_{no:02d}",
        }
    if narrator.get("voice"):
        # A designed voice: one chosen sample clip (and its words) is the voice print for every line, so the
        # narrator sounds exactly the same across the whole series.
        series = os.path.dirname(cast["_path"])
        return {
            "model_type": CLONE_MODEL,
            "prompt": narration,
            "alt_prompt": narrator.get("voice_text", ""),
            "audio_guide": os.path.join(series, narrator["voice"]).replace("\\", "/"),
            "audio_prompt_type": "A",
            "model_mode": "english",
            "duration_seconds": duration_cap(words),
            "seed": SEED + seed_offset,
            "temperature": 0.7,
            "output_filename": f"{ep}_vo_{no:02d}",
        }
    return {
        "model_type": TTS_MODEL,
        "prompt": narration,
        "alt_prompt": cast["narrator"]["instruction"],
        "model_mode": cast["narrator"]["speaker"],
        "duration_seconds": duration_cap(words),
        "seed": SEED + seed_offset,
        # Less sampling randomness: custom voices always run with language "auto", and at the default 0.9
        # the model sometimes drifts into babble or another language.
        "temperature": 0.7,
        "output_filename": f"{ep}_vo_{no:02d}",
    }


def parse_beat_list(text):
    numbers = set()
    for part in text.split(","):
        first, _, last = part.strip().partition("-")
        numbers.update(range(int(first), int(last or first) + 1))
    return numbers


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script", help="episode script (.md)")
    parser.add_argument("--test", action="store_true", help="only the first 3 beats")
    parser.add_argument("--beats", help="only these beats, for example 4,41,63-70 (rendered with new seeds)")
    parser.add_argument("--only", choices=["images", "voices"], help="only one kind of task")
    args = parser.parse_args()

    series = os.path.dirname(args.script)
    cast_path = os.path.join(series, "cast.json")
    cast = json.load(open(cast_path, encoding="utf-8"))
    cast["_path"] = cast_path
    ep = os.path.basename(args.script).split("_")[0]

    beats = parse_beats(args.script)
    batch_name, seed_offset = ep, 0
    if args.test:
        beats, ep = beats[:3], ep + "_test"
        batch_name = ep
    if args.beats:
        wanted = parse_beat_list(args.beats)
        beats = [b for b in beats if b[0] in wanted]
        batch_name, seed_offset = ep + "_redo", 1000
    for _, image, _ in beats:
        for key in KEY.findall(image if not same_image(image) else ""):
            ref = cast["characters"].get(key, {}).get("ref")
            if ref and not os.path.isfile(os.path.join(series, ref)):
                sys.exit(f"Missing reference image for {key}: {os.path.join(series, ref)}")

    # Voices first (fast), then plain scenes, then reference scenes: grouping avoids reloading models.
    voices = [] if args.only == "images" else [voice_task(cast, ep, no, nar, seed_offset) for no, _, nar in beats]
    images = [] if args.only == "voices" else [image_task(cast, ep, no, img, seed_offset) for no, img, _ in beats
                                               if not same_image(img)]
    images.sort(key=lambda t: t["model_type"] != T2I_MODEL)
    tasks = voices + images

    out_dir = os.path.join(series, "batches")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{batch_name}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)
    plain = sum(t["model_type"] == T2I_MODEL for t in images)
    print(f"Wrote {out}: {len(voices)} narration clips, {len(images)} images "
          f"({len(images) - plain} with character references, {plain} without)")


if __name__ == "__main__":
    main()
