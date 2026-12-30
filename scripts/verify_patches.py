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
        expected = int(m.group(1)) - 1 if int(m.group(1)) > 0 else 0
        i += 1
        hunk = []
        while i < len(patch_lines) and not patch_lines[i].startswith("@@ "):
            hunk.append(patch_lines[i])
            i += 1
        # Like `git apply`, tolerate pure line-number drift: upstream inserting
        # or deleting lines above a hunk must not fail verification when the
        # hunk's old side (context + deleted lines) still matches verbatim.
        # Find the match nearest the recorded start; no match = real conflict.
        old_side = [line[1:] for line in hunk if line[:1] in (" ", "-")]
        candidates = [
            at for at in range(pos, len(src) - len(old_side) + 1)
            if src[at:at + len(old_side)] == old_side
        ] if old_side else [max(pos, min(expected, len(src)))]
        if not candidates:
            raise SystemExit(
                f"{rel}: context mismatch near upstream line {expected + 1}: "
                f"{old_side[0]!r}" if old_side else f"{rel}: empty hunk")
        start = min(candidates, key=lambda at: abs(at - expected))
        out.extend(src[pos:start])
        pos = start
        for line in hunk:
            tag, body = line[:1], line[1:]
            if tag == " ":
                out.append(body)
                pos += 1
            elif tag == "-":
                pos += 1
            elif tag == "+":
                out.append(body)
            elif tag == "\\":
                pass
            else:
                raise SystemExit(f"{rel}: bad patch line {line!r}")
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
