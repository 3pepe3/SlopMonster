"""Rule six, adapted from Ryan Bundy's upstream SlopMonster PR #14.

French and Spanish shapes mirror the English ones: a relabel pair, an
ordinal drumbeat, an indefinite noun chiasmus, plus the advisory echo and
flat splice. The indefinite restriction carries over, for the same reason:
a definite pair is a referential identity claim, in any of the three
languages.
"""
from collections import Counter
import re

ABBREV = frozenset('e.g. i.e. etc. vs. cf. no. fig. ch. pp. mr. mrs. dr. st.'.split())
_WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")

# Function words, too common to mean anything when two clauses share one.
PAIRING_STOP = frozenset("""
about above after again against almost along already also although always among another
because become becomes been before behind being below beside besides better between beyond
both bring cannot come could does doing done down during each either enough even ever
every everything except first from further getting given gives going gone have having
here hers himself his however inside instead into itself just keep kept like made make
makes making many maybe might more most much must myself near needs neither never next
nobody none nothing often once only other others ought ourselves outside over past
perhaps please quite rather really same seems several shall should simply since some
something sometimes soon still such taken takes than that their theirs them themselves
then there these they thing things this those though through thus together toward under
until upon used uses using very want well went were what when where whether which while
whole whose will with within without would your yours yourself
""".split())

# "Developers call this a linter. Everyone else can call it a checker that will
# not let you ship." Two adjacent sentences that each relabel the same thing for
# a different audience. The object must be third person, which is what keeps
# every "call us today" out of it.
CALL = re.compile(
    r"^(.+?)\s+(?:(?:can|could|would|will|may|might)\s+)?calls?\s+"
    r"(?:it|this|that|these|those|them)\s+"
    r"(?:(?:an?|the)\s+)?([a-z][a-z-]{2,})", re.I)

# The guard that keeps the function-invocation sense out: "The client calls it
# once at startup. The server calls it again on reconnect." is not a relabel.
CALL_ADVERB = frozenset("""
once twice again back later directly first last home out off now then early often
daily nightly twice repeatedly asynchronously synchronously internally externally
""".split())

COUNTS = 'one two three four five six seven eight nine ten'.split()
ORDINALS = 'first second third fourth fifth sixth seventh eighth ninth tenth'.split()
COUNT_OPEN = re.compile(r'^(' + '|'.join(COUNTS) + r'|[0-9]{1,2})\s+[a-z]', re.I)
ORDINAL_OPEN = re.compile(r'^the\s+(' + '|'.join(ORDINALS) + r')\s+([\w-]+)', re.I)

ORDINAL_VERB = frozenset("""
is was are were does do did has have had goes comes came asks adds matters counts sells
tells makes takes gets says can cannot will must should would could might shows means
answers explains checks catches runs reads writes holds stops starts ends belongs
""".split())

# "a page that smells of it is a page they stop trusting." The same head noun
# opens and closes the clause, so the sentence arrives back where it started
# instead of developing.
#
# Both determiners must be INDEFINITE, and that restriction is the rule. The
# definite form is a referential identity claim carrying real information —
# "The default branch in that repo is the branch the workflow checks out",
# "The first argument you pass is the argument the callback receives". Five of
# five ordinary technical sentences of that shape fire on the naive version.
# A linter that cries wolf gets switched off.
#
# The two-modifier tolerance is what sees "a sales failure before it is a
# writing failure", and it is only safe because of the indefinite restriction.
# The two decisions are coupled. Do not keep one without the other.
#
# "A backup that is not restored is not a backup" stays clean for free: the
# determiner must follow the copula immediately, and negation puts `not` there.
CHIASMUS = re.compile(
    r'\b(?:a|an)\s+(?:[a-z]+\s+){0,2}?([a-z]{4,})\b'
    r'[^.!?]{2,60}?'
    r'\b(?:is|was|are|were)\s+(?:a|an)\s+(?:[a-z]+\s+){0,2}?\1\b'
    r'[^.!?]{0,60}', re.I)

# A subordinator IS the logical connector whose absence defines a flat splice.
SPLICE_SUBORDINATOR = re.compile(
    r'\b(?:because|since|so|then|therefore|thus|which|when|while|if|unless|after|'
    r'before|although|though|whereas|until|once)\b', re.I)
