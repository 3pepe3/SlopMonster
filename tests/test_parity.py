"""Compare aligned examples by language and genre, including the exact rule group."""
from collections import Counter, defaultdict
import contextlib
import io
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from deslop import audit, report
from slopmonster.copy_input import normalise
from slopmonster.feedback import CONTEXTS, GROUPS
from slopmonster.languages import LOCALES, base, nfc


def benchmark(path):
    counts = defaultdict(Counter)
    issues = []
    with path.open(encoding='utf-8', newline='') as f:
        for i, row in enumerate(csv.DictReader(f, delimiter='\t'), 2):
            context = row['context']
            expected = set() if row['expected'] == 'clean' else set(row['expected'].split(','))
            if context not in CONTEXTS or expected - set(GROUPS[:6]):
                raise ValueError(f'Invalid context or group at line {i}')
            for locale in LOCALES:
                if locale == 'auto':
                    continue
                text = normalise(nfc(row[base(locale)]))
                if not text:
                    raise ValueError(f'Missing translation at line {i}')
                hits = audit(text, lang=locale, context=context)
                actual = {name for name in GROUPS[:6] if hits[name]}
                stats = counts[locale, context]
                stats['clean' if not expected else 'positive'] += 1
                stats['extra'] += len(actual - expected)
                stats['miss'] += len(expected - actual)
                with contextlib.redirect_stdout(io.StringIO()):
                    score = report(hits, lang=base(locale))
                if score != 6 - len(expected):
                    issues.append(f'{i} {locale} {context}: score {score}/6')
                if actual != expected:
                    issues.append(f'{i} {locale} {context} {text!r}: expected {expected}, got {actual}')
    for locale in (code for code in LOCALES if code != 'auto'):
        for context in CONTEXTS:
            c = counts[locale, context]
            if not c['clean'] or not c['positive']:
                issues.append(f'{locale} {context} needs both clean and positive examples')
            print(f"{locale:6} {context:10} clean={c['clean']} positive={c['positive']} "
                  f"false positives={c['extra']} missed groups={c['miss']}")
    if issues:
        raise SystemExit('\n'.join(issues))


if __name__ == '__main__':
    benchmark(Path(__file__).with_name('parity.tsv'))
