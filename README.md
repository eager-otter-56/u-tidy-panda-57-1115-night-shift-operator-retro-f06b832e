[![make.fun · u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/eager-otter-56/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/eager-otter-56/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

# Night Shift Operator — Retro-Futuristic Mission Patch

A pure-stdlib Python program that procedurally draws one high-contrast
retro-futuristic mission patch for an autonomous night-shift AI operator:
a headset-wearing robot operator silhouetted against a full-moon halo,
ringed by a teal orbit line and a coral lettering band reading
"NIGHT SHIFT / AI OPERATOR".

## Run

```sh
python3 -P -s main.py
```

Writes `entry.png` (1024×1024) to `$MAKEFUN_OUTPUT_DIR` if set, otherwise
`/output/entry.png`. Rendering is deterministic, uses no network and no
third-party packages: shapes are scanline-rasterised at 2× and
box-downsampled for anti-aliasing, lettering is a hand-built stroke font,
and the PNG is written directly with `zlib`/`struct`.

## Licence

MIT — see `LICENSE`.