SPLICE_SUBJECT = re.compile(r"^(?:a|an|the|it|this|that|they|we|you|i|he|she|there)\b|^[A-Z]")


# ── French and Spanish shapes ────────────────────────────────────────────────
# Accented letters are word characters here. The English word pattern stays
# ASCII on purpose, so English scoring does not move.
_WORD_I18N = re.compile(r"[^\W\d_][\w'-]*")

_PAIRING_STOP_I18N = {
    'fr': frozenset("""
alors aussi autre autres avant avec avoir bien cela celle celui ceux chaque
chez comme dans depuis deux doit donc dont elle elles encore entre était
être faire fait faut fois ici ils juste leur leurs lui mais même moins
nous notre nous-mêmes ont par parce parmi pas pendant peut plus pour
pourquoi quand que quel quelle quelles quels qui quoi sans ses soit sont
sous souvent sur tandis tant tel telle tellement toujours tous tout toute
toutes très trop vers vos votre vous vraiment
""".split()),
    'es': frozenset("""
ahora algo algún alguna algunas alguno algunos antes así aun aunque cada
como con contra cuando cuanto de desde donde dos durante ella ellas ellos
entre era es esa esas ese eso esos esta estas este esto estos estar fue
han hasta hay incluso junto la las le les lo los más me mediante menos mi
mis mucha muchas mucho muchos muy nada ni no nos nosotros nuestra nuestras
nuestro nuestros o otra otras otro otros para pero poco por porque puede
pueden pues que quien quienes se según ser si sin sobre solo son su sus
también tan tanto te tiene tienen toda todas todo todos tu tus un una
unas uno unos usted ustedes ya yo
""".split()),
}

# "Les développeurs appellent ça un linter. Les autres l'appellent un
# garde-fou." / "Los desarrolladores lo llaman un linter. Los demás lo
# llaman un filtro." The object stays third person, which keeps every
# "appelez-nous" and "llámanos" out of it.
_CALL_I18N = {
    'fr': re.compile(
        r"^(.+?)\s+(?:(?:peuvent|peut|pourraient|pourrait)\s+)?"
        r"(?:l['’]appell(?:ent|e)|appell(?:ent|e)\s+(?:ça|cela|ceci|le|la|les))\s+"
        r"(?:(?:un|une|le|la)\s+)?([^\W\d_][\w-]{2,})", re.I),
    'es': re.compile(
        r"^(.+?)\s+(?:(?:pueden|puede|podrían|podría)\s+)?"
        r"(?:(?:lo|la|los|las)\s+llama(?:n)?|llama(?:n)?\s+(?:esto|eso|lo|la|los|las))\s+"
        r"(?:(?:un|una|el|la)\s+)?([^\W\d_][\w-]{2,})", re.I),
}
_CALL_ADVERB_I18N = {
    'fr': frozenset('souvent toujours directement automatiquement rarement parfois ensuite enfin dabord'.split()),
    'es': frozenset('siempre directamente automáticamente raramente a veces luego finalmente primero'.split()),
}

_COUNTS_I18N = {
    'fr': 'un deux trois quatre cinq six sept huit neuf dix'.split(),
    'es': 'uno dos tres cuatro cinco seis siete ocho nueve diez'.split(),
}
_ORDINALS_I18N = {
    'fr': 'premier première deuxième troisième quatrième cinquième sixième septième huitième neuvième dixième'.split(),
    'es': 'primero primera segundo segunda tercero tercera cuarto cuarta quinto quinta sexto sexta séptimo séptima octavo octava noveno novena décimo décima'.split(),
}
# Ordinal position, so "le cinquième" and "la quinta" both read as five.
_ORDINAL_VALUE_I18N = {
    'fr': {word: i + 1 for i, word in enumerate(
        'premier deuxième troisième quatrième cinquième sixième septième huitième neuvième dixième'.split())},
    'es': {},
}
_ORDINAL_VALUE_I18N['fr']['première'] = 1
for _i, _pair in enumerate(zip(
        'primero segundo tercero cuarto quinto sexto séptimo octavo noveno décimo'.split(),
        'primera segunda tercera cuarta quinta sexta séptima octava novena décima'.split())):
    _ORDINAL_VALUE_I18N['es'][_pair[0]] = _i + 1
    _ORDINAL_VALUE_I18N['es'][_pair[1]] = _i + 1

