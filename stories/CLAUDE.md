# Manhwa recap stories: rules for every episode

- **No background music.** Narration and sound only. Don't pass --music to assemble_episode.py, and don't render
  or add music tracks for new episodes. (The owner doesn't like the background music.)
- Original stories and characters only: borrow genre conventions (systems, regression, hunters, revenge), never
  an existing manhwa's plot, characters, names or look.
- **Two voices:** the narrator, and the System (lines starting `SYSTEM:` in a script are read in the System's voice).
  Both are designed voices: make samples with `stories/tools/design_voice.py <series> narrator|system`, let the owner
  pick, save the pick as `refs/narrator.wav` / `refs/system.wav` and set `voice` and `voice_text` in cast.json.
  `[image: same]` keeps the previous picture on screen (used for System lines over the same scene).
- **On-screen text:** never ask the image model for readable text. Only **ranking boards** and **character stat
  windows** get text on screen, drawn exactly by the assembler: `[ui: ranking | ...]` and `[ui: status | ...]` after a
  beat's image tag (format in stories/tools/ui_overlay.py). **No pop-ups for the System's spoken lines**: her voice
  carries them. Keep the numbers consistent with the narration and earlier episodes.
- **Episodes and compilations:** each episode has a `## Cold open` and ends on a "Next time on..." beat. For a long
  compilation, assemble episode 1 with `--compilation first` and every later episode with `--compilation next` (drops
  the cold open and the "Next time" ending), then join them, so one episode flows straight into the next. No recaps of
  earlier episodes inside an episode.
- **Hair:** never put a hairstyle (spiky, messy...) in the style line; it applies to everyone. Each character's hair
  belongs in their own cast description.
- **Review copies** (the small file uploaded to GitHub): `ffmpeg -i final/<ep>.mp4 -vf scale=1280:-2 -c:v libx264 -preset slow
  -crf 26 -g 60 -movflags +faststart -c:a aac -b:a 128k final/<ep>_review.mp4`. The `-g 60 -movflags +faststart` part
  keeps it from freezing when streamed in a browser.
- **Smooth camera moves:** assemble_episode.py now renders each picture's slow zoom or pan with sub-pixel precision
  (OpenCV) and eases it in and out. The old ffmpeg zoompan moved in whole pixels, so the pans and zooms shook. If
  OpenCV is missing it falls back to the old way, so keep `opencv-python` installed (WanGP already needs it).
- **Characters act, they don't pose.** Every `[image: ...]` names an action and an emotion: who is doing what, and how
  it feels ("Yun-jae slams his palm on the deck, eyes blazing", not "Yun-jae sitting on the raft"). At most about 1 in 6
  beats may be a calm or still shot. Vary the camera: close-ups on faces at emotional moments, low angles for power,
  over-the-shoulder for conversations, wide shots for scale. build_episode.py adds an acting line to every shot with
  people, and the cast negative prompt rejects blank faces and idle poses. When reviewing, re-render any picture where
  the people are just standing or sitting with blank faces.
- **A new camera angle, not just a closer zoom** (owner's note, Dec 2026, episode 3). When a scene runs over several
  beats, don't lean on `[image: same]` or `--cut-every` zooms of one picture: back to back, they read as the same
  image slightly bigger. Give each beat its own picture of the same moment from a different camera: wide, then a
  close-up on a face, then over the shoulder, a low angle, a detail (hands, the object), the other person's
  reaction. Keep `[image: same]` for at most one beat in a row (a System line over the scene it comments on).
- **Episode length: about 30 minutes** (owner's rule, Dec 2026, from episode 5 on). That's about 4,800-5,000
  narrated words and 220-240 beats (the narrator reads about 160 words a minute). Fill it with story, not padding:
  more scenes and more happening in each one, with a cliffhanger or reveal every 5-7 minutes so the retention graph
  doesn't sag in the middle. The cold open stays fast (under 40 seconds) and the "Next time" ending stays.

