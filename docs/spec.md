# Skill Pack Check MVP

Status: implementation of the user-approved MVP table, 2026-12-01.

## Contract

A Python 3.11+ standard-library CLI checks one skill directory as the entire
inclusion boundary. It reads files and emits a report to stdout. It never copies,
installs, executes referenced commands, or makes network requests. A package is
self-contained only within the explicitly inspected syntax; this is not a security
review or a guarantee that the skill will work in any host.

The checker reads a regular non-symlink SKILL.md, requiring nonempty name and description.
The supported YAML-shaped subset is flat single-line key/value strings, with
optional simple surrounding quotes. Nested data, block scalars, escapes, anchors,
tags, collections and duplicate keys are rejected as unsupported/invalid. This
is deliberately not a general YAML parser.

It scans regular .md files within the selected directory for inline Markdown
links/images, reference definitions, and single-backtick path-only inline code
starting ./, ../, scripts/, references/ or assets/ and containing no whitespace. Links resolve relative to the
containing Markdown file; inline paths resolve from the skill root. Whitespace in
angle-bracket destinations and percent-encoded spaces are supported. Fragment
and query suffixes are ignored for file existence; headings are not validated.
Full CommonMark and shell interpretation are outside the contract. Remote links,
anchor-only links and dynamic variables are reported as not checked. Fenced code
is excluded and reported as not checked. Unsupported link syntax is reported as
not checked. No transitive script dependency analysis is attempted.

Absolute local paths and references resolving outside the skill root fail the
inclusion check, even when they exist in the original repository. Symlinks escaping
the root fail; symlink files/directories are never traversed. Missing regular files
fail. Reports contain deterministic sorted findings, not-checked entries and
counts. Exit 0 means no detected errors in this scope, 1 means findings, and 2
means invalid input or unreadable input. Remote links alone do not fail.

## Verification

Fixture tests cover a copied self-contained skill, repository-relative shared
references, missing scripts, spaces/fragments, metadata failures, Windows absolute
paths, variables, links, Markdown output and symlink escape. CI covers Linux and
Windows; local evidence distinguishes executed tests from configured CI.
