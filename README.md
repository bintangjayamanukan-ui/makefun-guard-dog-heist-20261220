# World's Worst Guard Dog: The Snack Heist

![make.fun bounty](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)
![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/bintangjayamanukan-ui/makefun-guard-dog-heist-20261220/rank.svg)
![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/bintangjayamanukan-ui/makefun-guard-dog-heist-20261220/reward.svg)

Entry for the make.fun bounty
[World's Worst Guard Dog: The Snack Heist](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a).

## The scene

A completely wordless flat-colour cartoon. It is the middle of the night in a
cosy kitchen, and the guard dog — cap on, collar tag shining, tail wagging
hard enough to blur — is absolutely delighted to help. Chest puffed out with
dopey pride, tongue lolling, eyes sparkling up in admiration, it stretches
one paw out so the tiny raccoon intruder can rest its dangling foot on it,
while the other paw holds the loot sack open at its feet. The raccoon,
bandit mask on and cheeks stuffed, sits on the counter hugging the whole
cookie jar, blissfully smug, one cookie clamped in its grin and another
already tossed toward the sack. Behind them: a raided upper cabinet, a lower
cabinet door hanging open on snack bags, crumbs, and a trail of muddy little
paw prints across the floor. No letters, captions or signage anywhere — the
joke is all in the faces and poses.

## How it works

`main.py` is a single self-contained Python program using **only the standard
library** (`math`, `os`, `struct`, `zlib`) — no PIL, no numpy. It contains a
tiny scanline rasterizer (rectangles, ellipses, polygons, thick lines, arcs)
that draws the scene on a 2x supersampled canvas, box-downsamples it for
anti-aliased edges, and encodes the result as a 1024x1024 PNG by hand.

## Run it

```sh
python3 main.py
```

That writes `/output/entry.png`. For local testing, point it somewhere else:

```sh
MAKEFUN_OUTPUT_DIR=./output-test python3 main.py
# writes ./output-test/entry.png (1024x1024, well under 1 MiB)
```

## License

MIT — see [LICENSE](LICENSE).
