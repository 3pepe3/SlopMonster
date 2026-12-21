"""Editorial checks that run independently of the style score."""
import argparse
from collections import Counter
import difflib
from pathlib import Path
import re
import sys

from .fidelity import SHIFTS, label_for, signals
from .languages import COMMON_WORDS, add_language, base, nfc, resolve
from .copy_input import PageCopy, markdown_body, markdown_content, normalise


def read_input(name):
    if name == '-':
        return sys.stdin.buffer.read().decode('utf-8')
    return Path(name).read_text(encoding='utf-8')


# Compare the sequence in each changed passage, preserving duplicate values.
ANCHORS = {
    'numbers and units': r"[$£€]?\d+(?:[.,:/–-]\d+)*(?:\s?(?:%|am\b|pm\b|kg\b|mg\b|km\b|hours?\b|days?\b))?",
    'calendar terms': r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|January|February|March|April|(?-i:May)|June|July|August|September|October|November|December)\b",
    'link targets': (
        r'\]\(\s*(?:<([^>\n]+)>|((?:[^\s()]|\([^()\n]*\))+))'
        r'|^[ ]{0,3}\[[^\]\n]+\]:[ \t]*(?:<([^>\n]+)>|(\S+))'
        r"""|\b(?:href|src)\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))"""
        r"""|(https?://[^\s<>"')]+)"""
    ),
    'placeholders': r"\{\{[^{}\n]+\}\}|\$?\{[\w.-]+\}|\[(?:needs [^\]\n]+|[A-Z_][A-Z_0-9]*)\]",
    'quoted words': r'''"[^"\n]+"|“[^”\n]+”|(?<!\w)'[^'\n]+'(?!\w)|‘[^’\n]+’''',
    'qualifications': r"\b(?:may|might|could|can|cannot|must|shall|should|would|will|never|no|not|unless|if|only|up to|at least|at most)\b|n['’]t\b",
}


def anchors(text, category):
    flags = 0 if category in {'placeholders', 'quoted words'} else re.I
    matches = re.finditer(ANCHORS[category], text, flags | re.M)
    if category == 'link targets':
        return [next(value for value in m.groups() if value) for m in matches]
    if category in {'qualifications', 'calendar terms'}:
        return [m[0].lower() for m in matches]
    return [m[0] for m in matches]


# Only warn on a directional substitution within a changed passage. Seeing
# "production" or "I" on its own does not show that the writer inflated a claim.
CLAIM_SHIFTS = (
    ('ownership', r'\b(?:assist(?:ed|ing)?|help(?:ed|ing)?|support(?:ed|ing)?|contributed to|participated in)\b',
     r'\b(?:led|lead|owned|directed|headed|spearheaded|solely responsible)\b'),
    ('delivery stage', r'\b(?:prototypes?|prototyped|pilot(?:ed)?|proof of concept|proof-of-concept|demo)\b',
     r'\b(?:production|launched|rolled out|went live|in service)\b'),
    ('attribution', r'\b(?:(?:our|my|the) team|we|our)\b',
     r'\b(?:I|my(?!\s+team\b)|mine|single-handedly)\b|^(?:[ \t]*[-*•]\s*)?(?:shipped|built|delivered|launched|reduced)\b'),
)


def claim_shifts(before, after, lang='en'):
    def counts(pattern, passage):
        return Counter(m[0].lower() for m in re.finditer(pattern, passage, re.I | re.M))

    for category, weaker, stronger in SHIFTS.get(lang, CLAIM_SHIFTS):
        weak_before, weak_after = counts(weaker, before), counts(weaker, after)
        strong_before, strong_after = counts(stronger, before), counts(stronger, after)
        if sum(weak_before.values()) > sum(weak_after.values()) and sum(strong_after.values()) > sum(strong_before.values()):
            removed = ', '.join(weak_before - weak_after)
            introduced = ', '.join(strong_after - strong_before)
            warning = {'en': 'possible claim inflation', 'fr': 'affirmation à vérifier',
                       'es': 'posible exageración'}[lang]
            yield f'  {warning} ({label_for(category, lang)}): {removed} → {introduced}'


