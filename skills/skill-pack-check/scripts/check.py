#!/usr/bin/env python3
"""Read-only, deliberately bounded skill package portability checks (stdlib only)."""

import argparse
import html
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
from urllib.parse import unquote


__version__ = '0.1.0'

SCOPE = ('Static package-boundary checks only; not a security certification. '
         'No referenced commands/scripts, URL fetching, or installation are performed. '
         'Full YAML, CommonMark, shell parsing and transitive script dependencies '
         'are not checked.')
LINK = re.compile(r'!?\[[^\]\n]*\]\((<[^>\n]*>|[^()\s]+)(?:\s+"[^"\n]*")?\)')
DEFINITION = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*(<[^>]+>|\S+)(?:\s+"[^"]*")?\s*$')
INLINE = re.compile(r'(?<!`)`([^`\n]+)`(?!`)')


def add(report, bucket, code, source, line=0, target='', detail=''):
    report[bucket].append(dict(code=code, source=source, line=line,
                               target=target, detail=detail))


def metadata(lines, report):
    """Validate a flat single-line string subset, without claiming YAML parsing."""
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        add(report, 'issues', 'METADATA_REQUIRED', 'SKILL.md', 1,
            detail='Expected frontmatter delimited by --- and name/description.')
        return 0
    end = lines.index('---', 1)
    values = {}
    for number, text in enumerate(lines[1:end], 2):
        if not text.strip() or text.startswith('#'):
            continue
        match = re.fullmatch(r'([A-Za-z][A-Za-z0-9_-]*):\s*(.*)', text)
        if not match:
            add(report, 'issues', 'METADATA_UNSUPPORTED', 'SKILL.md', number,
                detail='Only flat single-line key: string entries are supported.')
            continue
        key, value = match.groups()
        if key in values:
            add(report, 'issues', 'METADATA_INVALID', 'SKILL.md', number,
                detail=f'Duplicate metadata key: {key}')
        values[key] = ''
        if value.startswith(('"', "'")):
            quote = value[0]
            valid = (len(value) >= 2 and value[-1] == quote
                     and quote not in value[1:-1] and '\\' not in value)
            value = value[1:-1] if valid else value
        else:
            valid = not (value.startswith(tuple('|>!&*[{?@`%'))
                         or ': ' in value or ' #' in value or '\\' in value
                         or value.lower() in {'null', '~', 'true', 'false'}
                         or re.fullmatch(r'[-+]?\d+(\.\d+)?', value))
        if not valid:
            add(report, 'issues', 'METADATA_UNSUPPORTED', 'SKILL.md', number,
                detail='Use a plain string or simple quotes; advanced YAML is unsupported.')
        else:
            values[key] = value.strip()
    for key in ('name', 'description'):
        if not values.get(key):
            add(report, 'issues', 'METADATA_REQUIRED', 'SKILL.md', 1,
                detail=f'Required nonempty string: {key}')
    report['metadata'] = {key: values[key] for key in ('name', 'description') if key in values}
    return end + 1


def reference(raw, source, line, base, root, report):
    target = html.unescape(raw.removeprefix('<').removesuffix('>'))
    if target.startswith('#'):
        add(report, 'not_checked', 'ANCHOR_ONLY', source, line, raw,
            'Heading anchors are not validated.')
        return
    if PureWindowsPath(target).drive or target.startswith(('/', '\\')):
        add(report, 'issues', 'ABSOLUTE_PATH', source, line, raw,
            'Absolute paths cannot travel with a single skill directory.')
        return
    if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', target):
        add(report, 'not_checked', 'REMOTE_LINK', source, line, raw,
            'URI destinations are not fetched.')
        return
    target = unquote(re.split(r'[?#]', target, maxsplit=1)[0])
    if any(token in target for token in ('$', '%', '{{', '}}', '~', '*', '?')):
        add(report, 'not_checked', 'DYNAMIC_PATH', source, line, raw,
            'Variables, templates, home expansion and globs are not expanded.')
        return
    # Normalize separators for Windows-style references on Linux as well.
    target = target.replace('\\', '/')
    report['checked_references'] += 1
    if PureWindowsPath(target).drive or target.startswith('/'):
        add(report, 'issues', 'ABSOLUTE_PATH', source, line, raw)
        return
    try:
        resolved = (base / target).resolve()
        if not resolved.is_relative_to(root):
            add(report, 'issues', 'OUTSIDE_PACKAGE', source, line, raw,
                'Resolved target is outside the copied skill boundary.')
        elif not resolved.exists():
            add(report, 'issues', 'MISSING_FILE', source, line, raw,
                'Referenced file does not exist inside this skill.')
        elif not resolved.is_file():
            add(report, 'issues', 'NOT_FILE', source, line, raw,
                'This check expects a regular file, not a directory.')
    except (OSError, ValueError, RuntimeError):
        add(report, 'issues', 'READ_ERROR', source, line, raw,
            'Could not resolve or inspect the referenced path.')


