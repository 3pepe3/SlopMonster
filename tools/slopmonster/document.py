"""Section and sentence patterns, kept independent of the six scored rules."""
from collections import Counter, defaultdict
import re
from .clause_pairing import _units
from .editorial import WORD
from .languages import COMMON_WORDS

CUES = {
    'authority': r'\b(?:experts agree|studies show|research proves|les experts sont unanimes|des études montrent|los expertos coinciden|los estudios demuestran)\b',
    'anecdote': r'\b(?:i remember (?:one|the first) time|in my years of experience|je me souviens d\'une fois|au cours de ma carrière|recuerdo una vez|en mis años de experiencia)\b',
    'obvious': r'\b(?:it goes without saying|as (?:we all|everyone) know[s]?|il va sans dire|comme chacun sait|como todos sabemos|no hace falta decir)\b',
}
SYNONYMS = [
    'buy purchase', 'cost price', 'quick fast rapid', 'reduce cut lower', 'expenses costs',
    'acheter acquérir', 'frais coûts', 'prix tarif', 'diminuer réduire', 'rapide vite',
    'comprar adquirir', 'precio coste costo', 'gastos costes costos', 'reducir disminuir', 'rápido veloz',
]
ALIASES = {word: group.split()[0] for group in SYNONYMS for word in group.split()}


def patterns(text, boundaries, lang, markup=''):
    paragraphs = []
    current = []
    sentences = []
    seen = defaultdict(list)
    for unit in _units(text, boundaries):
        if not unit:
            if current:
                paragraphs.append(current)
                current = []
            continue
        pos, sentence = unit
        words = WORD.findall(sentence.casefold())
        if not words:
            continue
        current.append((pos, words))
        sentences.append((pos, sentence, len(words)))
        for key, pattern in CUES.items():
            if re.search(pattern, sentence, re.I):
                yield pos, key, sentence
    if not sentences:
        return
    openings = Counter(tuple(p[0][1][:3]) for p in paragraphs if len(p[0][1]) >= 3)
    for para in paragraphs:
        start = tuple(para[0][1][:3])
        if openings[start] >= 3:
            yield para[0][0], 'opening', ' '.join(start)
    if len(paragraphs) >= 4 and len({len(p) for p in paragraphs}) == 1:
        lengths = [sum(len(words) for _, words in p) for p in paragraphs]
        if min(lengths) >= 8 and max(lengths) <= 1.2 * min(lengths):
            yield paragraphs[-1][0][0], 'symmetry', str(lengths[:8])
    run = []
    keywords = []
    for i, (pos, sentence, size) in enumerate(sentences):
        run = (run + [size])[-5:]
        if len(run) == 5 and min(run) >= 4 and max(run) - min(run) <= 1:
            yield pos, 'cadence', str(run)
            run = []
        terms = {ALIASES.get(w, w) for w in WORD.findall(sentence.casefold())
                 if len(w) > 2 and w not in COMMON_WORDS[lang]}
        if len(terms) >= 3:
            # Bound work for long documents. Compare only recent candidates sharing a term.
            candidates = {j for t in terms for j in seen[t][-8:]}
            for j in sorted(candidates):
                prev = keywords[j]
                if len(prev & terms) / len(prev | terms) >= .75:
                    yield pos, 'conclusion' if i == len(sentences)-1 else 'argument', sentence
                    break
            for t in terms:
                seen[t].append(i)
        keywords.append(terms)
    if markup and len(re.findall(r'\*\*[^*\n]+\*\*|<strong\b|<b\b|^#{1,6}\s', markup, re.M | re.I)) >= max(5, len(sentences)):
        yield sentences[0][0], 'formatting', 'bold / headings'
