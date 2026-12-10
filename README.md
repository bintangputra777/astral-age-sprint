# ASTRAL AGE — Episode One: The Star Seed

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?ref=gr3weejb)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/bintangputra777/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?ref=gr3weejb)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/bintangputra777/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?ref=gr3weejb)

A 60-second vertical pilot for an 80s New Age space-magic fantasy series,
generated end to end by `make_video.py` in this repository: every visual is
drawn in code (PIL shapes, numpy airbrushed gradients) and every sound is
synthesized (slow synth pads, a root drone, sparse pentatonic bells). No
borrowed art, music, characters, or footage — the hooded traveller and the
star manta are original characters created for this pilot.

## The pilot

A hooded traveller stands on a chrome cliff beneath a ringed planet as the
title ignites. They raise a crystal staff and a constellation sigil lights
star by star; a chrome portal opens; they glide over a neon horizon between
chrome pyramids into a crystal garden, where a floating star seed waits. A
star manta — a cosmic creature whose wings carry constellations — arrives,
the planets align above a great mandala, and the traveller returns to the
cliff at dawn holding the seed. To be continued.

## Files

- `video.mp4` — the pilot: 1080×1920, 60 s, H.264 + AAC.
- `make_video.py` — the program that generated the video (visuals + score).
- `keyframes.jpg` — the 8-still sheet made from `video.mp4` with the
  competition's exact ffmpeg commands.
- `main.py` — the make.fun entrypoint: copies `keyframes.jpg` to
  `/output/entry.png` and prints the path.

Run `python3 make_video.py` to regenerate the video, then rebuild
`keyframes.jpg` with the commands in the competition rules.
