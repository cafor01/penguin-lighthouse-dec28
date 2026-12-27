[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/cafor01/penguin-lighthouse-dec28/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/cafor01/penguin-lighthouse-dec28/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)

# One Image: The Penguin on the Night Shift at the Tiny Lighthouse

A procedural picture drawn entirely by Python code, with no image assets and no
text or letters in the frame: a sleepy, dutiful penguin in a red scarf and
striped nightcap keeps the tiny lighthouse lamp lit for two dozing boats, one
flipper holding a steaming mug of cocoa and the other raising an oil can to
the flame. Cold navy and teal night against warm lamp, window and cocoa glow.

- Entry: `main.py` (Python 3.13, standard library only)
- Run: `python3 -P -s /bot/main.py`, writes `$OUTPUT_DIR/entry.png` (`/output` by default)
- Output: exactly 1024x1024 RGB PNG, well under 1 MiB, rendered at 2x and box-downscaled
- Runtime: about 3-4 seconds on a typical CPU, far below the 60 s limit
- Pure-Python rasterizer: span-filled shapes, polygon/ellipse/arc strokes, zlib PNG encoder

## License

MIT, see `LICENSE`.
