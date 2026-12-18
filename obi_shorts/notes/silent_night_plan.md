# Silent Night: two videos from one song

1. **Silent Night | Christmas Songs for Kids | Sing with Obi**: about 3 minutes, `obi_shorts/obi_silent_night.md`
   (25 shots). Post **Mon Dec 21**.
2. **Silent Night Christmas Lullabies | 1 Hour Baby Sleep Music | Sing with Obi**: 60 minutes, built by
   `tools/sleep_video.py` from the 3-minute video's clips plus 17 extra-calm clips
   (`obi_shorts/obi_silent_night_sleep.md`) in the order of `obi_shorts/silent_night_sleep_order.txt`. Post
   **Tue Dec 22**. (The Christmas mega-mix follows on Wed Dec 23, the last Christmas upload.)

Start pictures: 20 Flow frames in `obi_shorts/flow_frames/silent_night/` (file names say what each one shows).

## Prompt for the PC's Claude

```
Pull branch claude/vibrant-fermi-4aqlsf. Read obi_shorts/CLAUDE.md and obi_shorts/notes/silent_night_plan.md.
We're making two videos from one Silent Night song: a 3-minute video and a 1-hour sleep video.

Step 1, the song (audio first, before any picture):
  python obi_shorts/tools/build_shots.py song obi_shorts/obi_silent_night.md --seconds 170 --takes 12 --timbre <channel voice B3 file, the same one used for Ants v3>
  Render the batch it prints. Score every take line by line with Whisper against the lyrics in the shot list
  (reject swallowed or misheard words, robotic or warbly vowels, a rushed tempo, an added or changed line). It must
  sound like one soft, warm singer, clearly a lullaby, music box audible, no drums. Level the best ones
  (half-second smooth levelling, -14 LUFS, as in CLAUDE.md). Upload the best 3 as MP3s to a release
  obi-silent-night-song-takes on Tbarklay/kids-videos, with notes (take letter, Whisper score, any weak spot with
  its timestamp). Wait up to 2 hours for my pick; meanwhile do steps 2 and 3, which don't depend on it.

Step 2, the pictures (no keyframes step, the frames are already made):
  python obi_shorts/flow_frames/silent_night/install_frames.py
  Render the fix batch it prints (3 Qwen Image Edit takes of frame 33 without the ghost reflections in the
  window). Pick the cleanest: same girl, same puppy, no faces in the glass. Save it as
  obi_shorts/output/obi_silent_night/obi_silent_night_img_11.png and delete the other takes.

Step 3, the clips (113 frames each, about 7 s):
  python obi_shorts/tools/build_shots.py animate obi_shorts/obi_silent_night.md
  python obi_shorts/tools/build_shots.py animate obi_shorts/obi_silent_night_sleep.md
  Render both batches. Make a contact sheet of every clip and redo (--shots N) any clip where: the barn gets a
  face or its roof vents move like eyes; a mouth moves; an extra person or animal appears; Obi's ears stand up or
  his face changes; Octavia's hair, bows or pajamas change; anything moves fast or flashes. Sleep clips must be
  almost still.

Step 4, the instrumentals (after I pick the take, so you can match its tempo and mood by ear):
  python obi_shorts/tools/build_shots.py song obi_shorts/obi_silent_night.md --seconds 170 --takes 4 --instrumental
  Keep the 2 calmest takes with an audible music box and no humming or voice, levelled to -14 LUFS.

Step 5, the 3-minute video:
  python obi_shorts/tools/assemble_shots.py obi_shorts/obi_silent_night.md --song <picked take letter> --dissolve 1.0
  Check: the music starts at 0:00, no frozen frames, the dissolves are soft, the last shot (asleep close-up) dims
  before the goodbye card. Contact sheet, then watch it with the sound off and write one line per verse saying
  what a toddler would think is happening (verse 1: the animals go to sleep under the star; verse 2: Octavia and
  Obi see the star and she is tucked in; verse 3: the whole farm sleeps).

Step 6, the 1-hour sleep video:
  python obi_shorts/tools/sleep_video.py obi_shorts/silent_night_sleep_order.txt --audio <picked song take> <instrumental 1> <instrumental 2> --title "Silent Night Christmas Lullabies" --minutes 60
  It slows every clip to half speed with motion interpolation (if --interp mci is too slow on this PC, use
  --interp blend), cross-fades them, loops the cycle, and plays the sung take only in the first 15 minutes, then
  the instrumentals, gently quieter toward the end. Check the first 2 minutes, a minute around 0:30:00 and the
  last 2 minutes: no stutter, no jumps at the loop point, no bright flashes, the sound fades out at the end.

Step 7, upload both MP4s and a 1280x720 thumbnail frame for each as a release obi-silent-night on
Tbarklay/kids-videos, with notes on which song take was used and anything you had to redo. Push any tool fixes to
the branch.
```

## Timing check

- 25 clips x 7.06 s = 176.5 s, minus 24 dissolves of 1 s = 152.5 s; fitted to a 170 s song that is speed 0.90
  (gentle slow motion, inside the assembler's 0.85-1.15 limit). If the picked take comes out much longer than
  175 s, add a shot rather than slowing further (the assembler would hold the last frame).
- Sleep video: 33 clips at half speed with 3 s dissolves = about 6 minutes per cycle, repeated about 10 times.

## Posting kit (both videos)

**Video 1 title:** Silent Night | Christmas Songs for Kids | Sing with Obi

Description, first line: It's Christmas Eve on the farm: a bright star shines over the barn, the animals snuggle
down in the straw, and Octavia and Obi watch from the window before Grandpa tucks them in. Sing along softly to
Silent Night, the gentlest Christmas lullaby.

**Video 2 title:** Silent Night Christmas Lullabies | 1 Hour Baby Sleep Music | Sing with Obi

Description, first line: One hour of soft Silent Night lullaby music for bedtime: a sleeping farm under the
Christmas star, slow and calm, with no sudden sounds. The song is sung once at the start, then gentle music box
and piano versions play for the rest of the hour.

Thumbnails: video 1, Octavia and Obi at the window looking up at the big golden star (frame f33 after the fix),
words "SILENT NIGHT" in soft gold; video 2, the asleep close-up (f36) darker and blue, words "1 HOUR" and a moon.
No bright reds or busy text on a sleep thumbnail.
