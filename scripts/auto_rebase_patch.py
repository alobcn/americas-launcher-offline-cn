#!/usr/bin/env python3
"""Verify the offline patch against an upstream checkout; auto-rebase if safe.

Usage: python3 scripts/auto_rebase_patch.py /path/to/AmericasLauncher

Fail-closed auto-repair layer for CI:

1. If verify_patches.py passes, do nothing (normal path).
2. If it fails, try regenerating the patch with generate_patch.py against
   this upstream checkout. Regeneration only succeeds when every anchor
   snippet in generate_patch.py still matches upstream exactly once, so it
   covers line drift and context changes *around* the anchors (the diff
   context is refreshed), never a refactor of an anchor itself.
3. The regenerated patch must then pass verify_patches.py AND a real
   `git apply --check` in the upstream tree. Only then is it kept, and the
   workflow may continue to compile/publish; the patch is committed back
   by the workflow's post-release step, i.e. only after a successful
   build and release.
4. Any failure restores the original patch, writes the exact anchor/file
   that conflicted to the run summary, and exits non-zero so the workflow
   stops without releasing. A true refactor (e.g. v3.6.13 renaming
   VodkaContinuedRoot) or a brand-new upstream network feature still
   needs a human rebase; this script deliberately cannot paper over it.

Writes auto-rebase-summary.md next to the repo root and appends it to
$GITHUB_STEP_SUMMARY when running in GitHub Actions.
"""
import os
import pathlib
import subprocess
import sys

# Windows CI stdout defaults to cp1252; summary lines contain emoji.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATCH = ROOT / "patches" / "0001-offline-mode.patch"
SUMMARY = ROOT / "auto-rebase-summary.md"


def run(cmd, cwd=None):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def write_summary(lines):
    text = "\n".join(lines) + "\n"
    SUMMARY.write_text(text, encoding="utf-8")
    print(text)
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(text)


def fail(upstream, stage, detail):
    write_summary([
        "## ❌ Offline patch auto-rebase failed — release stopped",
        "",
        f"- Stage: {stage}",
        f"- Upstream checkout: `{upstream}`",
        "- The original patch was restored unchanged; nothing was released.",
        "- A human rebase is required: update the anchor(s) in "
        "`scripts/generate_patch.py`, regenerate, and re-run.",
        "",
        "```",
        detail[-3000:],
        "```",
    ])
    return 1


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    upstream = pathlib.Path(sys.argv[1]).resolve()
    py = sys.executable

    code, out = run([py, str(ROOT / "scripts" / "verify_patches.py"), str(upstream)])
    if code == 0:
        print(out)
        write_summary([
            "## ✅ Offline patch applies cleanly",
            "",
            "No auto-rebase needed.",
        ])
        return 0

    print("verify_patches failed; attempting auto-rebase by regeneration")
    print(out)
    original = PATCH.read_bytes()

    code, gen_out = run([py, str(ROOT / "scripts" / "generate_patch.py"), str(upstream)])
    if code != 0:
        PATCH.write_bytes(original)
        return fail(upstream, "regenerate (anchor no longer matches upstream)", gen_out)

    regenerated = PATCH.read_bytes()
    if regenerated == original:
        return fail(upstream, "regenerate produced an identical patch",
                    "verify failed but regeneration changed nothing:\n" + out)

    code, verify_out = run([py, str(ROOT / "scripts" / "verify_patches.py"), str(upstream)])
    if code != 0:
        PATCH.write_bytes(original)
        return fail(upstream, "verify regenerated patch", verify_out)

    code, apply_out = run(["git", "apply", "--check", str(PATCH)], cwd=upstream)
    if code != 0:
        PATCH.write_bytes(original)
        return fail(upstream, "git apply --check on regenerated patch", apply_out)

    write_summary([
        "## 🔧 Offline patch auto-rebased",
        "",
        "- The pinned patch no longer matched upstream context, so it was "
        "regenerated with `scripts/generate_patch.py`.",
        "- Every anchor still matched upstream exactly; only drift/context "
        "around the anchors changed.",
        "- Regenerated patch passed `verify_patches.py` and a real "
        "`git apply --check`. Compilation still gates the release, and the "
        "regenerated patch is committed back only after a successful "
        "build + release (post-release step).",
        "",
        "```",
        gen_out,
        verify_out,
        "```",
    ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
