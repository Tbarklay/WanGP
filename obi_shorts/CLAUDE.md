# Sing with Obi: rules for every video

These come from the channel's analytics: thumbnails and titles already get clicked (6-11% CTR), but kids leave
after 35-55 seconds (21-32% average viewed). Retention is what makes YouTube keep recommending a video. The best
retention so far is the rain-rescue video (61%, a real story with a problem to solve each verse) and the 20-minute
compilation (59%). Follow these rules when writing or rendering any Obi video.

## Audio first: the song is what hooks a kid
The music and the singing decide whether a child stays, more than the pictures. So every video is made in this order:
1. Write the lyrics (short lines, one syllable per beat, close to the classic melody) and the music style.
2. Render the song: at least 8 takes with the channel's chosen music model and reference singer (see the song
   bake-off notes in the README once it has run). Listen to every take; keep only natural, warm, clearly sung ones.
3. Send the owner the best 2-3 takes as short MP3s in a release and **wait for the owner's pick** before making any
   picture. The pictures are timed to the chosen song.
4. Only then keyframes and clips. Sound effects are few and soft; the song is never buried.
One recognisable singer for the whole channel: once a take is chosen as the channel voice, pass it as the Reference
Timbre (ACE-Step audio_prompt_type "B", audio_guide2) on every new song, so every video sounds like the same singer.

## Characters
- **Octavia** (renamed from Lily in Dec 2026): the little girl, about 5, curly brown pigtails with yellow bows. Same
  look and reference picture as Lily; only the name changes, in cast.json, lyrics and descriptions from now on.
  Already-posted videos keep their sung "Lily". She is the star of the routine videos (morning, bedtime, school).
- **Santa** (Christmas videos only): a classic jolly Santa with a white beard, red suit with white fur and a black belt.
  Make his reference picture first and use {santa} in every shot he is in. He is welcome when the story is about him;
  a Santa the video model adds on its own to another story is still a stranger to remove.

## Song format that works for famous songs (from a 554K-view Jingle Bells video, Dec 2026)
- **Original story verses + the famous chorus as the hook.** Short rhyming verses that narrate exactly what is on screen
  ("Santa opens up his sack... pulls on his boots and belt so tight"), and the famous public-domain chorus every
  30-45 s (first time by 0:30). Viewers who searched the song get it quickly and again and again.
- **A routine is enough, no conflict needed**: a day in the character's life, step by step (wake up, get dressed,
  check the list, visit the workshop, load the sleigh, fly, deliver, good night). Each step is one or two shots.
- **Sound words kids join in on**: knock knock, tick tock, ho ho ho, check check check.
- Open on a cozy, curious moment with a sound (a knock at the door), not a slow establishing shot.
- 3-4 minutes. Only public-domain words of the famous song; write every other line ourselves.

## Writing a shot list
1. **The song starts within 3 seconds.** No slow scenery or empty establishing shots, no long instrumental intro.
   Shot 01 already shows characters doing something fun (there is no intro card in front any more).
