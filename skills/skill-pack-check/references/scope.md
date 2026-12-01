# Scope and limits

The selected directory is the whole package. No copy or install is performed.
SKILL.md must be a regular non-symlink file with that exact filename casing.
Every regular Markdown file within it is scanned. Special Markdown entries such
as POSIX FIFOs are rejected as NOT_FILE without reading. External symlinks/junctions fail;
symlinks and Windows reparse points are never traversed. No script is executed,
imported or parsed. Filesystem access may use a network-backed mount supplied by
the user, but the checker never fetches remote links.

## Frontmatter subset

SKILL.md must start with a line containing three hyphens and end frontmatter with
the same delimiter. Require nonempty name and description. Accept only flat,
single-line key/value strings; keys contain letters, digits, underscores or
hyphens and begin with a letter. Blank lines and full-line comments are allowed.
Simple surrounding single/double quotes are allowed without escapes or embedded
matching quotes. Extra keys must use the same subset. Block strings, indentation,
collections, tags, anchors, escapes, duplicate keys and implicit null/boolean/
numeric scalars are not supported. Quote scalar-looking strings. This is not a
general YAML parser, and valid broader YAML may be rejected by this checker.

## References

Inspect inline Markdown links/images and reference definitions. Destinations may
be a single non-whitespace token without parentheses, or enclosed in angle brackets
for spaces. An optional double-quoted title is accepted. Percent escapes are
decoded. Fragment/query suffixes are removed; anchors are not validated. Resolve
links relative to their containing Markdown file.

Inspect single-backtick inline code starting with ./, ../, scripts/, references/
or assets/ with no whitespace as one path from the skill root. Put a path alone in inline code;
use a Markdown link with an angle-bracket destination for a path containing spaces.
commands are outside this grammar. Other inline code and fenced code blocks are
listed as not checked. Plain prose paths, reference-style link usages without
definitions, nested/escaped Markdown syntax, HTML links and script imports are
outside scope. Unsupported inline destination syntax is listed when detectable.

URI destinations are not fetched. Dynamic paths containing dollar variables,
percent variables, templates, globs or home expansion are not expanded. Local
absolute paths, missing files, directories used as files, and targets resolving
outside the selected root are findings. File fragments are not checked.
File existence uses the current filesystem's case rules; cross-platform filename
case compatibility of referenced resources is not checked.

## Results

JSON has schema_version, status, scope, metadata, checked_references, issues and
not_checked fields. Each issue has code, source, line (zero for a file-level
finding), target and detail. Entries are sorted. No timestamp or absolute package
root is emitted. Markdown presents the same findings. Exit 0 means clear within
this scope, 1 means findings, 2 means invalid/unreadable input or CLI usage error.
CLI usage errors use the standard help/error text on stderr, not a JSON report.

Error codes: METADATA_REQUIRED, METADATA_INVALID, METADATA_UNSUPPORTED,
ABSOLUTE_PATH, OUTSIDE_PACKAGE, MISSING_FILE, NOT_FILE, INPUT_INVALID, READ_ERROR.
Not-checked codes: REMOTE_LINK, ANCHOR_ONLY, DYNAMIC_PATH, FENCED_CODE, INLINE_CODE,
MARKDOWN_SYNTAX, SYMLINK_NOT_FOLLOWED.

This is not a security certification, complete dependency inventory, general
Markdown/YAML validator, or proof of runtime behavior. Review the unexamined
content and test in the intended host separately.
