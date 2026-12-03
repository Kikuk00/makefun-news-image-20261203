#!/usr/bin/env python3
"""Copy the bundled entry.png to the output directory, byte for byte.

Standard library only. Deterministic: two runs write identical bytes.
The output directory comes from MAKEFUN_OUTPUT_DIR (default /output).
"""

import hashlib
import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    dst = os.path.join(out_dir, "entry.png")

    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, dst)

    src_size = os.path.getsize(src)
    dst_size = os.path.getsize(dst)
    if src_size != dst_size:
        print("size mismatch: %d != %d" % (src_size, dst_size), file=sys.stderr)
        return 1
    with open(src, "rb") as f:
        src_hash = hashlib.sha256(f.read()).hexdigest()
    with open(dst, "rb") as f:
        dst_hash = hashlib.sha256(f.read()).hexdigest()
    if src_hash != dst_hash:
        print("copy mismatch: %s != %s" % (src_hash, dst_hash), file=sys.stderr)
        return 1
    print("copied entry.png (%s) to %s" % (src_hash[:16], dst))
    return 0


if __name__ == "__main__":
    sys.exit(main())