2. **Obi only where he belongs.** In farm and Obi-story videos he is the star, and early. In other songs (American
   folk songs, ball game, school, wildlife, seasonal songs) he appears only if the story naturally has a dog in it;
   forcing him in hurts the channel. The goodbye card still shows him at the end of every long video.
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
8. Classic public-domain songs parents search for, or originals with the same pull. **Titles always follow one
   format** (owner's rule, Dec 2026): `<Song or topic> | <Series> | Sing with Obi`, no emojis, e.g.
   "ABC Phonics Song | Musical Learning for Toddlers | Sing with Obi",
   "Wheels on the Bus | Classic Nursery Rhymes | Sing with Obi".
   Series: **Musical Learning for Toddlers** (ABC, colors, numbers, shapes, routines...), **Classic Nursery Rhymes**
   (songs), or **Christmas Songs for Kids** (Christmas videos only), e.g. "Jingle Bells | Christmas Songs for Kids |
   Sing with Obi". The story hook goes on the thumbnail and in the description's first line, not in the title. The first part is the name parents search for ("Counting 1 to 10 Song", "Colors Song"), not a story hook.

9. **A toddler must be able to follow the story with the sound off.** Every verse's problem and payoff has to be
   visible in the picture, not only in the lyrics: if the joke is "the wrong gift", first show whose gift it is (a
   picture tag, the animal pointing at it). One simple problem per video that a 3-year-old gets (stuck, lost, broken,
   missing), not a chain of mix-ups. White gags on white animals (bubbles on lambs) don't read: pick a contrasting color.
10. **Keep every character on model in every shot.** Obi's face, Octavia's age and hair, Grandpa's beard and every animal's
   colors must match their reference picture. A horse that changes color or an Obi with a different face is a reject,
   even if the shot is otherwise good.
11. **Vary the look.** Not every shot in the same setting and framing (all red barn wall, or all blue night with the
   moon top right): each verse gets its own spot (inside the barn, the snowy yard, the pond, the hill) and the color
   palette changes with the story (warm barn, cold blue night, golden ending).
12. **Nothing scary or wrong-sized.** No screaming open-mouthed faces, no yeti-like snow monsters, no faces on objects,
   no giant chicks; a sleigh is horse-drawn and big enough for the farmer, Octavia and Obi.

13. **No pasted cut-outs and no staring line-ups** (Ants v2, Dec 2026, scored worse than v1). Never build a shot by
   pasting reference cut-outs onto a background plate: they look like flat stickers, stand still, and the video model
   then morphs their numbers. And never fill time with characters standing in a row staring at the camera. Every shot
   is a real keyframe (Qwen Image Edit with the refs) animated with Wan, characters big enough to see faces (at least
   a third of the frame height) and doing something: marching, jumping, reacting. For a crowd that must be counted,
   one medium-wide keyframe per verse is enough, with the count overlay in the corner; the rest of the verse follows
   the hero character up close. Don't repeat one shot template every verse.

Run `python obi_shorts/tools/build_shots.py check <shot list>` after writing: it warns about the mistakes above
that can be spotted in the text.

## Rendering and assembling
- **Sound effects are subtle.** The owner finds loud animal noises obnoxious. The song already sings "moo" and "baa",
  so don't add an animal-noise effect on every animal: use effects only for a story moment (a splash, a bell, a POOF),
  at most one every 10 s or so. assemble_shots.py now mixes them softly under the song (--sfx-volume, default 0.3)
  with soft fades; --no-sfx leaves them all out.
- **Songs must sound like real singers, not robotic.** build_shots.py song now uses the XL 4B model with the 4B lyric
  LM and adds natural-vocal style words. Lyrics: short lines, one syllable per beat, close to the classic melody
  (crowded lines make the singer rush and sound synthetic). Render at least 8 takes and listen to every one: reject
  takes with metallic, warbly or buzzy vowels, swallowed words or a flat, auto-tuned sound. Put the best 2-3 takes
  (with their timestamps of any weak spots) in the release notes so the owner can pick by ear.
- **Every word clear.** Score each take line by line with Whisper against the lyrics and reject any take where a
  line is mis-heard or slurred (Ants v2: "eight by eight", "shut the gate", "take a dive"). Never speed a take up
  afterwards; pick the tempo in the render. Numbers and rhyme words go on strong beats with room around them.
- **One take, one singer.** Render the whole song in one take (ACE-Step handles 3-4 minutes), always with the channel
  voice as Reference Timbre. Don't stitch verses from different takes: in the Ants song verses 1-2 and 3-10 came out
  as two different singers, which no amount of mixing can fix. If a take has one bad spot, render more full takes.
  Only if stitching can't be avoided: every piece uses the same reference voice and seed, and listen to every join.
- **Even volume across the whole song.** A song stitched from several takes has pieces at different volumes (the Ants
  song swung from -9 to -23 dB within verses). Before cutting pictures to it, measure the loudness every half second
  and level it smoothly (a slow automatic gain over a ~2.5 s window, smoothed over ~1.5 s, then -14 LUFS), not one
  gain per verse: the joins don't fall on verse starts. Sung lines should all sit at about the same level; only the shouts and cheers ("boom boom boom", "hurrah", "ho ho ho") may stand out, about 2-3 dB louder, so after levelling lift them back up by that much. Check that the half-second levels of the sung lines stay within a few dB.
- Never hold or freeze a frame to fill time. If a clip is shorter than its slot (lip-synced lines often are), cut
  to the next shot early or add a shot. assemble_shots.py runs a frozen-frame check on every video it writes and
  prints the times to fix.
- Lip-synced shots play at normal speed, starting exactly on their line.
- **No mouthing along (owner's rule, Dec 2026).** The video model makes everyone move their lips all the time, which
  looks bad. build_shots.py now keeps mouths still in every animated clip (prompt + negative prompt). Only a shot
  marked `[sing]` (characters really sing on screen) or `[lipsync: ...]` (a spoken line) gets moving mouths, and only
  when the owner asks for it. In shot lists, don't describe characters as "singing" or "with open mouths" unless that
  shot is meant to sing: use "smiling", "cheering", "clapping", "dancing" instead, so the keyframes have closed or
  smiling mouths too.
- The goodbye card (cards/obi_outro.mp4) is added automatically to the end of every long video, never to Shorts.
  **No intro card in front** (since Nov 2026): every video's retention graph lost 55-65% of viewers by 0:30, and the
  5-second branding card is the first thing they saw. `--intro` puts it back if a test ever calls for it.
- **The first 3 seconds are the hook**: open on the most exciting or funny shot of the video (a splash, a crash, a
  surprise, animals running at the camera), with the song already playing. Farm Parade (busy, bouncy from the first
  second) kept 47% at 0:30; Snow Day (slow wake-up) kept 20%.
- Before uploading, make a per-second contact sheet and check every shot: no extra characters, no text in the
  picture, no strangers, ears floppy, nothing frozen, every character on model (rule 10). Then watch the whole video
  with the sound off and write one line per verse saying what a toddler would think is happening; if it doesn't match
  the story, fix the shots before uploading.
- Upload each video as a GitHub release on Tbarklay/kids-videos, with notes on what was fixed.
