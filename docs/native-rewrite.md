# Write a native edition

Start with the argument. Each writer gets a brief and writes directly for the requested readers. A separate reviewer checks the finished edition against the original. English, French or Spanish can be the source. You can also ask for a new edition in the original language.

## Try a technical instruction

From the source checkout, use Python 3.11 or newer and an authenticated Codex CLI. The example uses a [deployment instruction](../examples/deployment.md) and a [project glossary](../examples/technical-terms.toml).

```bash
python3 tools/deslop.py rewrite examples/deployment.md --to en,fr,es \
  --context technical --audience "release engineers" \
  --glossary examples/technical-terms.toml --output-dir deployment.rewrites
```

This command sends the source, selected terminology and any supplied voice profile to Codex. Use only material you can share with that service. It never publishes an edition. The output folder must be new.

| Edition | Example of the deployment instruction |
| --- | --- |
| Original | Deploy the application to staging before rolling it out to production. |
| French | Déployez l’application d’abord en préproduction, puis seulement en production. |
| Spanish | Despliega la aplicación primero en preproducción y solo después en producción. |

The French and Spanish examples came from a live run. Both keep deployment as the action. Asking the reader to test the application instead would change the job. The full example also requires the writer to preserve `API_URL`.

## Start with a Spanish original

```bash
python3 tools/deslop.py rewrite manual.md --lang es-MX --to fr-CA,en \
  --audience "administrateurs système" --context technical \
  --keep "Cloud Run" --attempts 2
```

The brief records the purpose, audience and voice. Each claim needs an exact quotation from the original. Writers receive the meanings and protected material. The original passages stay with the reviewer. Each edition has its own draft history. A French writer working from a Spanish brief never sees the English edition.

## Keep the local way of writing time

| French | English | What it tells the reader |
| --- | --- | --- |
| RDV à 18h | Appointment at 6:00 pm | The start time is fixed. |
| RDV dans 2h | Appointment in two hours | Two hours remain until the appointment. |
| Le rendez-vous dure deux heures. | The appointment lasts two hours. | The visit takes two hours. |

French schedules can use `18h` and `21h20`. A US announcement can say `6 pm` and `9:20 pm`. The comparison recognizes these as the same clock times. It accepts spaces around the French `h`, including narrow nonbreaking spaces. In a phrase such as `pendant 18h`, the number describes a duration. The tool uses nearby words to distinguish the two for hours and minutes. A relative appointment stays relative even if the current time is known. Check ambiguous cases yourself. It does not convert time zones.

## Choose terms and voice

Use one `[[term]]` table per concept in a UTF-8 TOML glossary. Give each term at least two locale keys. Supply the original spelling and all desired target forms. Define a shared base form and override it for a region when needed.

```toml
keep = ["PostgreSQL", "GitHub Actions"]

[[term]]
en = "email"
fr = "e-mail"
fr-CA = "courriel"
es = "correo electrónico"
```

Matching uses case-sensitive whole terms in visible prose. A regional entry takes priority over its base language. Each matching term needs a target entry and the requested spelling must appear in the draft. A missing mapping or conflicting rule stops the run. Use `keep` for literals that should retain their spelling and occurrence count. Put commands in code formatting. Common identifiers and selected technical names are recognized automatically. Use `--keep` for other product names.

To give the French writer an approved local sample, create a [voice profile](editorial-review.md#learn-your-voice-locally) first. Use a distinct profile for each locale.

```bash
python3 tools/deslop.py voice learn approved-fr --lang fr-CA --profile style.json
python3 tools/deslop.py rewrite guide.md --to fr-CA --profile fr-CA=style.json
```

The writer receives the profile's measurements and recurring phrases along with its vocabulary and exclusions. A listed exclusion requires revision. Other voice measurements are advisory and appear in the report.

## Command options

| Input | Meaning |
| --- | --- |
| `INPUT` | UTF-8 Markdown (`.md` or `.markdown`) or plain text (`.txt` or no suffix). Use `-` for plain stdin with the output stem `stdin`. |
| `--to` | Required comma-separated targets. Use distinct codes from `en`, `fr`, `fr-FR`, `fr-CA`, `es`, `es-ES`, `es-419` and `es-MX`. |
| `--lang` | Source locale or `auto`. The brief identifies the base language. An unsupported or conflicting result stops the run. |
| `--context` | [Writing context](languages.md#choose-a-context). The default is `general`. |
| `--audience` | Specify the readers. Otherwise the writer uses the audience identified in the brief. |
| `--config` | Project settings file. The default is `.slopmonster.toml` in the current directory when present. Explicit language and context options override it. Vocabulary rules apply to every edition. |
| `--glossary` | TOML file of fixed terms and preferred local equivalents. |
| `--keep TERM` | Preserve a literal term. Repeat for additional terms. |
| `--profile LOCALE=FILE` | Optional matching voice profile. Repeat for different targets. |
| `--attempts` | One to three drafts per target. The default is two. |
| `--output-dir` | New directory under an existing parent. Defaults to `STEM.rewrites` next to the input. |

## Read the results

For `guide.md`, the French file is `guide.fr.md` when it passes. A draft with unresolved findings is saved as `guide.fr.review.md`. The source stays untouched. Keep `report.json` private because it contains original quotations and review evidence. It records each score, the reasons for retries and the final coverage of claims.

Each edition must score 6/6 in its own locale. Code blocks, inline code, direct quotes, link targets and placeholders have separate checks. Changes to recognized quantities, dates, clock times or units require revision. A selected technical action such as testing cannot replace deployment. A change in the wording of a condition or the order of comparable facts requires the reviewer to quote both passages and explain the relationship. The reviewer also checks for missed ideas, new claims and awkward phrasing.

Each invocation uses one Codex call for the brief, one per draft and one per draft that reaches independent verification. A fresh call isolates each role. They may use the same underlying model. The `TIMEOUT` environment variable sets a positive whole number of seconds per call, default 180. No files are saved until all model calls finish.

Exit 0 means every edition passed the automated checks. Exit 1 means at least one draft needs review. Exit 2 indicates invalid input, an invalid reply or a failed operation. A timeout exits 124. A missing Codex CLI exits 127.

Review technical meaning before publication. The selected patterns do not parse every command or identify every action. A quotation confirms that words occur in the text. It cannot prove the interpretation. A reviewer can also miss a mistake.

[Command reference](commands.md) · [Check existing editions](editorial-review.md#compare-three-editions)
