"""Conservative comparisons of explicitly expressed facts. Never certify equivalence."""
from collections import defaultdict
from functools import lru_cache
import re

from .languages import nfc

NUMBERS = {
    'en': 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty',
    'fr': 'zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf vingt',
    'es': 'cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte',
}
DAYS = {
    'en': 'monday tuesday wednesday thursday friday saturday sunday today tomorrow yesterday',
    'fr': 'lundi mardi mercredi jeudi vendredi samedi dimanche aujourd’hui demain hier',
    'es': 'lunes martes miércoles jueves viernes sábado domingo hoy mañana ayer',
}
MONTHS = {
    'en': 'january february march april may june july august september october november december',
    'fr': 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre',
    'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre',
}
UNITS = {
    'day': r'days?|jours?|días?', 'week': r'weeks?|semaines?|semanas?',
    'month': r'months?|mois|mes(?:es)?', 'year': r'years?|ans?|años?',
    'hour': r'hours?|heures?|horas?|h', 'minute': r'minutes?|minutos?|min',
    'EUR': r'euros?|eur', 'USD': r'usd', 'CAD': r'cad', 'MXN': r'mxn', 'GBP': r'gbp',
    'dollar': r'dollars?|dólares|dólar', 'peso': r'pesos?', 'kg': 'kg', 'km': 'km',
}
TERMS = {
    'included': r'includes?|included|inclus(?:e|es)?|inclut|compris(?:e|es)?|incluye[ns]?|incluid[oa]s?',
    'excluded': r'excludes?|excluded|extra charge|costs extra|exclut|exclu[es]*|en supplément|excluye[ns]?|excluid[oa]s?|coste adicional',
    'required': r'must|shall|doit|doivent|devez|faut|debe[ns]?|hay que|deberá[ns]?',
    'possible': r'may|might|could|can|peut|pouvons|pouvez|peuvent|pourrait|puede[ns]?|podemos|podría[ns]?',
    'promise': r'will|promise[sd]?|promet\w*|livrer(?:ai|ons|a|ont)|enverr(?:ai|ons|a|ont)|entregar(?:é|emos|á|án)|enviar(?:é|emos|á|án)',
    'conditional': r'if|si', 'except': r'unless|except|sauf|salvo|a menos que',
    'minimum': r'at least|au moins|al menos|como mínimo',
    'maximum': r'at most|au plus(?! tard)|como máximo',
    'negative': r'not|never|cannot|no|pas|jamais|nunca|jamás|sin|without|sans',
    'before': r'before|avant|antes', 'after': r'after|après|después',
    'refund': r'refundable|remboursable|reembolsable',
    'final': r'non[- ]refundable|non remboursable|no reembolsable',
    'optional': r'optional|facultati(?:f|ve)|opcional',
    'guaranteed': r'guarantee[ds]?|garanti[est]*|garantizad[oa]s?',
}
NAME = r'[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]+(?:[-’\'][A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]+)*'
ACTORS = re.compile(
    rf'\b({NAME})\s+(?:(?i:must|shall|will|may|doit|devra|debe|deberá)\s+'
    rf'|(?i:pays|sends|owes|signs|approves|verse|paie|envoie|signe|paga|envía|firma)\b)')
RECIPIENT = re.compile(rf'(?:(?:to|à|a)\s+)?\b({NAME})\b')
NON_NAMES = set('Please Kindly We I You He She They It The On Nous Vous Il Elle Les Le La El Los Las'.split())


