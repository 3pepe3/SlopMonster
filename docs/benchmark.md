# What the benchmark measures

Run `python3 tools/benchmark.py` from the source checkout. The [runner](../tools/benchmark.py) writes a JSON report to stdout. Exit 0 means the expected groups and change labels matched. Exit 1 means a mismatch. Invalid data exits 2.

## Generated regression results

The generator combines 20 writing templates with ten names and five quantity choices. Each case has an edition in each of the three languages. It checks the original style groups and compares the original with a revision. The same template can appear many times. These counts describe the generated examples only.

| Language | Clean | With style findings | False alarms | Missed groups | Meaning changes | Missed changes | False change alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 500 | 500 | 0 | 0 | 550 | 0 | 0 |
| French | 500 | 500 | 0 | 0 | 550 | 0 | 0 |
| Spanish | 500 | 500 | 0 | 0 | 550 | 0 | 0 |

All 1,000 aligned sets agreed on the triggered style groups and whether a change was detected. The 450 control revisions per language change punctuation. The separate [regional suite](../tests/parity.tsv) exercises all supported locale settings. Neither set estimates error rates on unfamiliar writing.

## Independent evaluation

**Pending.** The target is 3,000 independently reviewed examples. Collect permission-cleared human and model drafts across regions. Include creative prose, technical instructions, literal terms that can look promotional and misleading revisions. Keep this material separate from the templates and training examples. Do not send private drafts to a reviewer without permission.

Have a second person familiar with the region label the copy before seeing the tool's output. Record disputes and resolve them before scoring. Each JSONL row uses this shape. Supply three rows for each pair ID, one per base language. Fields below are illustrative.

```json
{"pair":"roof-1","lang":"en","context":"general","text":"Six nails.","edited":"Seven nails.","groups":[],"changed":true,"author":"writer-id","reviewer":"reader-id","reviewed_on":"2026-01-15","region":"US","permission":"consent-record-id"}
```

Use a supported explicit locale and context. List expected scored groups in `groups` using `vocab`, `phrases`, `punctuation`, `rhythm`, `proof` or `pairing`. The `changed` label records whether the revision changed a fact or commitment. A false positive is a clean example with a scored group. A miss is a flagged example missing any expected group. Extra groups are counted separately. The change rates use the number of changed or unchanged examples as appropriate. A missing denominator gives a null rate.

Run `python3 tools/benchmark.py --reviewed private.jsonl`. The runner checks metadata and duplicate pairs. A name or permission reference alone cannot verify human independence or consent. Report the sample source and size alongside the results. Record differences across aligned translations even when reviewers agree that a local exception is justified.

[Review guide](editorial-review.md) · [Verification commands](commands.md#verification)
