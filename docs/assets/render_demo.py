#!/usr/bin/env python3
"""Render a 15-second offline terminal demo GIF and sanitized transcript for skill-pack-check.

Runs the real `skills/skill-pack-check/scripts/check.py` CLI directly against the
bundled skill directory and repository test fixtures:
  1. `tests/fixtures/shared/skill --format markdown` -> exit 1 (`OUTSIDE_PACKAGE`),
     followed by `tests/fixtures/missing` -> exit 1 (`MISSING_FILE`).
  2. `skills/skill-pack-check` -> exit 0 (`clear_within_scope`, `not_checked: FENCED_CODE`).
  3. `tests/fixtures/nonexistent` -> exit 2 (`input_error`, `INPUT_INVALID`).

Usage (from repository root, requires Pillow locally for GIF rendering):
    python -B docs/assets/render_demo.py
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any

ASSETS_DIR = Path(__file__).resolve().parent
REPO_ROOT = ASSETS_DIR.parents[1]
CLI_REL = "skills/skill-pack-check/scripts/check.py"
CLI_PATH = REPO_ROOT / CLI_REL
SHARED_REL = "tests/fixtures/shared/skill"
MISSING_REL = "tests/fixtures/missing"
SELF_REL = "skills/skill-pack-check"
ABSENT_REL = "tests/fixtures/nonexistent"

_HOME_USER = Path.home().name
_FORBIDDEN_PARTS = [
    r"(?<![A-Za-z])[A-Za-z]:[\\/]+",
    r"/(?:Users|home)/",
    r"AppData",
    r"/(?:Volumes|mnt|media)/",
    r"(?:sk-|ghp_|github_pat_|AKIA|AIza|xoxb-)[A-Za-z0-9_\-]+",
]
if len(_HOME_USER) >= 3:
    _FORBIDDEN_PARTS.insert(0, re.escape(_HOME_USER))
FORBIDDEN_RE = re.compile("|".join(_FORBIDDEN_PARTS), re.IGNORECASE)


def _path_variants(path_obj: Path) -> set[str]:
    raw_forms = {str(path_obj)}
    try:
        raw_forms.add(str(path_obj.resolve()))
    except OSError:
        pass
    variants: set[str] = set()
    for form in raw_forms:
        variants.add(form)
        variants.add(form.replace("\\", "/"))
        variants.add(form.replace("/", "\\"))
        variants.add(form.replace("\\", "\\\\"))
    return variants


def _sanitize_text(text: str) -> str:
    """Redact any host-specific paths, usernames, or token-like strings."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")

    replacements: list[tuple[Path, str]] = [
        (Path(sys.executable), "<PYTHON>"),
        (Path(sys.executable).parent, "<PYTHON_DIR>"),
        (Path(sys.prefix), "<PYTHON_DIR>"),
        (Path(sys.base_prefix), "<PYTHON_DIR>"),
        (REPO_ROOT, "<REPO_ROOT>"),
        (Path.home(), "<USER_HOME>"),
    ]
    pairs: list[tuple[str, str]] = []
    for path_obj, token in replacements:
        for variant in _path_variants(path_obj):
            if variant:
                pairs.append((variant, token))
    for raw, token in sorted(pairs, key=lambda item: len(item[0]), reverse=True):
        cleaned = cleaned.replace(raw, token)

    cleaned = re.sub(
        r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"']+",
        "<USER_HOME>",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"/(?:Users|home)/[^/\s\"']+", "<USER_HOME>", cleaned)
    cleaned = re.sub(
        r"(?:sk-|ghp_|github_pat_|AKIA|AIza|xoxb-)[A-Za-z0-9_\-]+",
        "<REDACTED_SECRET>",
        cleaned,
    )
    _assert_sanitized(cleaned, "transcript")
    return cleaned


def _assert_sanitized(text: str, label: str) -> None:
    match = FORBIDDEN_RE.search(text)
    if match:
        raise RuntimeError(f"Sanitization check failed in {label}: {match.group(0)!r}")


def _run_cli(*args: str) -> tuple[subprocess.CompletedProcess[str], float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI_PATH), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return proc, (time.perf_counter() - t0) * 1000.0