@lru_cache(maxsize=3)
def quantity_rules(lang):
    words = {w: str(i) for i, w in enumerate(NUMBERS[lang].split())}
    # Avoid counting every French/Spanish indefinite article as a quantity.
    if lang != 'en':
        words.update(un='1', une='1', una='1')
    tens = {'en': 'twenty thirty forty fifty sixty seventy eighty ninety',
            'fr': 'vingt trente quarante cinquante soixante soixante-dix quatre-vingt quatre-vingt-dix',
            'es': 'veinte treinta cuarenta cincuenta sesenta setenta ochenta noventa'}
    for n, tens_word in enumerate(tens[lang].split(), 2):
        words[tens_word] = str(n * 10)
        for k, unit in enumerate(NUMBERS[lang].split()[1:10], 1):
            prefix = tens_word
            if lang == 'fr' and n in (7, 9):
                unit = NUMBERS[lang].split()[10 + k]
                prefix = 'soixante' if n == 7 else 'quatre-vingt'
            joiner = {'en': '-', 'fr': '-et-' if k == 1 and n < 8 else '-', 'es': ' y '}[lang]
            compound = prefix + joiner + unit
            if lang == 'es' and n == 2:
                compound = 'veinti' + {2: 'dós', 3: 'trés', 6: 'séis'}.get(k, unit)
            words[compound] = str(n * 10 + k)
            words[compound.replace('-', ' ')] = words[compound]
    if lang == 'fr':
        words['quatre-vingts'] = '80'
    alternatives = '|'.join(sorted(words, key=len, reverse=True))
    return words, re.compile(r'(?<!\w)(?:\d+(?:[.,]\d+)*|' + alternatives + r')(?!\w)')


def expression(terms):
    alternatives = sorted(terms.values(), key=len, reverse=True)
    return re.compile(r'\b(?:' + '|'.join(alternatives) + r')\b', re.I)


def canonical(match, terms):
    return next(k for k, pattern in terms.items() if re.fullmatch(pattern, match, re.I))


UNIT = expression(UNITS)
TERM = expression(TERMS)


CLOCK = re.compile(
    r'(?<![\w:])(?P<twelve>0?[1-9]|1[012])(?::(?P<minutes>[0-5]\d))?[^\S\n]*'
    r'(?P<period>[ap])\.?[^\S\n]*m\.?(?!\w)'
    r'|(?<![\w:])(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)(?![\d:])'
    r'|(?<!\w)(?P<french>\d{1,2})[^\S\n]*h(?:[^\S\n]*(?P<minute_fr>[0-5]\d))?(?!\w)',
    re.I,
)
DURATION = re.compile(
    r'\b(?:pendant|durant|dans|depuis|dure|durera|durée(?: de)?|en|sur|sous|'
    r'for|within|lasts?|during|durante|dentro de|dura|por)\s*$', re.I)
INTERVAL = {
    'fr': {'from now': r'dans', 'lasting': r'pendant|durant|dure|durera|durée de', 'within': r'sous'},
    'en': {'from now': r'in', 'lasting': r'for|lasting|lasts?', 'within': r'within'},
    'es': {'from now': r'dentro de|en', 'lasting': r'durante|por|dura', 'within': r'en un plazo de'},
}


def interval_kind(text, match, lang):
    """Distinguish time until an event from its duration, even with identical numbers."""
    unit = UNIT.match(text[match.end():].lstrip())
    if not unit or canonical(unit[0], UNITS) not in {'minute', 'hour'}:
        return None
    prefix = text[max(0, match.start()-32):match.start()]
    for kind, cue in INTERVAL[lang].items():
        if re.search(r'\b(?:' + cue + r')\s+$', prefix):
            return kind
    return None


def split_clocks(text, lang):
    """Separate clock values from quantities without changing the displayed copy."""
    times = []

    def clock(m):
        minute = m['minutes'] or m['minute'] or m['minute_fr'] or '00'
        if m['twelve']:
            hour = int(m['twelve']) % 12 + (12 if m['period'].lower() == 'p' else 0)
        else:
            hour = int(m['hour'] or m['french'])
        if m['french'] and (lang != 'fr' or hour > 23 or DURATION.search(text[max(0, m.start()-32):m.start()])):
            return f'{hour} h' + (f' {int(minute)} minutes' if minute != '00' else '')
        times.append(f'{hour:02}:{minute}')
        return ' '

    return CLOCK.sub(clock, text), times


