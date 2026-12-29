# Changelog

All notable changes to Skill Pack Check are documented in this file.
Published releases and earlier source previews are listed below; Unreleased entries describe newer repository changes.

## Unreleased

## [0.1.0] - 2026-12-29

- Promoted Skill Pack Check from `v0.1.0-preview.2` to stable `v0.1.0` with all static package-boundary limits and explicit `not_checked` reporting preserved.
- Added CLI `--version` flag (`skill-pack-check 0.1.0`) to `skills/skill-pack-check/scripts/check.py` with regression coverage in `tests/test_check.py`.
- Consolidated post-preview updates: 15-second offline CLI demo GIF ([docs/assets/skill-pack-check-demo.gif](docs/assets/skill-pack-check-demo.gif)), sanitized transcript ([docs/assets/skill-pack-check-demo-transcript.txt](docs/assets/skill-pack-check-demo-transcript.txt)), and dynamic host-path redaction in `docs/assets/render_demo.py`.
- Updated Release badges to `/releases/latest` (stable) in `README.md` and `README.zh-CN.md`, and updated source/skill archive instructions in [docs/public-preview.md](docs/public-preview.md) for `v0.1.0`.

## v0.1.0-preview.2 - 2026-12-04

- Added reproducible bilingual public case study at [docs/case-study.md](docs/case-study.md) and [docs/case-study.zh-CN.md](docs/case-study.zh-CN.md), linked from `README.md` and `README.zh-CN.md`.
- Split the bilingual documentation into English [README.md](README.md) and Simplified Chinese [README.zh-CN.md](README.zh-CN.md) with a top language switcher, shields.io status badges, and preserved safety/scope boundaries.
- Added high-contrast PASS vs FAIL CLI demo card at [docs/assets/skill-pack-check-demo.svg](docs/assets/skill-pack-check-demo.svg).
- Expanded `.gitignore` with `.venv/`, `.pytest_cache/`, `.DS_Store`, and `Thumbs.db`.
- Added `CHANGELOG.md` and updated `docs/public-preview.md` for `v0.1.0-preview.2`.

## v0.1.0-preview.1 - 2026-12-02

- Published source and standalone skill ZIPs with SHA256SUMS, per-file manifests and docs/public-preview.md. Public downloads were verified.

### Implemented behavior

- **Read-only Python 3.11+ CLI (`skills/skill-pack-check/scripts/check.py`)**: standard-library-only checker inspecting one skill directory as a standalone copy boundary, emitting deterministic JSON (`--format json`, default) or Markdown (`--format markdown`) to `stdout` with exit codes `0` (`clear_within_scope`), `1` (`findings`), and `2` (`input_error`).
- **Bounded frontmatter validation**: requires regular non-symlink `SKILL.md` with exact filename casing and nonempty `name` and `description` keys under a flat single-line key/value string subset.
- **Explicit reference extraction**: inspects inline Markdown links/images, reference definitions, and path-only single-backtick inline code starting with `./`, `../`, `scripts/`, `references/`, or `assets/` (with angle-bracket and percent-decoded space handling, fragment/query stripping).
- **Package containment & special-file guards**: detects missing regular files, absolute paths (including Windows drive paths across all OSes), sibling/parent escapes, symlink escapes, Windows junction escapes, and non-regular Markdown entries (such as POSIX FIFOs rejected as `NOT_FILE` without reading). Never traverses symlinks or Windows reparse points.
- **Portable skill package**: self-contained `skills/skill-pack-check/` (`SKILL.md`, `scripts/check.py`, `references/scope.md`, `LICENSE`).
- **Tests & CI configuration**: 18 unit tests in `tests/test_check.py` with fixtures in `tests/fixtures/` and `.github/workflows/test.yml` configured for Ubuntu/Windows on Python 3.11 and 3.13.

### Honest limits

- Static package-boundary check only — **not a security certification**, general YAML/CommonMark parser, transitive dependency analyzer, or host runtime proof.
- Remote links, anchor-only links, dynamic paths, fenced code blocks, non-path inline code, unsupported Markdown syntax, and symlink/reparse traversal remain explicitly listed in `not_checked` rather than silently ignored or executed.
- Configured CI matrix in `.github/workflows/test.yml` is not proof of remote CI execution; OS-conditional FIFO/junction tests skip where creation is unavailable.