def _load_font(paths: list[str], size: int) -> Any:
    from PIL import ImageFont

    for fp in paths:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _write_demo_gif(
    gif_path: Path,
    shared_md_lines: list[str],
    missing_rep: dict[str, Any],
    self_rep: dict[str, Any],
    err_rep: dict[str, Any],
    shared_ms: float,
    self_ms: float,
    shared_exit: int,
    missing_exit: int,
    self_exit: int,
    err_exit: int,
) -> None:
    """Render a crisp 15-second terminal demo GIF (1040x500, 12 frames = 15,000 ms)."""
    from PIL import Image, ImageDraw

    width, height = 1040, 500
    font_candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    bold_candidates = [
        "C:/Windows/Fonts/consolab.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "DejaVuSansMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]

    font = _load_font(font_candidates, 14)
    font_bold = _load_font(bold_candidates, 14)
    font_title = _load_font(bold_candidates, 14)
    font_small = _load_font(font_candidates, 13)

    c_bg = "#0b1020"
    c_chrome = "#111933"
    c_border = "#253252"
    c_text = "#e2e8f0"
    c_muted = "#94a3b8"
    c_cyan = "#38bdf8"
    c_green = "#34d399"
    c_red = "#f87171"
    c_amber = "#fbbf24"

    md_row = next(ln for ln in shared_md_lines if ln.startswith("| OUTSIDE_PACKAGE"))
    md_cols = [col.strip() for col in md_row.strip().strip("|").split("|")]
    md_code, md_src, md_line, md_target, md_detail = md_cols
    miss_issue = missing_rep["issues"][0]
    nc = self_rep["not_checked"][0]
    err_issue = err_rep["issues"][0]

    s1_cmd: list[tuple[str, bool, str]] = [
        (c_cyan, True, f"$ python {CLI_REL} {SHARED_REL} --format markdown"),
    ]
    s1_body: list[tuple[str, bool, str]] = [
        (c_red, True, f"[FINDINGS] exit={shared_exit} | status=\"findings\" | checked_references=1 | {shared_ms:.0f} ms offline"),
        (c_muted, False, "  | Code            | Source   | Line | Target                 |"),
        (c_red, False, f"  | {md_code:<15} | {md_src:<8} | {md_line:<4} | {md_target:<22} |"),
        (c_text, False, f"    Detail: {md_detail}"),
        (c_muted, False, ""),
        (c_cyan, True, f"$ python {CLI_REL} {MISSING_REL}"),
        (
            c_red,
            True,
            f"[FINDINGS] exit={missing_exit} | code=\"{miss_issue['code']}\" | {miss_issue['source']}:{miss_issue['line']}",
        ),
        (c_amber, False, f"  - target: \"{miss_issue['target']}\"  ({miss_issue['detail']})"),
    ]

    s2_cmd: list[tuple[str, bool, str]] = [
        (c_cyan, True, f"$ python {CLI_REL} {SELF_REL}"),
    ]
    s2_body: list[tuple[str, bool, str]] = [
        (
            c_green,
            True,
            f"[CLEAR] exit={self_exit} | status=\"{self_rep['status']}\" | checked_references={self_rep['checked_references']} | {self_ms:.0f} ms",
        ),
        (
            c_text,
            False,
            f"  - metadata.name: \"{self_rep['metadata']['name']}\" | issues: {json.dumps(self_rep['issues'])}",
        ),
        (
            c_amber,
            False,
            f"  ! not_checked[0]: {nc['code']} at {nc['source']}:{nc['line']} ({nc['detail']})",
        ),
        (c_green, True, f"$ echo $?  -> {self_exit}  (static scope only; code blocks never executed)"),
    ]

    s3_all: list[tuple[str, bool, str]] = [
        *s2_cmd,
        *s2_body,
        (c_muted, False, ""),
        (c_cyan, True, f"$ python {CLI_REL} {ABSENT_REL}"),
        (
            c_amber,
            True,
            f"[ERROR] exit={err_exit} | status=\"{err_rep['status']}\" | code=\"{err_issue['code']}\"",
        ),
        (c_amber, False, f"  - detail: \"{err_issue['detail']}\""),
        (c_muted, False, ""),
        (c_cyan, False, "Bundled fixture replay | Python 3.11+ stdlib | Read-only static check | Exit 0 / 1 / 2"),
    ]

    # 12 frames totaling exactly 15,000 ms
    frame_specs: list[tuple[str, list[tuple[str, bool, str]], int, float, str]] = [
        ("1/3 Boundary Findings (exit 1)", s1_cmd, 700, 0.08, c_red),
        ("1/3 Boundary Findings (exit 1)", s1_cmd + s1_body[:3], 1200, 0.18, c_red),
        ("1/3 Boundary Findings (exit 1)", s1_cmd + s1_body[:4], 1200, 0.27, c_red),
        ("1/3 Boundary Findings (exit 1)", s1_cmd + s1_body[:6], 900, 0.35, c_red),
        ("1/3 Boundary Findings (exit 1)", s1_cmd + s1_body, 2200, 0.43, c_red),
        ("2/3 Self-Contained (exit 0)", s2_cmd, 700, 0.52, c_green),
        ("2/3 Self-Contained (exit 0)", s2_cmd + s2_body[:2], 1100, 0.61, c_green),
        ("2/3 Self-Contained (exit 0)", s2_cmd + s2_body[:3], 1200, 0.70, c_green),
        ("2/3 Self-Contained (exit 0)", s2_cmd + s2_body, 1900, 0.78, c_green),
        ("3/3 Invalid Input (exit 2)", s3_all[:7], 800, 0.85, c_amber),
        ("3/3 Invalid Input (exit 2)", s3_all[:9], 1100, 0.92, c_amber),
        ("3/3 Invalid Input (exit 2)", s3_all, 2000, 1.00, c_amber),
    ]

    total_ms = sum(spec[2] for spec in frame_specs)
    assert total_ms == 15000, f"Expected 15000 ms total duration, got {total_ms}"

    frames: list[Image.Image] = []
    durations: list[int] = []
    max_text_right = 0.0

    for stage_label, lines, duration_ms, progress, bar_color in frame_specs:
        img = Image.new("RGB", (width, height), c_bg)
        draw = ImageDraw.Draw(img)

        draw.rounded_rectangle([(8, 8), (width - 9, height - 9)], radius=14, fill=c_bg, outline=c_border, width=2)
        draw.rounded_rectangle([(10, 10), (width - 11, 48)], radius=12, fill=c_chrome)
        draw.rectangle([(10, 34), (width - 11, 48)], fill=c_chrome)
        draw.line([(10, 48), (width - 11, 48)], fill=c_border, width=1)

        draw.ellipse([(26, 23), (38, 35)], fill="#ef4444")
        draw.ellipse([(46, 23), (58, 35)], fill="#f59e0b")
        draw.ellipse([(66, 23), (78, 35)], fill="#10b981")

        draw.text((96, 21), "skill-pack-check — Static Skill Portability Checker", fill=c_text, font=font_title)
        pill_w = 278
        draw.rounded_rectangle([(width - pill_w - 22, 17), (width - 22, 41)], radius=10, fill="#1e293b", outline="#334155")
        pill_text_w = draw.textlength(stage_label, font=font_small)
        pill_x = width - pill_w - 22 + (pill_w - pill_text_w) / 2
        draw.text((pill_x, 22), stage_label, fill=c_cyan, font=font_small)

        y = 66
        line_h = 30 if len(lines) <= 10 else 28
        for color, is_bold, text in lines:
            _assert_sanitized(text, f"GIF frame ({stage_label})")
            fnt = font_bold if is_bold else font
            if text:
                tw = draw.textlength(text, font=fnt)
                max_text_right = max(max_text_right, 28 + tw)
                draw.text((28, y), text, fill=color, font=fnt)
            y += line_h

        assert y <= height - 34, f"Vertical overflow: y={y} exceeds bar margin in stage {stage_label!r}"

        bar_y = height - 28
        draw.rounded_rectangle([(28, bar_y), (width - 28, bar_y + 8)], radius=4, fill="#1e293b")
        fill_w = max(12, int((width - 56) * progress))
        draw.rounded_rectangle([(28, bar_y), (28 + fill_w, bar_y + 8)], radius=4, fill=bar_color)

        frames.append(img.convert("P", palette=Image.ADAPTIVE, colors=64))
        durations.append(duration_ms)

    assert max_text_right <= width - 26, f"Horizontal overflow: max_text_right={max_text_right:.1f} > {width - 26}"

    gif_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        gif_path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )


