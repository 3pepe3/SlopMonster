"""Language selection shared by scoring, comparison and keyword tools."""
import re
import sys
import unicodedata

LOCALES = ('en', 'fr', 'fr-FR', 'fr-CA', 'es', 'es-ES', 'es-419', 'es-MX', 'auto')


def add_language(parser):
    parser.add_argument('--lang', choices=LOCALES, default='en',
                        help='language or regional variant (default en). auto explains its choice on stderr')


def nfc(text):
    return unicodedata.normalize('NFC', text)


def base(locale):
    return locale.split('-')[0]


COMMON_WORDS = {
    'en': frozenset("""
the and of to in is you that it he was for on are as with his they i at be this have
from or one had by word but not what all were we when your can said there use an each
which she do how their if will up other about out many then them these so some her would
make like him into time has look two more write go see number no way could people my
than first water been call who oil its now find long down day did get come made may part
""".split()),
    'fr': frozenset("""
le la les de des du un une et est dans que qui pour pas sur plus par au aux ce il ne se
son sa ses avec être ont nous vous ils elles mais ou comme tout tous même aussi leur lui
y en on si fait peut ces cet cette mes tes nos vos mon ma ton ta sont été chez entre
vers sans sous depuis pendant avant après contre
""".split()),
    'es': frozenset("""
el la los las de un una unos unas y o en es que del se por para con no su al lo como más
pero sus le ya este sí porque esta entre cuando muy sin sobre también me hasta hay donde
quien desde todo nos durante uno ni contra otros ese eso ante ellos esto mí antes
algunos qué yo otro otras otra él tanto esa estos mucho quienes nada muchos cual poco
ella estar estas algunas algo nosotros mi mis tú te ti tu tus ellas nosotras vosotros
vosotras os mío mía tuyo tuya
""".split()),
}


def detection(text):
    """Report counts as evidence, never as calibrated confidence."""
    tokens = re.findall(r"[^\W\d_]+", nfc(text).casefold())
    counts = {lang: sum(t in words for t in tokens) for lang, words in COMMON_WORDS.items()}
    ranked = sorted(counts, key=counts.get, reverse=True)
    first, second = ranked[:2]
    if not counts[first]:
        return 'en', 'no signal, falling back to English', counts
    if counts[first] == counts[second]:
        return 'en', 'tie, falling back to English', counts
    if counts[first] < 3 or counts[first] - counts[second] < 2:
        reason = 'weak signal'
    elif counts[second] * 4 >= counts[first] * 3:
        reason = 'close counts, possibly mixed text'
    else:
        reason = 'highest word count'
    return first, reason, counts


def detect_language(text):
    return detection(text)[0]


def resolve(locale, text):
    if locale != 'auto':
        return locale
    lang, reason, counts = detection(text)
    detail = ', '.join(f'{key}={value}' for key, value in counts.items())
    print(f'auto → {lang} ({reason}, {detail}). Use --lang for short or mixed copy.', file=sys.stderr)
    return lang
