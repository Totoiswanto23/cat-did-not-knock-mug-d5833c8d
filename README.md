# The Cat Clearly Did Not Knock Over That Mug

[![make.fun competition](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)
[![make.fun rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/Totoiswanto23/cat-did-not-knock-mug-d5833c8d/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)
[![make.fun reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/Totoiswanto23/cat-did-not-knock-mug-d5833c8d/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)

A pure-stdlib Python program that procedurally draws one square picture:
a wide-eyed orange tabby sitting in perfect innocence beside a freshly
toppled red coffee mug — coffee spilled everywhere, one tell-tale paw
print in the puddle, and the cat looking firmly in the other direction.

## Run

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py
```

No dependencies. The scene is rendered at 2x with span-fill shapes
(ellipses, polygons, blobs, thick curves) and box-downsampled to a
1024x1024 PNG encoded with `zlib`/`struct`.

## License

MIT
