#!/usr/bin/env python3
"""Print the Cosign verify command, or skip when no image digest is configured.

Does not call Cosign or the network. Set COSIGN_IMAGE to a digest reference
(registry/name@sha256:...) when a signed image exists.
"""

from __future__ import annotations

import os
import sys


def main(argv: list[str] | None = None) -> int:
    del argv
    image = os.getenv("COSIGN_IMAGE", "").strip()
    if not image:
        print("cosign_verify_skipped")
        return 0
    if "@sha256:" not in image:
        print("COSIGN_IMAGE must be a digest reference (name@sha256:...)", file=sys.stderr)
        return 1
    print(f"cosign verify --key env://COSIGN_PUBLIC_KEY {image}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
