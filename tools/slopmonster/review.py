"""One review model for the CLI, MCP, editor, reports and workflow annotations."""
from pathlib import Path
import tomllib

from .copy_input import located_text, markdown_body, markdown_content, parse_page
from .document import patterns
from .editorial import differences, WORD
from .feedback import CONTEXTS, GROUPS, translate
from .guidance import guidance
from .languages import base, LOCALES, nfc, resolve
from .meaning import contradictions, edition_changes

EXTENSIONS = {'.md', '.markdown', '.txt', '.html', '.htm'}


class EmptyDraft(ValueError):
    """An input with no visible prose, which can be skipped during batch scans."""


def settings(path=None):
    config = Path(path or '.slopmonster.toml')
    if not path and not config.exists():
        return {}
    with config.open('rb') as stream:
        values = tomllib.load(stream)
    extra = set(values) - {'lang', 'context', 'allow', 'avoid'}
    if extra:
        raise ValueError(f'unknown setting: {sorted(extra)}')
    if values.get('lang', 'en') not in LOCALES or values.get('context', 'general') not in CONTEXTS:
        raise ValueError('invalid language or context')
    allow, avoid = values.get('allow', {}), values.get('avoid', [])
    if not isinstance(allow, dict) or not isinstance(avoid, list) or not all(
            isinstance(s, str) and s.strip() for s in [*allow, *allow.values(), *avoid]):
        raise ValueError('allow requires literal terms and reasons, avoid requires a list of terms')
    values['allow'] = {k.casefold(): v for k, v in allow.items()}
    if any(w.casefold() in values['allow'] for w in avoid):
        raise ValueError('a term cannot appear in both allow and avoid')
    return values


def files(path):
    if path.is_file():
        yield path
        return
    if not path.is_dir():
        raise ValueError(f'no such directory: {path}')
    for file in sorted(path.rglob('*')):
        if (file.suffix.lower() in EXTENSIONS and not file.is_symlink() and file.is_file()
                and all(not p.startswith('.') and p != 'node_modules' for p in file.relative_to(path).parts)):
            yield file


def extract(source, path, view=None):
    suffix = Path(path).suffix.lower()
    html = suffix in {'.htm', '.html'}
    blocks = set()
    boundaries = []
    if html:
        page = parse_page(source, view)
        blocks = page.block_starts
        parts = zip(page.parts, page.locations)
    else:
        body = markdown_body(markdown_content(source)) if suffix in {'.md', '.markdown'} else source
        parts = [(body, 1)]
    text, line_at = located_text(parts, boundaries, blocks, paragraphs=not html)
    if not text:
        raise EmptyDraft(f'{path}: no visible copy to score — empty input')
    return text, line_at, boundaries


def review(source, path='draft.txt', lang='en', context='general', *, allow=None, avoid=(),
           original=None, changed=None, allow_proof=False, view=None, document=True):
    from deslop import audit, MAX_SCORE
    if lang not in LOCALES or context not in CONTEXTS:
        raise ValueError('invalid language or context')
    text, line_at, boundaries = extract(nfc(source) if lang != 'en' else source, path, view)
    locale = resolve(lang, text)
    language = base(locale)
    lines = source.splitlines()
    findings = []
    if original is not None and not original.strip():
        raise ValueError('empty original')
    evidence = [(n, line, set(WORD.findall(line.casefold()))) for n, line in
                enumerate((original or '').splitlines(), 1) if line.strip()]

    def record(group, pos, label, quote, tip=''):
        start = line_at(pos)
        end = line_at(min(len(text)-1, pos + max(0, len(quote)-1)))
        if changed is not None:
            start = next((i for i in range(start, end+1) if i in changed), None)
            if start is None:
                return
        blocking = group == 'contradiction' or (group in GROUPS[:6] and not (group == 'proof' and allow_proof))
        raw = lines[start-1]
        detail = guidance(group, quote, tip, language, raw, evidence)
        if Path(path).suffix.lower() in {'.html', '.htm'}:
            detail.pop('suggestion', None)
        findings.append(dict(group=group, label=translate(label, language), quote=quote,
                             line=start, excerpt=raw, blocking=blocking, **detail))

    audit(text, boundaries=boundaries, lang=locale, context=context, event=record,
          allow=allow or {}, avoid=avoid)
    if document:
        suffix = Path(path).suffix.lower()
        markup = markdown_content(source) if suffix in {'.md', '.markdown'} else ''
        for pos, group, quote in patterns(text, boundaries, language, markup):
            record(group, pos, group, quote)
        for pos, previous, current in contradictions(text):
            record('contradiction', pos, previous + ' ↔ ' + current, current)
    groups = {r['group'] for r in findings if r['blocking'] and r['group'] in GROUPS[:6]}
    changes = differences(original, source, language) if original is not None else []
    return dict(path=str(path), lang=locale, context=context, score=MAX_SCORE-len(groups),
                scope='changed lines' if changed is not None else 'document',
                findings=sorted(findings, key=lambda r: r['line']), changes=changes,
                compared=original is not None, review=bool(changes or any(f['blocking'] for f in findings)))


def multilingual(editions, context='general', **kwargs):
    rows = []
    for path, lang, source in editions:
        result = review(source, path, lang, context, **kwargs)
        if rows:
            result['edition_changes'] = edition_changes(editions[0][2], source, base(lang))
            result['review'] |= bool(result['edition_changes'])
        rows.append(result)
    return rows
