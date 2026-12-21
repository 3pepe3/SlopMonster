#!/usr/bin/env python3
"""Generate or check the Studio JavaScript catalogue from SlopMonster rules."""
import argparse
import json
from pathlib import Path
import re
import sys
import deslop
from slopmonster import clause_pairing as clauses
from slopmonster.language_rules import LANGUAGES, root_pattern
from slopmonster.feedback import ADVICE


def javascript_pattern(pattern):
    word = r"[\p{L}\p{N}_]"
    # Python and JavaScript give \w and \b different Unicode coverage.
    # Expand the boundaries before compiling the catalogue with the JS u flag.
    boundary = rf"(?:(?<!{word})(?={word})|(?<={word})(?!{word}))"
    pattern = (pattern.replace(r"[^\W\d_]", r"\p{L}")
               .replace(r"[\w-]", r"[\p{L}\p{N}_-]")
               .replace(r"[\w'-]", r"[\p{L}\p{N}_'-]"))
    substitutions = {r"\w": word, r"\b": boundary, r"\d": r"\p{Nd}", r"\ ": " ", r"\-": "-"}
    return re.sub(r"\\[wbd -]", lambda match: substitutions[match[0]], pattern)


def pairing(lang):
    english = lang == 'en'
    splice, subordinator, subject = (
        (re.compile(r',\s+and\s+'), clauses.SPLICE_SUBORDINATOR, clauses.SPLICE_SUBJECT)
        if english else clauses._SPLICE_I18N[lang])
    patterns = {
        "word": clauses._WORD if english else clauses._WORD_I18N,
        "call": clauses.CALL if english else clauses._CALL_I18N[lang],
        "ordinalOpen": clauses.ORDINAL_OPEN if english else clauses._ORDINAL_OPEN_I18N[lang],
        "countOpen": clauses.COUNT_OPEN if english else clauses._COUNT_OPEN_I18N[lang],
        "chiasmus": clauses.CHIASMUS if english else clauses._CHIASMUS_I18N[lang],
        "splice": splice, "subordinator": subordinator, "subject": subject,
    }
    return {
        "abbreviations": sorted(clauses._ABBREVIATIONS[lang]),
        "stopWords": sorted(clauses.PAIRING_STOP if english else clauses._PAIRING_STOP_I18N[lang]),
        "adverbs": sorted(clauses.CALL_ADVERB if english else clauses._CALL_ADVERB_I18N[lang]),
        "ordinalVerbs": sorted(clauses.ORDINAL_VERB if english else clauses._ORDINAL_VERB_I18N[lang]),
        "counts": clauses.COUNTS if english else clauses._COUNTS_I18N[lang],
        "ordinals": ({word: n for n, word in enumerate(clauses.ORDINALS, 1)} if english
                     else clauses._ORDINAL_VALUE_I18N[lang]),
        "advisoryCap": clauses.ADVISORY_CAP,
        **{key: javascript_pattern(value.pattern) for key, value in patterns.items()},
    }


def catalogue(lang):
    if lang == 'en':
        rules = dict(vocab=deslop.VOCAB, vocab_exact=deslop.VOCAB_EXACT, phrases=deslop.PHRASES,
                     proof=deslop.PROOF, tricolon=deslop.TRICOLON)
        stem = deslop._root_pattern
    else:
        rules = LANGUAGES[lang]
        stem = root_pattern
    vocabulary = [(word, stem(word)) for word in rules["vocab"]]
    vocabulary += [(word, rf"(?<!\w){re.escape(word)}(?!\w)") for word in rules["vocab_exact"]]
    number, proof_tail = re.match(r"^\((.+?)\)(\\s\*.*)$", rules["proof"].pattern).groups()
    return {
        "vocab": [[label, javascript_pattern(pattern)] for label, pattern in vocabulary],
        "phrases": [[label, javascript_pattern(pattern)] for pattern, label in rules["phrases"]],
        "advice": [[label, javascript_pattern(pattern)] for pattern, label in ADVICE.get(lang, [])],
        "rhythm": [javascript_pattern(pattern) for pattern in rules["tricolon"]],
        "proofNumber": javascript_pattern(number),
        "proofTail": javascript_pattern(proof_tail),
        "pairing": pairing(lang),
    }



def catalogue_data():
    return {
        "compound": javascript_pattern(deslop.COMPOUND.pattern),
        "compoundFloor": deslop.COMPOUND_FLOOR,
        "maxScore": deslop.MAX_SCORE,
        "languages": {lang: catalogue(lang) for lang in ("en", "fr", "es")},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="compare an existing generated module, ignoring the licence header")
    args = parser.parse_args()
    data = catalogue_data()
    prefix = "export const writingRules = "
    if args.check:
        try:
            body = args.check.read_text(encoding="utf-8").partition(prefix)[2].strip().removesuffix(";")
            if json.loads(body) != data:
                parser.exit(1, "The JavaScript catalogue differs from the Python rules.\n")
        except (ValueError, OSError) as exc:
            parser.exit(2, f"Cannot read catalogue: {exc}\n")
        return
    license_text = (Path(__file__).resolve().parents[1] / "LICENSE").read_text(encoding="utf-8").rstrip()
    print(f"/*!\nSlopMonster {deslop.__version__}\n{license_text}\n*/")
    print(prefix + json.dumps(data, ensure_ascii=False, indent=4) + ";")


if __name__ == "__main__":
    main()
