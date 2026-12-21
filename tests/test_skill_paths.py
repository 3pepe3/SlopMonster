"""Check relative links, including paths in inline code and command examples."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
skill = (root / 'SKILL.md').read_text(encoding='utf-8')
links = {p.split('#')[0] for p in re.findall(r'\]\(([^)]+)\)', skill)
         if '://' not in p and not p.startswith('#')}
paths = set(re.findall(r'(?<![\w/.-])(?:tools|references|docs|prompts|examples|tests)/[\w./-]+', skill))
for path in sorted(links | paths):
    target = (root / path).resolve()
    if not target.is_file() or root not in target.parents:
        raise SystemExit(f'Missing or external skill path: {path}')
    print(f'OK {path}')