_COUNT_OPEN_I18N = {
    lang: re.compile(r'^(' + '|'.join(counts) + r'|[0-9]{1,2})\s+[^\W\d_]', re.I)
    for lang, counts in _COUNTS_I18N.items()}
_ORDINAL_OPEN_I18N = {
    'fr': re.compile(r'^(?:le|la)\s+(' + '|'.join(_ORDINALS_I18N['fr']) + r')\s+([\w-]+)', re.I),
    'es': re.compile(r'^(?:el|la)\s+(' + '|'.join(_ORDINALS_I18N['es']) + r')\s+([\w-]+)', re.I),
}
_ORDINAL_VERB_I18N = {
    'fr': frozenset('est était sont demande ajoute compte vend dit fait prend obtient montre signifie explique vérifie attrape lit écrit tient commence finit appartient'.split()),
    'es': frozenset('es era son pide pregunta añade cuenta vende dice hace toma obtiene muestra significa explica verifica atrapa lee escribe sostiene empieza termina pertenece'.split()),
}

_CHIASMUS_I18N = {
    'fr': re.compile(
        r'\b(?:un|une)\s+(?:[^\W\d_]+\s+){0,2}?([^\W\d_]{4,})\b'
        r'[^.!?]{2,60}?'
        r'\b(?:est|était|sont)\s+(?:un|une)\s+(?:[^\W\d_]+\s+){0,2}?\1\b'
        r'[^.!?]{0,60}', re.I),
    'es': re.compile(
        r'\b(?:un|una)\s+(?:[^\W\d_]+\s+){0,2}?([^\W\d_]{4,})\b'
        r'[^.!?]{2,60}?'
        r'\b(?:es|era|son)\s+(?:un|una)\s+(?:[^\W\d_]+\s+){0,2}?\1\b'
        r'[^.!?]{0,60}', re.I),
}

_SPLICE_I18N = {
    'fr': (re.compile(r',\s+et\s+', re.I),
           re.compile(r'\b(?:parce que|puisque|donc|alors|ainsi|qui|quand|pendant que|si|sauf si|après|avant|bien que|tandis que|jusqu)\b', re.I),
           re.compile(r"^(?:un|une|le|la|les|il|elle|ils|elles|nous|vous|je|ce|cela)\b|^[A-ZÀ-Þ]")),
    'es': (re.compile(r',\s+(?:y|e)\s+', re.I),
           re.compile(r'\b(?:porque|ya que|entonces|así que|que|cuando|mientras|si|a menos que|después|antes|aunque|hasta)\b', re.I),
           re.compile(r'^(?:un|una|el|la|los|las|él|ella|ellos|ellas|nosotros|tú|esto|eso)\b|^[A-ZÁÉÍÓÚÑ]')),
}

_ABBREVIATIONS = {
    'en': ABBREV,
    'fr': frozenset('etc. ex. dr. dre. mme. m. me. p.'.split()),
    'es': frozenset('etc. ej. pág. núm. dr. dra. sr. sra. ud. uds.'.split()),
}

ADVISORY_CAP = 5


def _words(s, lang='en'):
    return (_WORD if lang == 'en' else _WORD_I18N).findall(s)


def _content(s, lang='en'):
    """The words in a clause that could carry an echo. Everything else is glue."""
    stop = PAIRING_STOP if lang == 'en' else _PAIRING_STOP_I18N[lang]
    return {w.lower() for w in _words(s, lang)
            if len(w) >= 5 and w.lower() not in stop}


def _relabel(sentence, lang='en'):
    if lang == 'en':
        match = CALL.match(sentence)
        if match:
            subject, label = (word.lower() for word in match.groups())
            if label not in CALL_ADVERB and not label.endswith('ly'):
                return subject, label
        return None
    match = _CALL_I18N[lang].match(sentence)
    if match:
        subject, label = (word.lower() for word in match.groups())
        if label not in _CALL_ADVERB_I18N[lang]:
            return subject, label
    return None


