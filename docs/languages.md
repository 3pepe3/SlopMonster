# Review the same draft in three languages

[Quick start](../README.md) · [Command reference](commands.md) · [Worked examples](workflows.md)

Run these commands from the extracted source directory. The three roofing samples describe the same work. Each should score **6/6** and exit 0.

```bash
python3 tools/deslop.py examples/gate-sample.txt
python3 tools/deslop.py --lang fr examples/gate-sample.fr.txt
python3 tools/deslop.py --lang es examples/gate-sample.es.txt
```

Choose the language explicitly for short copy and CI. With `--lang auto`, the tool prints the selected language, common-word counts and reason to stderr. A tie or no evidence selects English. For example, “La solución ideal.” has a tie because both French and Spanish use “la”. The Spanish catalogue catches the phrase with `--lang es`. Split a mixed document into sections if both languages need a score. Automatic selection chooses one language for the entire input and never guesses a region.

## Write for a new audience

Use [native rewrite](native-rewrite.md) to compose each edition from the same claims. Any supported language can be the source. Use [multilingual review](editorial-review.md#compare-three-editions) when all three editions already exist.

## Keep the meaning when improving the score

The scorer shows a finding in context with `--lines`. The table gives possible edits for three versions of the same request. Each original scores 5/6 in the general context and each edit scores 6/6.

| Language | Original | Possible edit |
| --- | --- | --- |
| English | `To streamline the review, send the form by Friday.` | `Send the form by Friday so we can review it.` |
| Français | `Pour optimiser la relecture, envoyez le formulaire au plus tard vendredi.` | `Envoyez le formulaire au plus tard vendredi pour que nous puissions le relire.` |
| Español | `Para optimizar la revisión, envía el formulario a más tardar el viernes.` | `Envía el formulario a más tardar el viernes para que podamos revisarlo.` |

Choose the edit only if the reason for the request still makes sense. Keep names, currencies, conditions, numbers and links. Preserve the writer’s choice of tu or vous, and tú, vos, usted, vosotros or ustedes. Some advice is optional. “Ce bouton vous permet de télécharger le reçu” and “Este botón te permite descargar el recibo” describe a concrete action. Each keeps all six points.

Use the same language for both passes. A change to a weekday can leave both drafts at 6/6. The following comparison exits 1 and prints both lines.

```bash
work=$(mktemp -d)
printf '%s\n' 'Entrega el viernes.' > "$work/antes.txt"
printf '%s\n' 'Entrega el lunes.' > "$work/despues.txt"
python3 tools/deslop.py compare --lang es "$work/antes.txt" "$work/despues.txt"
```

## Compare schedules

A French event starting at `21h20` starts at `9:20 pm` on a 12-hour clock. The comparison also recognizes `18h` as `6 pm`. Use `--lang fr` for French originals in `compare`. In `RDV à 18h`, the appointment starts at 6 pm. In `RDV dans 2h`, it starts in two hours. [More schedule examples](native-rewrite.md#keep-the-local-way-of-writing-time)

## Choose a context

The default is `general`. The other choices change specific style rules. None of them excuses an unverified claim.

| Value of `--context` | What changes |
| --- | --- |
| `general` | Use the standard catalogue for the chosen language. |
| `marketing` | Flag vague calls to action such as “cliquez ici” or “haz clic aquí”. |
| `email` | Treat offers of help such as “vous aide à” and “te ayuda a” as advice. |
| `cv` | Treat selected work verbs as advice, including “optimisé” and “optimizar”. Check the candidate’s role separately. |
| `technical` | Allow literal uses of selected terms, such as a screen access instruction, with a reminder to check the meaning. |
| `blog` | Treat conventional closing phrases such as “en conclusion” and “en resumen” as advice. |

Use `fr-FR` or `fr-CA` for selected French wording suggestions. Use `es-ES`, `es-419` or `es-MX` for Spain, Latin America or Mexico. Regional suggestions are optional and share the base language’s score. For instance, a Mexican reader may prefer “computadora” to “ordenador”. These are limited vocabulary checks. Keep local terms if they suit the audience.

## Check a job application or article

```bash
python3 tools/deslop.py --lang fr-CA --context cv --lines cv.md
python3 tools/deslop.py align --lang fr offre.txt cv.md --keyword 'gestion de projet'
python3 tools/deslop.py --lang es-MX --context blog --lines articulo.md
python3 tools/deslop.py seo --lang es articulo.md --keyword 'reparación de techos'
```

Use the draft’s own words as evidence. A literal match cannot establish experience or predict a search position. For a PDF or DOCX, extract the text first with [the export command](commands.md#extract-a-résumé).

## Measure false positives and misses

Run `python3 tests/test_parity.py` to check the [aligned examples](../tests/parity.tsv). Each row has a context, an expected set of scored groups and three equivalent drafts. The runner reports unexpected and missing groups separately for each context and locale. It also checks that clean equivalents retain all six points. Advisory suggestions can differ.

These are authored regression examples. Independent native-speaker review is pending. To add reviewed examples, use permission-cleared, anonymized text. Ask a reader familiar with the region to check the wording and intended meaning before seeing the score. Record the review date, region and any disputed interpretation in the change description. Pair a real finding with a literal example that should stay clean. Update the tab-separated file with `clean` or comma-separated group names from `vocab`, `phrases`, `punctuation`, `rhythm`, `proof` and `pairing`. Keep a separate evaluation sample for estimating real-world error rates.

[Language catalogues](../tools/slopmonster/language_rules.py) · [Context and regional advice](../tools/slopmonster/feedback.py) · [Comparison rules](../tools/slopmonster/fidelity.py)
