"""Puts the Silent Night start pictures (made in Flow) where build_shots.py animate looks for keyframes.

Run from the WanGP folder:
    python obi_shorts/flow_frames/silent_night/install_frames.py

It copies each frame to obi_shorts/output/<shot list>/<shot list>_img_NN.jpg for both shot lists, and writes a
small Qwen Image Edit batch that fixes the one frame with a flaw (f33: ghost faces of the girl reflected in the
window glass). Render that batch before animating; it writes obi_silent_night_img_11 and obi_silent_night_sleep has
no shot that uses f33. Shots marked [keyframe_of: N] in the lists need no picture of their own.
"""
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OBI = os.path.dirname(os.path.dirname(HERE))

# shot number -> Flow frame number
MAIN = {1: 28, 2: 26, 3: 23, 4: 24, 5: 27, 6: 25, 7: 40, 10: 34, 12: 32, 14: 31, 15: 29, 16: 30,
        17: 42, 18: 41, 19: 45, 20: 43, 21: 39, 22: 44, 24: 36}
SLEEP = {1: 28, 2: 26, 3: 39, 4: 27, 5: 25, 6: 23, 7: 24, 8: 40, 9: 41, 10: 45, 11: 43, 12: 44, 13: 34,
         14: 42, 15: 30, 16: 29, 17: 36}
FIX_SHOT, FIX_FRAME = 11, 33   # obi_silent_night shot 11: Octavia and Obi at the window


def frame(no):
    return next(os.path.join(HERE, f) for f in os.listdir(HERE) if f.startswith(f"f{no}_"))


def install(name, shots):
    out = os.path.join(OBI, "output", name)
    os.makedirs(out, exist_ok=True)
    for shot, no in shots.items():
        shutil.copyfile(frame(no), os.path.join(out, f"{name}_img_{shot:02d}.jpg"))
    print(f"{len(shots)} frames -> {os.path.relpath(out)}")


def fix_batch():
    src = os.path.relpath(frame(FIX_FRAME)).replace("\\", "/")
    task = {
        "model_type": "qwen_image_edit_plus2_20B",
        "prompt": "Keep this picture exactly the same: the same girl, the same puppy, the same room, pose, colors and "
                  "light. Only clean the window glass: remove the faint reflections of the girl's face and the "
                  "puppy in the glass, so the window shows only the snowy night, the falling snow, the little "
                  "houses and the bright star outside.",
        "negative_prompt": "reflection, ghost face, double face, face in the window, extra character, text, "
                           "watermark, blurry, deformed",
        "video_prompt_type": "I",
        "image_refs": [src],
        "remove_background_images_ref": 0,
        "resolution": "1280x720",
        "seed": 4711,
        "output_filename": f"obi_silent_night_img_{FIX_SHOT:02d}",
    }
    batches = os.path.join(OBI, "batches")
    os.makedirs(batches, exist_ok=True)
    path = os.path.join(batches, "obi_silent_night_fix11.json")
    # three seeds: pick the cleanest and delete the others (the animate step uses the newest img_11 file)
    tasks = [dict(task, seed=task["seed"] + i, output_filename=f"obi_silent_night_fix11_{'abc'[i]}") for i in range(3)]
    json.dump(tasks, open(path, "w", encoding="utf-8"), indent=2)
    print(f"Fix batch: python wgp.py --process {os.path.relpath(path)} --output-dir "
          f"{os.path.relpath(os.path.join(OBI, 'output', 'obi_silent_night'))}")
    print(f"Then copy the best fix11 take to obi_silent_night_img_{FIX_SHOT:02d}.png in that folder.")


if __name__ == "__main__":
    install("obi_silent_night", MAIN)
    install("obi_silent_night_sleep", SLEEP)
    fix_batch()
