#!/usr/bin/env python3
"""Verify patches/*.patch apply cleanly to an upstream checkout, in memory.

Usage: python3 scripts/verify_patches.py /path/to/AmericasLauncher

Reads upstream files as text only; never executes upstream code and never
writes into the upstream tree. Exits non-zero with the exact file/hunk when
context no longer matches (i.e. the patch needs a rebase). CI additionally
runs a real `git apply --check` before building.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def apply_in_memory(original: str, patch_lines, rel: str) -> str:
    src = original.splitlines(keepends=True)
    out, pos, i = [], 0, 0
    while i < len(patch_lines):
        m = HUNK.match(patch_lines[i])
        if not m:
            raise SystemExit(f"{rel}: expected hunk header, got {patch_lines[i]!r}")
        start = int(m.group(1)) - 1 if int(m.group(1)) > 0 else 0
        if start < pos:
            raise SystemExit(f"{rel}: overlapping hunks")
        out.extend(src[pos:start])
        pos = start
        i += 1
        while i < len(patch_lines) and not patch_lines[i].startswith("@@ "):
            line = patch_lines[i]
            tag, body = line[:1], line[1:]
            if tag == " ":
                if pos >= len(src) or src[pos] != body:
                    raise SystemExit(f"{rel}: context mismatch at upstream line {pos + 1}: {body!r}")
                out.append(body)
                pos += 1
            elif tag == "-":
                if pos >= len(src) or src[pos] != body:
                    raise SystemExit(f"{rel}: deleted-line mismatch at upstream line {pos + 1}: {body!r}")
                pos += 1
            elif tag == "+":
                out.append(body)
            elif tag == "\\":
                pass
            else:
                raise SystemExit(f"{rel}: bad patch line {line!r}")
            i += 1
    out.extend(src[pos:])
    return "".join(out)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    upstream = pathlib.Path(sys.argv[1])
    patches = sorted((ROOT / "patches").glob("*.patch"))
    if not patches:
        raise SystemExit("no patches found")
    # Overlay of already-patched file contents, so later patches see earlier ones.
    overlay = {}
    for patch in patches:
        current, buf = None, []
        sections = []
        for line in patch.read_text(encoding="utf-8").splitlines(keepends=True):
            if line.startswith("diff --git "):
                if current:
                    sections.append((current, buf))
                current = line.split(" b/", 1)[1].strip()
                buf = []
            elif line.startswith(("--- ", "+++ ", "new file mode ", "deleted file mode ",
                                   "old mode ", "new mode ", "index ", "similarity ",
                                   "rename ", "copy ")):
                continue
            else:
                buf.append(line)
        if current:
            sections.append((current, buf))
        for rel, lines in sections:
            if rel in overlay:
                original = overlay[rel]
            else:
                target = upstream / rel
                original = target.read_text(encoding="utf-8") if target.exists() else ""
            overlay[rel] = apply_in_memory(original, lines, rel)
            print(f"OK  {patch.name}  {rel}")
    print(f"All {len(patches)} patch(es) apply cleanly (in-memory check).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