def markdown_references(lines, source, base, root, report, start=0):
    fence = None
    for index in range(start, len(lines)):
        text = lines[index]
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})', text)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
                add(report, 'not_checked', 'FENCED_CODE', source, index + 1,
                    detail='Code blocks are not interpreted as shell or dependencies.')
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        # Inline code is extracted before links to avoid treating examples as links.
        for match in INLINE.finditer(text):
            value = match.group(1)
            if (value.startswith(('./', '../', 'scripts/', 'references/', 'assets/'))
                    and not re.search(r'\s', value)):
                reference(value, source, index + 1, root, root, report)
            else:
                add(report, 'not_checked', 'INLINE_CODE', source, index + 1, value,
                    'Only path-only inline code with documented prefixes is checked.')
        prose = INLINE.sub('', text)
        definition = DEFINITION.fullmatch(prose)
        if definition:
            reference(definition.group(1), source, index + 1, base, root, report)
            continue
        for match in LINK.finditer(prose):
            reference(match.group(1), source, index + 1, base, root, report)
        remainder = LINK.sub('', prose)
        if '](' in remainder or re.match(r'^\s*\[[^\]]+\]:', remainder):
            add(report, 'not_checked', 'MARKDOWN_SYNTAX', source, index + 1,
                detail='Destination is outside the supported Markdown subset.')


def check(path):
    report = dict(schema_version=1, status='clear_within_scope', scope=SCOPE,
                  metadata={}, checked_references=0, issues=[], not_checked=[])
    try:
        root = Path(path).resolve()
        entry = root / 'SKILL.md'
        if (not root.is_dir() or not entry.is_file() or entry.is_symlink()
                or not any(child.name == 'SKILL.md' for child in root.iterdir())):
            add(report, 'issues', 'INPUT_INVALID', 'SKILL.md',
                detail='Input must contain a regular, non-symlink SKILL.md file.')
        else:
            def walk_error(error):
                add(report, 'issues', 'READ_ERROR', '.', detail='Cannot enumerate package files.')

            for directory, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
                base = Path(directory)
                for name in sorted(dirs + files):
                    candidate = base / name
                    source = candidate.relative_to(root).as_posix()
                    # Resolve every entry: on Windows a junction is not is_symlink().
                    if not candidate.resolve().is_relative_to(root):
                        add(report, 'issues', 'OUTSIDE_PACKAGE', source,
                            detail='Resolved package entry escapes the package boundary.')
                        if name in dirs:
                            dirs.remove(name)
                        continue
                    reparse = (os.name == 'nt' and candidate.lstat().st_file_attributes
                               & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                    if candidate.is_symlink() or reparse:
                        add(report, 'not_checked', 'SYMLINK_NOT_FOLLOWED', source,
                            detail='Link/reparse-point content is not traversed; copy behavior varies.')
                        if name in dirs:
                            dirs.remove(name)
                        continue
                    if name not in files or candidate.suffix.lower() != '.md':
                        continue
                    if not candidate.is_file():
                        add(report, 'issues', 'NOT_FILE', source,
                            detail='Only regular Markdown files can be read.')
                        continue
                    try:
                        lines = candidate.read_text(encoding='utf-8-sig').splitlines()
                    except (OSError, UnicodeError):
                        add(report, 'issues', 'READ_ERROR', source,
                            detail='Markdown must be readable UTF-8 text.')
                        continue
                    start = metadata(lines, report) if source == 'SKILL.md' else 0
                    markdown_references(lines, source, base, root, report, start)
    except (OSError, ValueError, RuntimeError):
        add(report, 'issues', 'READ_ERROR', '.', detail='Cannot inspect the input path.')
    for bucket in ('issues', 'not_checked'):
        report[bucket].sort(key=lambda item: (item['source'], item['line'],
                                            item['code'], item['target'], item['detail']))
    codes = {item['code'] for item in report['issues']}
    exit_code = 2 if codes & {'INPUT_INVALID', 'READ_ERROR'} else int(bool(codes))
    report['status'] = {0: 'clear_within_scope', 1: 'findings', 2: 'input_error'}[exit_code]
    return report, exit_code


def render_markdown(report):
    def cell(value):
        return html.escape(str(value)).replace('|', '&#124;').replace('\n', ' ')

    lines = ['# Skill Pack Check', '', f"Status: **{report['status']}**", '', SCOPE, '',
             f"Checked file references: {report['checked_references']}"]
    for bucket, title in [('issues', 'Findings'), ('not_checked', 'Not checked')]:
        lines.extend(['', f'## {title}', ''])
        if not report[bucket]:
            lines.append('None.')
            continue
        lines.extend(['| Code | Source | Line | Target | Detail |',
                      '| --- | --- | --- | --- | --- |'])
        for item in report[bucket]:
            lines.append('| ' + ' | '.join(cell(item[key]) for key in
                         ('code', 'source', 'line', 'target', 'detail')) + ' |')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=SCOPE)
    parser.add_argument('--version', action='version', version=f'skill-pack-check {__version__}')
    parser.add_argument('skill_root', help='The one directory that would be copied.')
    parser.add_argument('--format', choices=('json', 'markdown'), default='json')
    args = parser.parse_args(argv)
    report, code = check(args.skill_root)
    output = (json.dumps(report, indent=2, ensure_ascii=True) + '\n'
              if args.format == 'json' else render_markdown(report))
    sys.stdout.write(output)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
