---
name: skill-pack-check
description: Check one skill directory for metadata and local references that will break when copied alone.
---

# Skill Pack Check

Use when reviewing the portability of a skill package before sharing or copying it.
Ask which directory is intended as the package if its boundary is unclear.

1. Read the [scope and limits](references/scope.md).
2. Use the bundled helper at `scripts/check.py` with Python 3.11 or newer.
   Supply the skill directory as the positional argument. JSON is the default;
   the optional format argument selects Markdown.
3. Report findings and not-checked items separately. Explain that sibling files
   will not travel when copying just the selected directory.
4. Suggest moving required resources into that directory or updating references.
   Do not edit, install, execute referenced scripts, or download resources unless
   the user independently requests those actions.

Example from a terminal (replace the paths explicitly):

```text
python /path/to/skill-pack-check/scripts/check.py /path/to/target-skill --format markdown
```

A clear report is limited to the documented static checks. It does not establish
that commands are safe, that every dependency was detected, or that a host will
load and execute the skill successfully.
