"""Helpers for .github/workflows/claude-auftrag.yml. Standard library only.

brief: write the owner-authored task text to a file.
check: reject a patch that touches protected paths or is too large.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

OWNER = 'Achi1984'
MAX_BYTES = 1_000_000
MAX_FILES = 60
PROTECTED = re.compile(
    r'(?:^|/)(?:\.github|\.claude|\.git)(?:/|$)|(?:^|/)(?:AGENTS|CLAUDE)\.md$|^MERIDIAN_'
    r'|(?:^|/)\.git(?:attributes|modules)$|^docs/claude/|^scripts/claude-|^test/test_claude_', re.I)


def brief(issue, comments):
    if issue['user']['login'] != OWNER:
        raise ValueError('issue author is not the owner')
    parts = [f"# {issue['title']}", issue.get('body') or '(ohne Beschreibung)']
    parts += [f"## Nachtrag {c['created_at']}\n\n{c['body']}" for c in comments
              if c['user']['login'] == OWNER]
    return '\n\n'.join(parts) + '\n'


def problems(paths, size):
    found = [f'geschützter Pfad: {p}' for p in paths if PROTECTED.search(p)]
    if len(paths) > MAX_FILES:
        found.append(f'zu viele Dateien: {len(paths)}')
    if size > MAX_BYTES:
        found.append(f'Patch zu groß: {size} Byte')
    return found


def patch_paths(patch):
    """Old and new names, so that a rename cannot hide a protected source."""
    raw = subprocess.run(['git', 'apply', '--numstat', '-z', str(patch)],
                         check=True, capture_output=True).stdout.decode()
    names = {row.split('\t', 2)[-1] for row in raw.split('\0') if row}
    text = Path(patch).read_bytes()
    if re.search(rb'^(?:rename|copy) (?:from|to) ', text, re.M):
        raise ValueError('rename in patch, expected --no-renames')
    if re.search(rb'^(?:new file mode|new mode) (?:120000|160000)', text, re.M):
        raise ValueError('symlink or submodule in patch')
    return sorted(names)


def main(argv):
    if argv[0] == 'brief':
        issue, comments = (json.loads(Path(p).read_text()) for p in argv[1:3])
        Path(argv[3]).write_text(brief(issue, comments))
        return 0
    if argv[0] == 'check':
        found = problems(patch_paths(argv[1]), Path(argv[1]).stat().st_size)
        print('\n'.join(found) or 'Patch zulässig')
        return 1 if found else 0
    raise SystemExit('usage: brief | check')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