def facts(text, lang):
    text = nfc(text).replace("'", "’")
    out = defaultdict(list)
    text, times = split_clocks(text, lang)
    if times:
        out['times'] = times
    words, quantity = quantity_rules(lang)
    dates = {word: DAYS['en'].split()[i] for i, word in enumerate(DAYS[lang].split())}
    dates.update({word: MONTHS['en'].split()[i] for i, word in enumerate(MONTHS[lang].split())})
    normalized = text.casefold()
    for m in re.finditer(r'\b(?:' + '|'.join(dates) + r')\b', normalized):
        if m[0] != 'may' or text[m.start():m.end()] == 'May' and re.search(r'\d', text[max(0,m.start()-4):m.end()+5]):
            out['dates'].append(dates[m[0]])
    normalized = re.sub(r'(?<=\d)[ \u202f\xa0](?=\d{3}\b)', '', normalized)
    for m in quantity.finditer(normalized):
        token = m[0]
        if token in {'un', 'une', 'una'} and not UNIT.match(normalized, m.end() + 1):
            continue
        if token in words:
            value = words[token]
        else:
            value = re.sub(r'[.,](?=\d{3}(?:[.,]|$))', '', token).replace(',', '.')
        out['quantities'].append(value)
        relation = interval_kind(normalized, m, lang)
        if relation:
            out['intervals'].append(relation)
    for m in re.finditer(r'[$€£¥₹%]|' + UNIT.pattern, text, re.I):
        if m[0] in '$€£¥₹%':
            unit = {'€': 'EUR', '£': 'GBP'}.get(m[0], m[0])
        else:
            unit = canonical(m[0], UNITS)
        out['units'].append(unit)
    terms_text = re.sub(r'\b(?:sans exception|sin excepción|without exception)\b', '', text, flags=re.I)
    terms_text = re.sub(r'\bif ([^.!?]{1,60}?) needs\b', r'if \1 must', terms_text, flags=re.I)
    for m in TERM.finditer(terms_text):
        if m[0] == 'May' and 'may' in out.get('dates', []):
            continue
        out['terms'].append(canonical(m[0], TERMS))
    out['terms'].extend('negative' for _ in re.finditer(r'n’t\b', text, re.I))
    for m in ACTORS.finditer(text):
        if m[1] in NON_NAMES:
            continue
        tail = re.split(r'[.!?;\n]', text[m.end():m.end()+90])[0]
        recipient = next((name for name in RECIPIENT.findall(tail)
                          if name not in NON_NAMES and name.casefold() not in dates
                          and name not in ('Eur', 'Usd')), '')
        out['responsibility'].append(' → '.join(filter(None, (m[1], recipient))))
    return dict(out)


def edition_changes(original, translated, lang):
    from .editorial import anchors
    old, new = facts(original, 'en'), facts(translated, lang)
    for key in ('link targets', 'placeholders'):
        old[key], new[key] = anchors(original, key), anchors(translated, key)
    return {k: [old.get(k, []), new.get(k, [])] for k in sorted(old.keys() | new.keys())
            if old.get(k, []) != new.get(k, [])}


def contradictions(text):
    """Match opposing terms about the same named subject in short sentences."""
    pairs = {'included': 'coverage', 'excluded': 'coverage', 'refund': 'refund', 'final': 'refund',
             'required': 'obligation', 'optional': 'obligation'}
    seen = {}
    for sentence in re.finditer(r'[^.!?\n]+', text):
        for match in TERM.finditer(sentence[0]):
            term = canonical(match[0], TERMS)
            if term not in pairs:
                continue
            subject = sentence[0][:match.start()] + ' ' + sentence[0][match.end():]
            subject = ' '.join(subject.casefold().split())
            if not subject:
                continue
            key = pairs[term], subject
            if key in seen and seen[key][0] != term:
                yield sentence.start()+match.start(), seen[key][1], sentence[0].strip()
            seen[key] = (term, sentence[0].strip())
