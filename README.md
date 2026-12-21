[English](README.md) · [简体中文](README.zh-CN.md)

# Skill Pack Check

[![CI](https://img.shields.io/github/actions/workflow/status/LeeJUNhao791/skill-pack-check/test.yml?branch=main&label=CI)](https://github.com/LeeJUNhao791/skill-pack-check/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/LeeJUNhao791/skill-pack-check?include_prereleases&label=Release)](https://github.com/LeeJUNhao791/skill-pack-check/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Will this skill still have its files when copied on its own?**

A small, read-only **Python 3.11+** checker for one skill directory using only the standard library (no third-party dependencies). It inspects required metadata and a documented subset of local file references against the selected package boundary so you catch sibling-repository dependencies and missing scripts before copying or sharing a skill.

> [!IMPORTANT]
> **Static package-boundary check only — not a security certification.**
> Skill Pack Check never executes referenced commands or scripts, never parses script imports, never fetches remote URLs, and never installs or modifies files. A clear exit (`0`) is limited strictly to the documented Markdown and frontmatter subset; not-checked items may still remain.

![Skill Pack Check PASS vs FAIL CLI demo](docs/assets/skill-pack-check-demo.svg)

![15-second offline CLI replay of skill-pack-check flagging OUTSIDE_PACKAGE and MISSING_FILE (exit 1), passing self-check with FENCED_CODE listed in not_checked (exit 0), and rejecting invalid input (exit 2)](docs/assets/skill-pack-check-demo.gif)

*15-second edited replay of actual CLI output on bundled fixtures (`tests/fixtures/shared/skill`, `tests/fixtures/missing`, `skills/skill-pack-check`, `tests/fixtures/nonexistent`; static boundary check only). See the [sanitized transcript](docs/assets/skill-pack-check-demo-transcript.txt) and [renderer script](docs/assets/render_demo.py).*

## Quick start

Run from this repository root:

```sh
python skills/skill-pack-check/scripts/check.py skills/skill-pack-check
python skills/skill-pack-check/scripts/check.py tests/fixtures/shared/skill --format markdown
python -m unittest discover -s tests -v
```

- **Expected PASS (`exit 0`)**: the first command checks the bundled `skills/skill-pack-check` package itself and emits JSON with `"status": "clear_within_scope"` and `"issues": []` (while reporting fenced code blocks under `"not_checked"`).
- **Expected FAIL (`exit 1`)**: the second command intentionally fails (`OUTSIDE_PACKAGE` at `SKILL.md` line 6) because the fixture links to `../references/guide.md` in a sibling directory. Even though that sibling file exists in the repository, it would not travel when copying the skill directory alone.
- **For your own skill**: replace the positional `skill_root` directory argument and quote paths containing spaces. Output defaults to JSON (`--format json`); pass `--format markdown` for a Markdown table report. Reports go to `stdout` so shell redirection can save them outside the checked directory without mutating the target package.

## What it checks

| Surface | Checked behavior |
| --- | --- |
| `SKILL.md` entrypoint | Must exist as a regular, non-symlink file with exact `SKILL.md` casing; nonempty `name` and `description` in bounded flat single-line string frontmatter |
| Regular `.md` files | Every regular Markdown file inside `skill_root` is scanned; special entries (such as POSIX FIFOs) are rejected as `NOT_FILE` without reading |
| Local links, images & definitions | Inline Markdown links/images and `[label]: dest` definitions checked for existence and resolved containment inside `skill_root` |
| Inline paths | Single-backtick inline code with no whitespace and prefix `./`, `../`, `scripts/`, `references/`, or `assets/` checked relative to `skill_root` |
| Copy boundary & links | Rejects absolute paths (including Windows drive paths on all OSes), parent escapes, symlink escapes, and Windows junction escapes; symlinks and Windows reparse points are never traversed (`SYMLINK_NOT_FOLLOWED`) |
| Not checked (listed explicitly) | `REMOTE_LINK`, `ANCHOR_ONLY`, `DYNAMIC_PATH` (`$`, `%`, `{{`, `}}`, `~`, `*`, `?`), `FENCED_CODE`, non-path `INLINE_CODE`, `MARKDOWN_SYNTAX`, `SYMLINK_NOT_FOLLOWED` |

### Path resolution & output contract

- **Relative resolution**: Markdown links and reference definitions resolve relative to their containing `.md` file; supported inline-code paths resolve relative to `skill_root`.
- **Spaces, encoding & fragments**: `<...>` angle-bracket destinations and percent-encoded tokens support spaces; URL `#fragment` and `?query` suffixes are stripped before file existence checks (heading anchors are not validated).
- **Deterministic output**: reports sort `issues` and `not_checked` entries stably and omit timestamps or absolute root paths. See [skills/skill-pack-check/references/scope.md](skills/skill-pack-check/references/scope.md) for the exact grammar, issue codes, and JSON fields (`schema_version`, `status`, `scope`, `metadata`, `checked_references`, `issues`, `not_checked`).

| Exit code | Status | Meaning |
| --- | --- | --- |
| `0` | `clear_within_scope` | No errors detected within the supported scope; `not_checked` items may remain |
| `1` | `findings` | Metadata or portability findings detected (`METADATA_*`, `ABSOLUTE_PATH`, `OUTSIDE_PACKAGE`, `MISSING_FILE`, `NOT_FILE`) |
| `2` | `input_error` | Invalid or unreadable `skill_root` / `SKILL.md` (`INPUT_INVALID`, `READ_ERROR`) or CLI usage error on `stderr` |

## Use as a portable agent skill

The entire [`skills/skill-pack-check`](skills/skill-pack-check) directory is self-contained (`SKILL.md`, `scripts/check.py`, `references/scope.md`, and `LICENSE`). Copy that folder to your agent host's skills location according to that host's instructions. The tool never installs packages or modifies host settings.

## Limits & non-claims

- **Not a security certification or runtime proof**: does not validate that a skill is safe to execute or will load in every host.
- **Bounded frontmatter & Markdown subsets**: valid broader YAML (block scalars, indentation, collections, tags, anchors, escapes, implicit scalars) may be rejected by the flat single-line string subset; full CommonMark, HTML links, plain-prose paths, reference-style usages without definitions, and script imports are outside scope.
- **No execution or remote fetching**: referenced shell commands and scripts are never executed, imported, or parsed, and remote destinations are never fetched. Filesystem reads still use the filesystem you supply (which may itself be a mounted network share).

## Development, CI & community

```sh
python -m unittest discover -s tests -v
python skills/skill-pack-check/scripts/check.py skills/skill-pack-check
```

Unit tests cover standalone-copy containment, repository-shared sibling failures, missing scripts, spaces/fragments, bounded metadata failures, deterministic JSON/Markdown output, special Markdown file rejection, symlinks, and Windows junctions (with OS-conditional skips when FIFO or junction/symlink creation is unavailable). [CI](.github/workflows/test.yml) is configured for `ubuntu-latest` and `windows-latest` on Python 3.11 and 3.13; **a configured workflow is not evidence of a completed CI run**.

- Specification & plan: [docs/spec.md](docs/spec.md) · [docs/plan.md](docs/plan.md)
- Release history: [CHANGELOG.md](CHANGELOG.md)
- Community & policy: [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [LICENSE](LICENSE)

## Downloadable preview

[Source/skill ZIP instructions and EdgeEval case study](docs/public-preview.md).

[Reproducible skill package case study: missing files and unchecked code blocks](docs/case-study.md).