def differences(before_text, after_text, lang='en'):
    """Retain the source spans for both terminal review and machine output."""
    from .meaning import facts, split_clocks
    original, edited = before_text.splitlines(), after_text.splitlines()
    result = []
    for op, i, j, k, end in difflib.SequenceMatcher(None, original, edited, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        before = '\n'.join(original[i:j])
        after = '\n'.join(edited[k:end])
        changes = list(claim_shifts(before, after, lang))
        empty = {'en': '(none)', 'fr': '(aucun)', 'es': '(ninguno)'}[lang]
        old_signals, new_signals = dict(signals(before, lang)), dict(signals(after, lang))
        for category in ANCHORS:
            if category not in old_signals:
                old_signals[category] = anchors(before, category)
                new_signals[category] = anchors(after, category)
        left_text, left_times = split_clocks(before, lang)
        right_text, right_times = split_clocks(after, lang)
        if left_times and left_times == right_times:
            for values, prose in ((old_signals, left_text), (new_signals, right_text)):
                values['numbers and units'] = anchors(prose, 'numbers and units')
                values['currency and units'] = dict(signals(prose, lang))['currency and units']
        for category, old in old_signals.items():
            new = new_signals[category]
            if old != new:
                changes.append(f"  {label_for(category, lang)}: {', '.join(old) or empty} → {', '.join(new) or empty}")
        left, right = facts(before, lang), facts(after, lang)
        for key in ('quantities', 'times', 'intervals', 'terms', 'responsibility'):
            old, new = left.get(key, []), right.get(key, [])
            if old != new:
                if key == 'intervals':
                    old = [label_for(value, lang) for value in old]
                    new = [label_for(value, lang) for value in new]
                changes.append(f"  {label_for(key, lang)}: {', '.join(old) or empty} → {', '.join(new) or empty}")
        if changes:
            result.append(dict(before_line=i+1, line=k+1, before=before, after=after, changes=changes))
    return result


def compare_cli(argv):
    parser = argparse.ArgumentParser(prog='deslop.py compare', description='Show edits to check against the source.')
    parser.add_argument('original')
    parser.add_argument('edited')
    add_language(parser)
    args = parser.parse_args(argv)
    if args.original == args.edited == '-':
        parser.error('only one document can use stdin')
    try:
        original, edited = (read_input(name).splitlines() for name in (args.original, args.edited))
    except (OSError, UnicodeError) as error:
        parser.exit(2, f'compare: {error}\n')
    if not all(any(line.strip() for line in doc) for doc in (original, edited)):
        parser.error('both documents need text')

    lang = base(resolve(args.lang, '\n'.join(original)))
    if lang != 'en':
        original, edited = [nfc(line) for line in original], [nfc(line) for line in edited]
    rows = differences('\n'.join(original), '\n'.join(edited), lang)
    flagged = len(rows)
    for number, row in enumerate(rows, 1):
        header = {'en': 'Review passage', 'fr': 'Passage à vérifier', 'es': 'Pasaje para revisar'}[lang]
        print(f'{header} {number}')
        for sign, path, key, start in [('-', args.original, 'before', 'before_line'), ('+', args.edited, 'after', 'line')]:
            for n, line in enumerate(row[key].splitlines(), row[start]):
                print(f'{sign} {path}:{n}  {line}')
        print('\n'.join(row['changes']))
    summary = {'en': 'changed passage(s) with tracked differences.',
               'fr': 'passage(s) à vérifier.', 'es': 'pasaje(s) para revisar.'}[lang]
    print(f'{flagged} {summary}')
    return int(bool(flagged))


# A word contains letters or digits and can contain internal apostrophes.
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
COMMON = set("""a an and are as at be been but by can for from has have how i in into is it its
of on or our out that the their there these they this to up was we what when which will with you your""".split())


class SearchPage(PageCopy):
    """Reuse the scorer's HTML visibility rules and keep structural fields separate."""
    def __init__(self):
        super().__init__(None)
        self.fields = {'title': [], 'description': [], 'H1': [], 'H2': []}
        self.field_at = {}
        self.boundaries = []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        values = dict(attrs)
        names = [name for name, _, _ in self.stack]
        if tag == 'meta' and 'head' in names and 'template' not in names and (values.get('name') or '').lower() == 'description':
            self.fields['description'].append(values.get('content') or '')
        if tag in {'title', 'h1', 'h2'}:
            key = 'title' if tag == 'title' else tag.upper()
            visible = self.stack[-1][1]
            if visible or (tag == 'title' and 'head' in names and 'template' not in names):
                self.fields[key].append('')
                self.field_at[len(self.stack)] = key
        if tag in self.blocks and (not self.stack or self.stack[-1][1]):
            self.boundaries.append(len(self.parts))

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        for depth in list(self.field_at):
            if depth > len(self.stack):
                del self.field_at[depth]
        if tag in self.blocks and (not self.stack or self.stack[-1][1]):
            self.boundaries.append(len(self.parts))

    def handle_data(self, data):
        if self.field_at:
            for field in self.field_at.values():
                if field == 'title' or self.stack[-1][1]:
                    self.fields[field][-1] += data
        if 'title' not in self.field_at.values():
            super().handle_data(data)


def search_content(source, kind, *, keep_inline_code=False):
    if kind == 'html':
        page = SearchPage()
        page.read(source)
        cuts = [0, *page.boundaries, len(page.parts)]
        sections = (''.join(page.parts[i:j]) for i, j in zip(cuts, cuts[1:]) if i < j)
        return [normalise(s) for s in sections if s.strip()], page.fields
    if kind == 'markdown':
        # Static-site front matter belongs to the publisher, outside the body.
        source = re.sub(r'\A---[ \t]*\r?\n.*?^(?:---|\.\.\.)[ \t]*\r?$',
                        '', source, count=1, flags=re.M | re.S)
        content = markdown_content(source, keep_inline_code=keep_inline_code)
        fields = {'H1': [], 'H2': []}
        previous = ''
        for line in content.splitlines():
            heading = re.fullmatch(r' {0,3}(#{1,2})[ \t]+(.+)', line)
            underline = re.fullmatch(r' {0,3}(=+|-+)[ \t]*', line)
            if heading:
                fields[f'H{len(heading[1])}'].append(normalise(markdown_body(heading[2])))
            elif underline and previous.strip() and not previous.lstrip().startswith('#'):
                field = 'H1' if underline[1][0] == '=' else 'H2'
                fields[field].append(normalise(markdown_body(previous)))
            previous = line
        return re.split(r'\n\s*\n', markdown_body(content)), fields
    return re.split(r'\n\s*\n', source), {}


def file_format(name):
    if name == '-':
        return 'text'
    return {'.md': 'markdown', '.txt': 'text'}.get(Path(name).suffix.lower(), 'html')


def keyword_patterns(keywords, parser, lang):
    for term in dict.fromkeys(normalise(nfc(k)).lower() for k in keywords):
        if not WORD.search(term):
            parser.error('a keyword must contain a letter or digit')
        # Contractions are single words. Match C, C# and C++ as distinct terms.
        # French elision leaves the noun searchable in l’emploi or d’équipe.
        prefix = r"(?<!\w)" if lang == 'fr' else r"(?<!\w)(?<![^\W_]['’])"
        pattern = re.compile(prefix + re.escape(term)
                             + r"(?![\w+#])(?!['’][^\W_])", re.I)
        yield term, pattern


def align_cli(argv):
    parser = argparse.ArgumentParser(prog='deslop.py align', description='Show wording from a brief alongside wording from a draft.')
    parser.add_argument('brief', help='job posting, email request or article brief')
    parser.add_argument('draft', help='application, email or article')
    parser.add_argument('--keyword', action='append', required=True, metavar='PHRASE',
                        help='phrase to look for in both documents; repeat for more')
    add_language(parser)
    args = parser.parse_args(argv)
    if args.brief == args.draft == '-':
        parser.error('only one document can use stdin')
    documents = []
    for path in (args.brief, args.draft):
        try:
            sections, _ = search_content(nfc(read_input(path)), file_format(path), keep_inline_code=True)
        except (OSError, UnicodeError) as error:
            parser.exit(2, f'align: {error}\n')
        sections = [normalise(s) for s in sections if WORD.search(s)]
        if not sections:
            parser.error(f'no body words in {path}')
        documents.append(sections)

    lang = base(resolve(args.lang, ' '.join(documents[0])))
    labels = {'en': ('brief', 'draft', 'no exact match'), 'fr': ('demande', 'texte', 'aucune correspondance exacte'),
              'es': ('solicitud', 'borrador', 'sin coincidencia exacta')}[lang]
    for term, pattern in keyword_patterns(args.keyword, parser, lang):
        print(term)
        for label, sections in zip(labels, documents):
            for section in sections:
                match = pattern.search(section)
                if match:
                    start = max(0, match.start() - 70)
                    end = min(len(section), match.end() + 70)
                    excerpt = ('…' if start else '') + section[start:end]
                    print(f'  {label}: {excerpt}' + ('…' if end < len(section) else ''))
                    break
            else:
                print(f'  {label}: {labels[2]}')
    return 0


def seo_cli(argv):
    parser = argparse.ArgumentParser(prog='deslop.py seo', description='Inspect keyword frequency and placement.')
    parser.add_argument('file', help='UTF-8 HTML, Markdown or plain text file, or - for stdin')
    parser.add_argument('--format', choices=['html', 'markdown', 'text'], help='override file type (stdin defaults to text)')
    parser.add_argument('--keyword', action='append', default=[], metavar='PHRASE', help='target term or phrase; repeat for more')
    add_language(parser)
    args = parser.parse_args(argv)
    kind = args.format or file_format(args.file)
    try:
        sections, fields = search_content(nfc(read_input(args.file)), kind)
    except (OSError, UnicodeError) as error:
        parser.exit(2, f'seo: {error}\n')
    sections = [normalise(s) for s in sections]
    body = ' '.join(sections)
    lang = base(resolve(args.lang, body))
    terms = list(keyword_patterns(args.keyword, parser, lang))
    common = COMMON if lang == 'en' else COMMON_WORDS[lang]
    words = WORD.findall(body.casefold())
    if lang == 'fr':
        words = [re.sub(r"^(?:[cdjlmnst]|qu)'", '', word) for word in words]
    if not words:
        parser.error('no body words to analyze')

    labels = {
        'en': ('body words (including headings)', 'Frequent words', '(none)', 'body matches',
               'per 100 words', 'word coverage', 'field missing', 'present', 'absent'),
        'fr': ('mots (titres inclus)', 'Mots fréquents', '(aucun)', 'occurrences',
               'pour 100 mots', 'des mots', 'champ manquant', 'présent', 'absent'),
        'es': ('palabras (títulos incluidos)', 'Palabras frecuentes', '(ninguna)', 'coincidencias',
               'por 100 palabras', 'de las palabras', 'campo ausente', 'presente', 'ausente'),
    }[lang]
    total, frequency, empty, matches, per, share, missing, present, absent = labels
    print(f'{len(words)} {total}')
    frequent = Counter(w for w in words if w not in common and len(w) > 1)
    print(f'{frequency}: ' + (', '.join(f'{w} ({n})' for w, n in frequent.most_common(8)) or empty))
    for keyword, pattern in terms:
        count = sum(len(pattern.findall(s)) for s in sections)
        coverage = 100 * count * len(WORD.findall(keyword)) / len(words)
        print(f'{keyword}: {count} {matches}; {100 * count / len(words):.2f} {per}; '
              f'{coverage:.2f}% {share}')
        for field, values in fields.items():
            placement = missing
            if values:
                placement = present if any(pattern.search(normalise(v)) for v in values) else absent
            print(f'  {field}: {placement}')
    return 0
