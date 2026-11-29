# Sing with Obi: rules for every video

These come from the channel's analytics: thumbnails and titles already get clicked (6-11% CTR), but kids leave
after 35-55 seconds (21-32% average viewed). Retention is what makes YouTube keep recommending a video. The best
retention so far is the rain-rescue video (61%, a real story with a problem to solve each verse) and the 20-minute
compilation (59%). Follow these rules when writing or rendering any Obi video.

## Writing a shot list
1. **The song starts within 3 seconds.** No slow scenery or empty establishing shots, no long instrumental intro.
   Shot 01 already shows characters doing something fun (the intro card plays before it).
2. **Obi is in every video**, and early. A song without him as the star still gets him in a shot or two, and the
   intro and goodbye cards always show him.
3. **A mini story every verse**: a small problem, an attempt, a funny payoff (like the rain rescue), not just
   "here is the animal".
4. **Something new every 2-3 seconds**: a new angle, a gag, a sound effect, an expression. Most shots are one
   clear action, and shots on the same line alternate wide and close-up.
5. **Follow-along songs** (actions kids copy): while the action is sung, keep the same characters facing the camera
   doing it, with no cutaways to anything else, so kids always have someone to copy. But don't hold one framing for
   more than about 4 seconds: alternate two framings of the same scene (full body, then a closer shot) so the
   picture keeps changing while the action stays the same. When an action must land on a sung word or a dropped letter
   (BINGO-style songs), render an idle loop and a one-action clip from the same picture ([end: same],
   [keyframe_of:], [insert:]) and cut the action in on each beat with tools/beat_cut.py.
6. **Counting songs**: numbers belong to characters (numbered, colored outfits), and the counted one acts on its
   number. Never put numbers over faces.
7. Keep the look consistent: Obi's ears stay soft and floppy, every character uses its reference picture from
   cast.json, and so does any vehicle or prop that appears in many shots (a bus, a truck, a sleigh): make its
   reference picture first, add it to cast.json with a "ref", and use {its_key} in every shot, so it doesn't
   change shape from shot to shot, and plain areas are left where overlays go (sky at the top for [spell:], a wall corner for [count:]). Never shrink the characters to make room for an
   overlay: kids must see the faces and the action clearly. Frame them big (knees up) and keep overlays small.
8. Classic public-domain songs parents search for, or originals with the same pull. Titles: "Song Name! 🐶 hook |
   ... | Sing with Obi".

Run `python obi_shorts/tools/build_shots.py check <shot list>` after writing: it warns about the mistakes above
that can be spotted in the text.

## Rendering and assembling
- Never hold or freeze a frame to fill time. If a clip is shorter than its slot (lip-synced lines often are), cut
  to the next shot early or add a shot. assemble_shots.py runs a frozen-frame check on every video it writes and
  prints the times to fix.
- Lip-synced shots play at normal speed, starting exactly on their line.
- The goodbye card (cards/obi_outro.mp4) is added automatically to the end of every long video, never to Shorts.
  **No intro card in front** (since Nov 2026): every video's retention graph lost 55-65% of viewers by 0:30, and the
  5-second branding card is the first thing they saw. `--intro` puts it back if a test ever calls for it.
- **The first 3 seconds are the hook**: open on the most exciting or funny shot of the video (a splash, a crash, a
  surprise, animals running at the camera), with the song already playing. Farm Parade (busy, bouncy from the first
  second) kept 47% at 0:30; Snow Day (slow wake-up) kept 20%.
- Before uploading, make a per-second contact sheet and check every shot: no extra characters, no text in the
  picture, no strangers, ears floppy, nothing frozen.
- Upload each video as a GitHub release on Tbarklay/kids-videos, with notes on what was fixed.
