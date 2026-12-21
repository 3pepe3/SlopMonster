#!/usr/bin/env python3
"""Score English, French or Spanish prose in HTML, Markdown and plain text. See --help for inputs."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

from slopmonster import __version__
from slopmonster.clause_pairing import clause_pairing
from slopmonster.copy_input import markdown_prose, normalise, visible_text
from slopmonster.editorial import align_cli, compare_cli, seo_cli
from slopmonster.recording import captions_cli, rehearsal_cli, transcribe_cli
from slopmonster.speech import speech_cli
from slopmonster.reader import reader_cli
from slopmonster.resume_export import export_cli
from slopmonster.language_rules import LANGUAGES, root_pattern as _i18n_root_pattern
from slopmonster.languages import add_language, base, nfc, resolve
from slopmonster.feedback import (CONTEXTS, GROUPS, MARKETING, TIPS, TITLES,
                                  advice, softened, translate)

# ── the catalogue ────────────────────────────────────────────────────────────
# Grouped by why they are a tell, because the fix differs per group.

# Matched by root, so every inflection fires: `elevate` also catches elevates,
# elevated, elevating, elevation. Landing-page copy is written in the third
# person ("Acme elevates your workflow"), so exact-string matching missed the
# single most common surface form of every word here.
VOCAB = [
    'delve', 'leverage', 'seamless', 'elevate', 'robust', 'unlock', 'unleash',
    'empower', 'streamline', 'cutting-edge', 'state-of-the-art', 'game-changer',
    'game-changing', 'revolutionize', 'revolutionise', 'transformative',
    'transformation', 'innovate', 'holistic', 'synergy', 'synergies', 'paradigm', 'bespoke',
    'meticulous', 'tapestry', 'testament', 'beacon', 'unparalleled', 'supercharge',
    'turbocharge', 'effortless', 'next-level',
    # second tier: fine once in a long page, damning in every section
    'pivotal', 'foster', 'showcase', 'compelling', 'intuitive', 'world-class',
    'best-in-class',
]

# Words with an ordinary literal sense — "we craft furniture", "harness the
# horse", "the landscape of the valley". Matched exactly, never by root, so the
# innocent use survives and only the marketing inflection is caught.
VOCAB_EXACT = [
    'crafted', 'curated', 'harnessing', 'harness the power', 'journey', 'realm', 'landscape',
    'navigate the', 'in the world of', "in today's", 'ever-evolving', 'fast-paced',
    'look no further', 'dive in', "let's dive", 'deep dive', 'embark',
    'unlock the power', 'buckle up', 'the secret sauce', 'level up',
]


def _root_pattern(word):
    """A regex matching `word` and its inflections.

    Strip a trailing e/ed/ing/ly to get the root, then allow the suffixes back.
    The bare `e?` alternative is load-bearing: without it, stripping the `e` from
    `elevate` leaves `elevat`, which no longer matches the base form itself.
    """
    root = re.sub(r'(ed|ing|ly|e)$', '', word)
    if len(root) < 4:                     # too short to stem safely
        return rf"(?<!\w){re.escape(word)}(?!\w)"
    return rf"(?<!\w){re.escape(root)}(?:e|es|ed|ing|ion|ions|ional|ive|al|ally|s|ly|ness)?(?!\w)"

# Negated "just/only/merely/simply", in either register.
#
# `\bnot\b` cannot match inside `isn't` — there is no standalone `not` token there — so
# an uncontracted-only pattern misses every contracted form, which is the register a
# model reaches for when it is trying hardest to sound human. Matching the `n't` suffix
# covers isn't / aren't / wasn't / doesn't / don't / won't / can't without enumerating
# them. Straight and curly apostrophes both.
_NEG_JUST = r"(?:\bnot|n['’]t)\s+(?:just|only|merely|simply)\b"

# The Y clause of the swap, reached across a comma or a single full stop. It is not
# always a copula — "it doesn't just park you, it GETS you there" is the same move — so
# this takes a pronoun subject and lets any verb follow. The punctuation carries the
# precision: "It's not just about money." has no Y clause and stays clean, and so does
# "Do not just take my word for it."
_XY_TAIL = r"[^!?]{0,80}?[,.]\s*(?:it|this|that|they|we|you|he|she|i)\b"

PHRASES = [
    # constructions, not words — these are the loudest tells
    # The contracted and uncontracted forms both matter: formal register is not an
    # adversarial rewrite, it is the default thing a model emits.
    (_NEG_JUST + r"[^.!?]{0,80}\bbut\b", "the 'not just X, but Y' construction"),
    (_NEG_JUST + _XY_TAIL, "the 'not just X, it's Y' construction"),
    (r"\bwhether you(?:'?re| are)\b[^.!?]{0,40}\bor\b", "the 'whether you're X or Y' opener"),
    (r"\bmore than just\b",                        "'more than just'"),
    (r"\b(that|this)(?:'?s| is) where\b[^.!?]{0,30}\bcomes? in\b", "'that's where X comes in'"),
    (r"\bsay goodbye to\b",                        "'say goodbye to'"),
    (r"\bimagine (a|an|the)\b",                    "the 'imagine a…' opener"),
    (r"\bin conclusion\b|\bto sum up\b",           "essay-summary phrasing"),
    (r"\bwhen it comes to\b",                      "'when it comes to' filler"),
    (r"\bat the end of the day\b",                 "'at the end of the day'"),
    (r"\bthe key is\b|\bthe truth is\b",           "throat-clearing opener"),
    (r"\bhelps? you to\b|\bcan help you\b",        "hedged benefit ('helps you to…')"),
    (r"\bmay potentially\b|\bcould potentially\b|\bmight possibly\b", "stacked hedging"),
    (r"\bvery unique\b|\bquite literally\b",       "intensifier padding"),
    # Openers and self-answering questions. Cheap literals, near-zero false
    # positives, and they cover the register a pure vocabulary list cannot see.
    (r"\bhere'?s the thing\b|\blet'?s break (it|this) down\b|\bthe best part\b",
                                                   "throat-clearing opener"),
    (r"\bready to get started\b|\blet'?s get started\b", "boilerplate CTA"),
    (r"\bthe (result|answer|catch|kicker|upshot)\?\s", "self-answering question"),
]

# Invented social proof. Deliberately broad: this is the one mistake with no
# route back, so recall matters more than precision. If your number is real and
# you can evidence it, pass --allow-proof and the rule drops to advisory.
# Hyphenated compound modifiers. One is ordinary English: "a 25-year warranty".
# Four in a sentence is a model reaching for authority it has not earned, and the
# giveaway is that they stack in front of one noun: "our industry-leading,
# context-aware, best-in-class, AI-powered platform". The floor is high on purpose.
# Real trade copy runs one to three per hundred words, and stacked slop runs sixty.
COMPOUND = re.compile(r'\b[a-z]{2,}-[a-z]{2,}(?:-[a-z]{2,})*\b', re.I)
COMPOUND_FLOOR = 4

PROOF = re.compile(
    # Digits, thousands separators and a decimal point, but never a trailing
    # full stop. Absorbing it let "Don't Make Me Think, 2000. The reader…" read
    # as a proof claim, because the year swallowed the sentence break and then
    # reached across it for a noun. A number and its noun live in one sentence.
    r"([\d][\d,]*(?:\.\d+)?)\s*\+?\s*"
    r"((?:happy|early|active|satisfied|verified|trusted|delighted)\s+)?"
    r"(?:\w+\s+){0,1}"
    r"(users?|customers?|learners?|students?|teams?|members?|companies|businesses"
    r"|homeowners?|subscribers?|clients?|patients?|readers?|sites?|projects?)"
    # Closed with a word boundary, like `_root_pattern`. Without it `sites?`
    # matched inside "sitemaps", `teams?` inside "teamsters" and `projects?`
    # inside "projectors", and "12 sitemaps" scored as invented social proof.
    r"(?!\w)",
    re.I)


MAX_SCORE = 6
TRICOLON = (r'\b(\w{4,}),\s+(\w{4,}),\s+and\s+(\w{4,})\b',
            r'\b(\w{4,}),\s+(\w{4,})\s+and\s+((?:\w+\s+){1,2}\w+)\s*[.!?,;:]')


def audit(text, locate=None, boundaries=(), lang='en', context='general', *, event=None, allow=(), avoid=()):
    locale = lang
    lang = base(locale)
    hits = {key: [] for key in GROUPS}

    def mark(group, pos, label, quote, tip=''):
        if event:
            event(group, pos, label, quote, tip)
        if locate:
            locate(pos, label)

    def suggest(pos, word, tip):
        hits['advice'].append((word, tip))
        mark('advice', pos, word + ' (advisory)', word, tip)

    def count_pattern(group, label, pattern, custom=False):
        counts = Counter()
        for match in re.finditer(pattern, text, re.I):
            word = match[0]
            if group == 'vocab' and word.casefold() in allow:
                suggest(match.start(), word, allow[word.casefold()])
                continue
            if not custom and softened(context, lang, word):
                suggest(match.start(), word, TIPS.get(lang, {}).get(group, 'Check the literal meaning in context.'))
                continue
            if lang != 'en':
                display = word if group == 'vocab' else f'{word} — {label}'
            else:
                display = label
            counts[display] += 1
            mark(group, match.start(), display, word)
        hits[group].extend(counts.items())

    for word in avoid:
        count_pattern('vocab', word, rf'(?<!\w){re.escape(word)}(?!\w)', custom=True)
    for pos, word, tip in advice(text, locale, lang):
        suggest(pos, word, tip)
    if context == 'marketing':
        pattern, label = MARKETING[lang]
        count_pattern('phrases', label, pattern)

    # English is the default and its catalogue is untouched, so a run with
    # no --lang scores exactly what it scored before French and Spanish
    # existed. The other two catalogues live in language_rules.py.
    if lang == 'en':
        for word in VOCAB:
            count_pattern('vocab', word, _root_pattern(word))
        for word in VOCAB_EXACT:
            count_pattern('vocab', word, rf"(?<!\w){re.escape(word)}(?!\w)")
        for pattern, label in PHRASES:
            count_pattern('phrases', label, pattern)
    else:
        rules = LANGUAGES[lang]
        for word in rules['vocab']:
            count_pattern('vocab', word, _i18n_root_pattern(word))
        for word in rules['vocab_exact']:
            count_pattern('vocab', word, rf"(?<!\w){re.escape(word)}(?!\w)")
        for pattern, label in rules['phrases']:
            count_pattern('phrases', label, pattern)

    # Em-dash density: two or more in one sentence reads as machine cadence.
    # Bounded to a 220-char window on purpose — UI strings (nav items, quiz options,
    # labels) carry no terminal punctuation, so a naive sentence split merges the
    # whole page into one "sentence" and this rule fires on every page. Ask me how
    # I know. A linter that cries wolf gets switched off.
    start = 0
    for sentence in re.split(r'(?<=[.!?])(\s+)', text):
        dash_reported = compounds_reported = False
        for offset in range(0, len(sentence), 220):
            window = sentence[offset:offset + 220]
            if not dash_reported and window.count('—') >= 2:
                label = 'two or more em-dashes in one sentence'
                hits['punctuation'].append((label, window[:70].strip()))
                mark('punctuation', start + offset + window.index('—'), label, '—')
                dash_reported = True
            compounds = list(COMPOUND.finditer(window))
            if not compounds_reported and len(compounds) >= COMPOUND_FLOOR:
                label = f'{len(compounds)} hyphenated compounds stacked in one sentence'
                hits['punctuation'].append((label, ', '.join(m[0] for m in compounds[:4])))
                mark('punctuation', start + offset + compounds[0].start(), label, compounds[0][0])
                compounds_reported = True
        start += len(sentence)

    # Floor of 3: two semicolons in a long technical page is a style, not a tell.
    if text.count(';') > max(3, len(text) // 1200):
        for m in re.finditer(';', text):
            mark('punctuation', m.start(), 'semicolon-heavy for web copy', ';')
        suffix = {'en': ' found', 'fr': '', 'es': ''}[lang]
        hits['punctuation'].append(('semicolon-heavy for web copy', str(text.count(';')) + suffix))

    # Tricolon: the rule-of-three reflex. Two shapes, deliberately narrow.
    #
    # With the Oxford comma, three single words: "faster, smarter, and better".
    # Without it, the third item must be a 2–3 word phrase that ends the clause:
    # "Trusted, reliable and built to last". That phrase requirement is what
    # separates a rhetorical flourish from a plain list of services —
    # "Inspection, repair and replacement for homes and commercial buildings"
    # is three real things a roofer does, its third item runs long, and
    # flagging it would be exactly the wolf-crying that gets a linter switched
    # off. Note the shape is what is judged, not the meaning: a three-word
    # closing item ("replacement for homes") does fire, by design.
    tricolon = TRICOLON if lang == 'en' else LANGUAGES[lang]['tricolon']
    for pat in tricolon:
        for m in re.finditer(pat, text):
            mark('rhythm', m.start(), 'rule-of-three list', m[0])
            hits['rhythm'].append(('rule-of-three list', m.group(0)[:60]))

    for m in (PROOF if lang == 'en' else LANGUAGES[lang]['proof']).finditer(text):
        mark('proof', m.start(), 'possible invented proof', m[0])
        hits['proof'].append(m.group(0).strip())

    def paired(pos, label):
        group = 'echo' if label.endswith(' (advisory)') else 'pairing'
        mark(group, pos, label, text[pos:pos+75])

    hits['pairing'], hits['echo'] = clause_pairing(text, paired if locate or event else None, boundaries, lang)
    return hits


def report(hits, label='', allow_proof=False, lang='en'):
    advisory = {'advice', 'echo'}
    if allow_proof:
        advisory.add('proof')
    score = MAX_SCORE - sum(1 for key, items in hits.items() if items and key not in advisory)
    titles = dict(zip(GROUPS, TITLES[lang]))
    if label:
        print(f'── {label}')
    for k in ('proof', 'phrases', 'vocab', 'punctuation', 'rhythm', 'pairing', 'echo', 'advice'):
        if not hits[k]:
            continue
        print(f'  {titles[k]}:')
        for item in hits[k][:8]:
            print(f'    · {translate(item[0] if isinstance(item, tuple) else item, lang)}'
                  + (f'  ({item[1]})' if isinstance(item, tuple) and len(item) > 1 else ''))
        if len(hits[k]) > 8:
            extra = len(hits[k]) - 8
            print('    · ' + {'en': f'…and {extra} more', 'fr': f'…et {extra} autres', 'es': f'…y {extra} más'}[lang])
        if k in TIPS.get(lang, {}):
            print('    ' + TIPS[lang][k])

    print(f'\n  score {score}/{MAX_SCORE}', end='  ')
    statuses = {'en': ('CLEAN', 'needs a cleanse'), 'fr': ('AUCUN SIGNAL BLOQUANT', 'À REVOIR'),
                'es': ('SIN ALERTAS BLOQUEANTES', 'REVISAR')}
    print(statuses[lang][score != MAX_SCORE])
    return score


def main():
    from functools import partial
    from slopmonster.commands import FORMATS, review_cli
    from slopmonster.server import mcp_cli
    from slopmonster.rewrite import rewrite_cli
    from slopmonster.voice import voice_cli
    commands = {'rewrite': rewrite_cli, 'voice': voice_cli, 'mcp': mcp_cli, 'align': align_cli, 'compare': compare_cli, 'export': export_cli,
                'reader': reader_cli, 'seo': seo_cli, 'speech': speech_cli,
                'transcribe': transcribe_cli, 'rehearsal': rehearsal_cli, 'captions': captions_cli}
    for name in ('review', 'scan', 'diff', 'multilingual', 'edit'):
        commands[name] = partial(review_cli, name)
    if len(sys.argv) > 1 and sys.argv[1] in commands:
        return commands[sys.argv[1]](sys.argv[2:])
    parser = argparse.ArgumentParser(description="Score English, French or Spanish copy on six editing rules.",
                                     epilog=f"Other commands: {', '.join(sorted(commands))}. Use COMMAND --help for arguments.")
    parser.add_argument('--format', choices=FORMATS, default='text', help='structured score report')
    parser.add_argument('--version', action='version', version=f'SlopMonster {__version__}')
    parser.add_argument('input', nargs='*', metavar='INPUT', help='UTF-8 file, - for plain stdin, or words with --text')
    parser.add_argument('--text', action='store_true', help='score the input as literal text')
    parser.add_argument('--markdown', action='store_true', help='extract Markdown prose (automatic for .md files)')
    parser.add_argument('--view', metavar='ID', help='score one HTML element by ID')
    parser.add_argument('--allow-proof', action='store_true', help='report number claims without deducting a point')
    add_language(parser)
    parser.add_argument('--context', choices=CONTEXTS, default='general',
                        help='adapt style checks to the purpose of the draft')
    parser.add_argument('--lines', action='store_true', help='show the source lines containing findings')
    args = parser.parse_intermixed_args()
    if not args.input or (not args.text and len(args.input) != 1):
        parser.error('supply one file, - for stdin, or --text followed by copy')

    path = args.input[0]
    suffix = Path(path).suffix.lower() if not args.text else ''
    markdown = args.markdown or suffix == '.md'
    plain = args.text or path == '-' or suffix == '.txt'
    if args.view is not None and (plain or markdown):
        parser.error('--view requires an HTML file')
    from slopmonster.review import extract, review
    kind = 'draft.md' if markdown else 'draft.txt' if plain else 'draft.html'
    label = '<text>' if args.text else ('<stdin>' if path == '-' else path)
    try:
        if args.text:
            source = ' '.join(args.input)
        elif path == '-':
            source = sys.stdin.buffer.read().decode('utf-8')
        else:
            source = Path(path).read_text(encoding='utf-8')
        if args.format != 'text':
            from slopmonster.reports import render
            row = review(source, kind, args.lang, args.context, view=args.view, allow_proof=args.allow_proof,
                         document=False)
            row['path'] = label
            render([row], args.format)
            return int(row['review'])
        if args.lang != 'en':
            source = nfc(source)
        text, line_at, boundaries = extract(source, kind, args.view)
    except OSError as error:
        parser.exit(2, f'deslop: cannot read {path}: {error.strerror}\n')
    except ValueError as error:
        parser.exit(2, f'deslop: {error}\n')

    locale = resolve(args.lang, text)
    lang = base(locale)
    unit = {'en': 'words of visible copy', 'fr': 'mots visibles', 'es': 'palabras visibles'}[lang]
    print(f'{len(text.split())} {unit}\n')
    findings = {}
    def locate(pos, label):
        findings.setdefault(line_at(pos), set()).add(translate(label, lang))

    hits = audit(text, locate if args.lines else None, boundaries, locale, args.context)
    if findings:
        lines = source.splitlines()
        for number in sorted(findings):
            print(f"{label}:{number} [{', '.join(sorted(findings[number]))}] {lines[number - 1].strip()}")
    return 0 if report(hits, allow_proof=args.allow_proof, lang=lang) == MAX_SCORE else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    sys.exit(main())