def main() -> int:
    # 1. Shared sibling escape (Markdown format) -> exit 1
    shared_proc, shared_ms = _run_cli(SHARED_REL, "--format", "markdown")
    assert shared_proc.returncode == 1, f"Expected exit 1, got {shared_proc.returncode}: {shared_proc.stderr}"
    assert "OUTSIDE_PACKAGE" in shared_proc.stdout

    # 2. Missing helper file (JSON format) -> exit 1
    missing_proc, _missing_ms = _run_cli(MISSING_REL)
    assert missing_proc.returncode == 1, f"Expected exit 1, got {missing_proc.returncode}: {missing_proc.stderr}"
    missing_rep = json.loads(missing_proc.stdout)
    assert missing_rep["issues"][0]["code"] == "MISSING_FILE"

    # 3. Self-check on bundled skill -> exit 0
    self_proc, self_ms = _run_cli(SELF_REL)
    assert self_proc.returncode == 0, f"Expected exit 0, got {self_proc.returncode}: {self_proc.stderr}"
    self_rep = json.loads(self_proc.stdout)
    assert self_rep["status"] == "clear_within_scope"
    assert self_rep["issues"] == []

    # 4. Nonexistent input directory -> exit 2
    err_proc, _err_ms = _run_cli(ABSENT_REL)
    assert err_proc.returncode == 2, f"Expected exit 2, got {err_proc.returncode}: {err_proc.stderr}"
    err_rep = json.loads(err_proc.stdout)
    assert err_rep["status"] == "input_error"

    transcript_raw = "\n".join(
        [
            "# skill-pack-check — Offline CLI Execution Transcript",
            f"# Provenance: Executed locally via `python -B {CLI_REL}` (Python {sys.version.split()[0]} stdlib) against bundled skill and tests/fixtures/.",
            "# Boundary: Read-only static Markdown and frontmatter boundary check only (not a security certification).",
            "# Redactions: Host-specific paths (if any) redacted; only repository-relative paths emitted.",
            "",
            "=== 1/4 Shared sibling escape (Markdown format) ===",
            f"$ python -B {CLI_REL} {SHARED_REL} --format markdown",
            shared_proc.stdout.rstrip("\n"),
            f"[exit_code={shared_proc.returncode}]",
            "",
            "=== 2/4 Missing referenced file (JSON format) ===",
            f"$ python -B {CLI_REL} {MISSING_REL}",
            missing_proc.stdout.rstrip("\n"),
            f"[exit_code={missing_proc.returncode}]",
            "",
            "=== 3/4 Self-contained bundled skill check (JSON format) ===",
            f"$ python -B {CLI_REL} {SELF_REL}",
            self_proc.stdout.rstrip("\n"),
            f"[exit_code={self_proc.returncode}]",
            "",
            "=== 4/4 Invalid / nonexistent input directory ===",
            f"$ python -B {CLI_REL} {ABSENT_REL}",
            err_proc.stdout.rstrip("\n"),
            f"[exit_code={err_proc.returncode}]",
            "",
        ]
    )

    transcript_clean = _sanitize_text(transcript_raw)
    transcript_path = ASSETS_DIR / "skill-pack-check-demo-transcript.txt"
    transcript_path.write_text(transcript_clean, encoding="utf-8", newline="\n")

    gif_path = ASSETS_DIR / "skill-pack-check-demo.gif"
    _write_demo_gif(
        gif_path,
        shared_proc.stdout.splitlines(),
        missing_rep,
        self_rep,
        err_rep,
        shared_ms,
        self_ms,
        shared_proc.returncode,
        missing_proc.returncode,
        self_proc.returncode,
        err_proc.returncode,
    )

    print(f"Wrote {transcript_path} ({transcript_path.stat().st_size} bytes)")
    print(f"Wrote {gif_path} ({gif_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
