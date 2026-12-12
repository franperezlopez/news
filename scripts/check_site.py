#!/usr/bin/env python3
"""Check the Pages artifact (public/) before it is deployed.

Fails (exit 1) when a local reference is broken: a relative src/href or
data-background-* path that does not exist inside public/. Remote URLs
(R2 media, external links) are not checked here.
"""

import re
import sys
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"
REF = re.compile(r"""(?:src|href|data-background-video|data-background-image)=["']([^"'#?]+)""")
REMOTE = re.compile(r"^(https?:|data:|mailto:|#|//)")


def main():
    if not (PUBLIC / "index.html").exists():
        print("public/index.html is missing: nothing to deploy")
        return 1
    broken = []
    pages = sorted(PUBLIC.rglob("*.html"))
    for page in pages:
        text = page.read_text(encoding="utf-8", errors="replace")
        for m in REF.finditer(text):
            ref = m[1]
            if REMOTE.match(ref):
                continue
            if not (page.parent / ref).resolve().exists():
                broken.append((page.relative_to(PUBLIC).as_posix(), ref))
    print(f"checked {len(pages)} HTML pages")
    for page, ref in broken:
        print(f"BROKEN {page} -> {ref}")
    print("OK" if not broken else f"{len(broken)} broken local reference(s)")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