def _ordinal_drumbeat(first, second, lang='en'):
    if lang == 'en':
        count = COUNT_OPEN.match(first)
        ordinal = ORDINAL_OPEN.match(second)
        if not count or not ordinal or ordinal[2].lower() not in ORDINAL_VERB:
            return False
        # Picking a member of an existing set ("Three reports ... The first is ...")
        # conveys information. The reported flourish counts up to an extra member.
        token = count[1].lower()
        value = int(token) if token.isdigit() else COUNTS.index(token) + 1
        return ORDINALS.index(ordinal[1].lower()) == value
    count = _COUNT_OPEN_I18N[lang].match(first)
    ordinal = _ORDINAL_OPEN_I18N[lang].match(second)
    if not count or not ordinal or ordinal[2].lower() not in _ORDINAL_VERB_I18N[lang]:
        return False
    token = count[1].lower()
    value = int(token) if token.isdigit() else _COUNTS_I18N[lang].index(token) + 1
    return _ORDINAL_VALUE_I18N[lang][ordinal[1].lower()] == value + 1


def _units(text, boundaries):
    """Yield (offset, sentence), with None between independent blocks of prose."""
    start = 0
    for end in (*boundaries, len(text)):
        segment = text[start:end]
        cursor = 0
        # A standalone dot is the Markdown extractor's structural separator.
        for match in re.finditer(r'(?<!\S)\.(?!\S)|(?<=[.!?])\s+', segment):
            raw = segment[cursor:match.start()]
            if raw.strip():
                yield start + cursor + len(raw) - len(raw.lstrip()), raw.strip()
            if match[0] == '.':
                yield None
            cursor = match.end()
        raw = segment[cursor:]
        if raw.strip():
            yield start + cursor + len(raw) - len(raw.lstrip()), raw.strip()
        start = end
        yield None


def clause_pairing(text, locate=None, boundaries=(), lang='en'):
    """Return scored and advisory (label, excerpt) findings in reading order."""
    scored, advisory = [], []
    units = list(_units(text, boundaries))
    frequency = Counter(word for unit in units if unit for word in _content(unit[1], lang))

    def record(group, label, excerpt, offset):
        if group is advisory and len(group) >= ADVISORY_CAP:
            return
        group.append((label, excerpt))
        if locate:
            locate(offset, label if group is scored else label + ' (advisory)')

    previous = None
    for unit in units:
        if unit is None:
            previous = None
            continue
        offset, sentence = unit
        words = _words(sentence, lang)
        if previous:
            prev_offset, first, first_words = previous
            excerpt = f'{first[:38]} … {sentence[:38]}'
            if len(first_words) <= 14 and len(words) <= 14:
                left, right = _relabel(first, lang), _relabel(sentence, lang)
                if left and right and left[0] != right[0] and left[1] != right[1]:
                    record(scored, 'relabel-pairing', excerpt, prev_offset)
            if len(first_words) <= 14 and len(words) <= 16 and _ordinal_drumbeat(first, sentence, lang):
                record(scored, 'ordinal-drumbeat', excerpt, prev_offset)
            if 3 <= len(first_words) <= 12 and 3 <= len(words) <= 12:
                shared = sorted(w for w in _content(first, lang) & _content(sentence, lang) if frequency[w] <= 3)
                if shared:
                    record(advisory, f'echo-pairing on "{shared[0]}"', excerpt, prev_offset)

        match = (CHIASMUS if lang == 'en' else _CHIASMUS_I18N[lang]).search(sentence)
        if match:
            record(scored, f'noun-chiasmus on "{match[1].lower()}"',
                   match[0][:70].strip(), offset + match.start())

        if lang == 'en':
            splice, subordinator, subject = None, SPLICE_SUBORDINATOR, SPLICE_SUBJECT
            halves = re.split(r',\s+and\s+', sentence, flags=re.I)
        else:
            splice, subordinator, subject = _SPLICE_I18N[lang]
            halves = splice.split(sentence)
        if len(halves) == 2:
            left, right = halves
            if (',' not in left and ',' not in right
                    and 5 <= len(_words(left, lang)) <= 14 and 5 <= len(_words(right, lang)) <= 14
                    and subject.match(right) and not subordinator.search(right)
                    and not (_content(left, lang) & _content(right, lang))):
                record(advisory, 'flat-splice', sentence[:70], offset)

        tail = sentence.rsplit(None, 1)[-1].lower()
        previous = None if tail in _ABBREVIATIONS[lang] else (offset, sentence, words)

    return scored, advisory
