"""Preserve technical literals independently of the model's reading of the text."""
from collections import Counter
import re
import tomllib

from .editorial import anchors
from .languages import LOCALES, base, nfc

# Match literal runs before considering the prose around them. Keep delimiters so
# a writer cannot silently convert a command to prose, or hide prose as code.
FENCE = re.compile(r'^ {0,3}(\x60{3,}|~{3,})[^\n]*$', re.M)
INLINE = re.compile(r'(?<!\x60)(\x60+)(?!\x60).*?(?<!\x60)\1(?!\x60)', re.S)
IDENTIFIER = re.compile(
    r'(?<![\w-])--[A-Za-z][\w-]*'
    r'|\b(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*\(\)'
    r'|\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b'
    r'|\b[a-z]+(?:[A-Z][a-z0-9]+)+\b'
    r'|\bv?\d+\.\d+\.\d+(?:-[\w.-]+)?\b'
    r'|\b(?:API|SQL|CLI|HTTP[S]?|JSON|HTML|CSS|SSH|URL|Docker|GitHub|PostgreSQL|Kubernetes|JavaScript|Python)\b'
)
# Deliberately narrow. A technical reviewer still has to check the sequence,
# object and force of each instruction even if the same actions are present.
ACTIONS = {
    'deploy': r'\b(?:deploy(?:s|ed|ing|ments?)?|déploi\w*|déploy\w*|despleg\w*|desplieg\w*)\b',
    'test': r'\b(?:tests?|tested|testing|testez|tester|testons|essayer|essayez|prueb\w*|probar|probad|prueben|probamos)\b',
    'delete': r'\b(?:delet(?:e[sd]?|ing)|supprim\w*|borr\w*|elimin\w*)\b',
    'install': r'\b(?:install\w*|instal\w*)\b',
    'restart': r'\b(?:restart\w*|redémarr\w*|reinici\w*)\b',
}


def literal_count(text, term):
    return len(re.findall(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text))


def glossary(path, keep):
    data = {}
    if path:
        with path.open('rb') as stream:
            data = tomllib.load(stream)
    fixed, terms = data.get('keep', []), data.get('term', [])
    if set(data) - {'keep', 'term'} or not isinstance(fixed, list) or not isinstance(terms, list):
        raise ValueError('glossary expects keep and [[term]] entries')
    for row in terms:
        if not isinstance(row, dict) or len(row) < 2 or set(row) - set(LOCALES[:-1]):
            raise ValueError('each term needs at least two explicit locale keys')
    for term in [*fixed, *keep, *(word for row in terms for word in row.values())]:
        if not isinstance(term, str) or not term.strip() or len(term.splitlines()) != 1:
            raise ValueError('each glossary value must be one non-empty line')
    return list(dict.fromkeys(fixed + keep)), terms


def preferred(rows, source, target, prose, keep):
    selected = {}
    for row in rows:
        term = row.get(source, row.get(base(source)))
        if not term or not literal_count(prose, term):
            continue
        replacement = row.get(target, row.get(base(target)))
        if not replacement:
            raise ValueError(f'no {target} equivalent for glossary entry {term!r}')
        if selected.get(term, replacement) != replacement or (term in keep and term != replacement):
            raise ValueError(f'conflicting glossary entries for {term!r}')
        selected[term] = replacement
    return selected


def code_blocks(text):
    cursor = 0
    while opening := FENCE.search(text, cursor):
        marker = opening[1]
        closing = re.compile(r'^ {0,3}' + re.escape(marker[0]) + '{' + str(len(marker)) + r',}[ \t]*$', re.M)
        end = closing.search(text, opening.end())
        if not end:
            raise ValueError('unclosed code fence')
        yield text[opening.start():end.end()]
        cursor = end.end()


def protected(text, keep):
    result = {}
    blocks = list(code_blocks(text))
    front = re.match(r'\A---\n.*?\n(?:---|\.\.\.)[ \t]*(?=\n|$)', text, re.S)
    if front:
        result['front matter'] = [front[0]]
    if blocks:
        result['code blocks'] = blocks
        for block in blocks:
            text = text.replace(block, '\n', 1)
    result['inline code'] = [m[0] for m in INLINE.finditer(text)]
    text = INLINE.sub(' ', text)
    for category in ('link targets', 'placeholders', 'quoted words'):
        result[category] = anchors(text, category)
    result['quotes'] = re.findall(r'«[^»\n]+»', text)
    result['identifiers'] = IDENTIFIER.findall(text)
    result['fixed terms'] = [term for term in keep for _ in range(literal_count(text, term))]
    return {key: items for key, items in result.items() if items}


def technical_changes(before, after, required, actual, terms):
    issues = []
    for key in sorted(required.keys() | actual.keys()):
        old, new = required.get(key, []), actual.get(key, [])
        if Counter(old) != Counter(new):
            issues.append(f'Check {key}: preserve every original occurrence exactly.')
    for word, replacement in terms.items():
        if not literal_count(after, replacement):
            issues.append(f'Use {replacement!r} for {word!r}.')
    for action, pattern in ACTIONS.items():
        original, revised = (bool(re.search(pattern, nfc(t), re.I)) for t in (before, after))
        if original != revised:
            issues.append(f'{"Missing" if original else "Added"} technical action: {action}.')
    return issues
