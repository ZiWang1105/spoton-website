#!/usr/bin/env python3
"""Version local photographic media URLs by their current file contents.

Run after media generation finishes. This prevents browsers from retaining an
earlier photograph or video when its filename stays unchanged.
"""

import hashlib
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MEDIA_URL = re.compile(
    r"assets/(?:img|video)/[^\s\"'<>?]+\.(?:webp|png|jpg|jpeg|mp4)(?:\?v=[a-zA-Z0-9_-]+)?"
)


def main():
    versions = {}

    def replace(match):
        path = match.group().split("?", 1)[0]
        if path not in versions:
            source = ROOT / path
            if not source.is_file():
                raise FileNotFoundError(source)
            versions[path] = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
        return f"{path}?v={versions[path]}"

    targets = [ROOT / "index.html", *sorted((ROOT / "assets/js").glob("*.js"))]
    for target in targets:
        previous = target.read_text()
        updated = MEDIA_URL.sub(replace, previous)
        if updated != previous:
            target.write_text(updated)
            print(f"Updated {target.relative_to(ROOT)}")
    print(f"Verified versions for {len(versions)} local media assets")


if __name__ == "__main__":
    main()
