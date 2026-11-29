#!/usr/bin/env python3
"""Entry program for make.fun bounty news-image-20261128.

Decodes the pre-built poster stored as a single line of base64 in
assets/entry.png.b64 and writes the PNG to the output location.

Standard library only; no network access. The stored asset is fixed,
so every run writes byte-identical output.

Usage:
    python3 main.py [output-path]

The output path defaults to /output/entry.png when the /output
directory exists, and to out/entry.png beside this file otherwise.
Set OUTPUT_PATH to override the default.
"""

import base64
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "assets", "entry.png.b64")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def choose_output():
    if len(sys.argv) > 1:
        return sys.argv[1]
    override = os.environ.get("OUTPUT_PATH")
    if override:
        return override
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join(HERE, "out", "entry.png")


def main():
    with open(ASSET, "r", encoding="ascii") as handle:
        text = handle.read().strip()
    png = base64.b64decode(text, validate=True)
    if not png.startswith(PNG_SIGNATURE):
        raise ValueError("stored poster asset is not a PNG file")
    dest = choose_output()
    folder = os.path.dirname(dest)
    if folder:
        os.makedirs(folder, exist_ok=True)
    if os.path.exists(dest):
        with open(dest, "rb") as handle:
            if handle.read() == png:
                print("unchanged %s (%d bytes, sha256 %s)"
                      % (dest, len(png), hashlib.sha256(png).hexdigest()))
                return
    with open(dest, "wb") as handle:
        handle.write(png)
    print("wrote %s (%d bytes, sha256 %s)"
          % (dest, len(png), hashlib.sha256(png).hexdigest()))


if __name__ == "__main__":
    main()
