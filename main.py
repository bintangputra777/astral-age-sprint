#!/usr/bin/env python3
"""ASTRAL AGE — Episode One: The Star Seed (make.fun entry).

The video (video.mp4) was generated end to end by make_video.py in this
repository: every visual drawn in code, every sound synthesized. This
entrypoint hands the judge the keyframe sheet made from that video.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    sheet = os.path.join(HERE, "keyframes.jpg")
    if not os.path.isfile(sheet):
        raise SystemExit("keyframes.jpg missing next to main.py")
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"),
                       "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(sheet, out)
    print(out)


if __name__ == "__main__":
    main()
