"""Opt-in local voice measurements. Do not retain whole sentences or filenames."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
from statistics import mean, pstdev

from .clause_pairing import _units
from .editorial import WORD
from .languages import base, COMMON_WORDS, LOCALES
from .review import extract, files

CUES = {
    'first_person': r'\b(?:I|we|my|our|je|nous|mon|notre|yo|nosotros|mi|nuestro)\b',
    'direct_address': r'\b(?:you|your|tu|vous|votre|tú|usted|ustedes|vos|vosotros)\b',
    'formal_address': r'\b(?:dear|sincerely|madame|monsieur|vous|cordialement|usted|ustedes|atentamente)\b',
    'humor_cues': r'\b(?:kidding|joking|haha|lol|plaisante|blague|jajaja|broma)\b|[😂😅😉]',
}


def measure(documents, lang):
    counts, phrases, cues = Counter(), Counter(), Counter()
    lengths, paragraphs = [], []
    for path, source in documents:
        text, _, boundaries = extract(source, path)
        size = 0
        for item in _units(text, boundaries):
            if item is None:
                if size:
                    paragraphs.append(size)
                size = 0
                continue
            sentence = item[1]
            tokens = [w for w in WORD.findall(sentence.casefold()) if w.isalpha()]
            if not tokens:
                continue
            lengths.append(len(tokens))
            size += 1
            counts.update(w for w in tokens if w not in COMMON_WORDS[base(lang)])
            phrases.update(' '.join(t) for t in zip(tokens, tokens[1:], tokens[2:]) if len(tokens) > 3)
            for name, cue in CUES.items():
                cues[name] += bool(re.search(cue, sentence, re.I))
            cues['questions'] += sentence.endswith('?')
    if not lengths:
        raise ValueError('no sentences with words in the selected material')
    metrics = dict(words_per_sentence=mean(lengths), length_spread=pstdev(lengths),
                   sentences_per_paragraph=mean(paragraphs),
                   **{k: n/len(lengths) for k, n in cues.items()})
    return dict(sentences=len(lengths), metrics={k: round(v, 3) for k, v in metrics.items()},
                vocabulary=[word for word, n in counts.most_common(30) if n >= 2],
                expressions=[term for term, n in phrases.most_common(15) if n >= 2])


def check(profile, source, path, lang):
    if not isinstance(profile, dict) or profile.get('version') != 1 or profile.get('lang') != lang:
        raise ValueError('profile version or language does not match')
    observed = measure([(path, source)], lang)
    flags = []
    for key, value in observed['metrics'].items():
        baseline = profile['metrics'][key]
        floor = {'words_per_sentence': 4, 'length_spread': 3, 'sentences_per_paragraph': 1}.get(key, .3)
        if abs(baseline-value) > max(floor, baseline*.5):
            flags.append(f'{key}: {baseline} → {value}')
    text = extract(source, path)[0].casefold()
    for word in profile['avoid']:
        if re.search(r'(?<!\w)' + re.escape(word.casefold()) + r'(?!\w)', text):
            flags.append(f'avoid: {word}')
    def echoed(key):
        return [v for v in profile[key] if re.search(r'(?<!\w)' + re.escape(v) + r'(?!\w)', text)]
    return dict(lang=lang, baseline=profile['metrics'], sample=observed, flags=flags,
                familiar_words=echoed('vocabulary'), recurring_phrases=echoed('expressions'),
                short_sample=min(profile['sentences'], observed['sentences']) < 5)


def voice_cli(argv):
    parser = argparse.ArgumentParser(prog='deslop.py voice', description=__doc__)
    parser.add_argument('action', choices=('learn', 'check'))
    parser.add_argument('path', type=Path)
    parser.add_argument('--lang', choices=LOCALES[:-1], default='en')
    parser.add_argument('--profile', type=Path)
    parser.add_argument('--avoid', action='append', default=[])
    args = parser.parse_args(argv)
    path = args.profile or Path(f'.slopmonster-voice-{args.lang}.json')
    try:
        if args.action == 'learn':
            data = measure(((f, f.read_text(encoding='utf-8')) for f in files(args.path)), args.lang)
            data.update(version=1, lang=args.lang, avoid=args.avoid)
            with open(path, 'x', encoding='utf-8', opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
                json.dump(data, stream, indent=2, ensure_ascii=False)
            print(f"{path} · {data['sentences']} sentences")
            return 0
        if args.avoid:
            parser.error('--avoid is only available with learn')
        result = check(json.loads(path.read_text(encoding='utf-8')), args.path.read_text(encoding='utf-8'),
                       args.path, args.lang)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(bool(result['flags']))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.exit(2, f'voice: {error}\n')
