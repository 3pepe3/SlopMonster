# Review a draft before sending it

Run these commands from the [v0.4.0 package](releases.md#download-a-copy) or a checkout with Python 3.11 or newer. The optional model pass sends your text to Codex. The other review commands work offline.

## Check what changed

```bash
printf '%s\n' 'Ana pays Luis €500 on Friday.' > original.txt
printf '%s\n' 'Luis pays Ana €500 on Friday.' > revision.txt
python3 tools/deslop.py review revision.txt --source original.txt
python3 tools/deslop.py review revision.txt --source original.txt --format html > review.html
```

Both drafts score 6/6. The review exits 1 because the payer changed. The offline HTML report shows both sides of each changed passage. Its content can be sensitive. Keep it outside a public site.

The same-language `compare` and `review --source` checks track selected written numbers, changes in obligations and named participants in common payment and approval sentences. Common number words through 99 are covered. Articles such as French `un` and Spanish `una` count only before a recognized unit. Larger written numbers, pronouns and complex clauses need a human check. Opposing terms on otherwise identical subjects can trigger review within a single draft.

Use `review FILE` for line advice. The document pass looks for repeated openings, similar sentence lengths, uniform paragraphs, recurring points and a closing sentence that repeats an earlier one. It also checks selected appeals to authority, vague anecdotes, unnecessary preambles and dense Markdown emphasis. These cues leave the style score alone. They can occur in good copy. Read the sentence before deciding.

Each finding gives a reason and a next step. A literal suggestion edits the current line. A related source excerpt shares vocabulary and comes with its line number. Check its meaning yourself. Confidence labels describe the method, with no numerical probability.

For model alternatives, add `--suggest` to `review`. This explicitly sends the draft and optional source to an authenticated Codex CLI in groups of up to twelve findings per call. Each alternative needs a verbatim quotation from the supplied source, or from the draft when no source was given. Missing support should produce a question. The tool rejects an invented quote or a change to a tracked fact. It rejects attempts to settle proof requests and conflicting terms by rewriting them. Inspect the evidence even after validation. The editor never applies model output. Each call uses the reader's `TIMEOUT` setting and exits 124 on timeout. A missing CLI or invalid reply exits 2.

## Compare three editions

To create editions from one source, use [native rewrite](native-rewrite.md). The following commands check existing files.

```bash
python3 tools/deslop.py multilingual examples/gate-sample.txt examples/gate-sample.fr.txt examples/gate-sample.es.txt
python3 tools/deslop.py multilingual en.md fr.md es.md --fr fr-CA --es es-MX --context blog --format json
```

Supply English first, French second and Spanish third. Use `--fr fr|fr-FR|fr-CA` and `--es es|es-419|es-ES|es-MX` for regional advice. The command compares the French and Spanish editions with English. It checks ordered lists of quantities, units, dates, terms, named roles, links and placeholders. It recognizes common equivalents such as `Friday`, `vendredi` and `viernes`. A reordered list or localized URL can warrant review even when the wording is right. Inspect decimal separators, exceptions and which amount belongs to which item. A matching list cannot establish that the editions mean the same thing.

## Learn your voice locally

```bash
python3 tools/deslop.py voice learn ./approved --lang es --avoid "sin duda" --profile ./private.json
python3 tools/deslop.py voice check article.md --lang es --profile ./private.json
```

Use a folder of approved writing in one language, or a single file. Give both commands the same explicit locale. The default is English. Without `--profile`, the file is `.slopmonster-voice-LOCALE.json` in the current directory. Learning creates a new file with private permissions and refuses to replace an existing one. Repeat `--avoid` when learning to record your own exclusions. Keep profiles private. Repeated words and three-word phrases may identify people or subjects.

The JSON check compares average sentence length, its variation, paragraph length and rates of questions, direct address, first person, formal address and humor cues. A joke marker is a weak clue. The report lists familiar expressions and flags avoided terms. It marks samples below five sentences as short. A change must exceed half of the baseline and an absolute floor. The floors are four words for average length, three words for variation, one sentence per paragraph and 0.3 for rates. Exit 1 means a measurement or avoided expression needs attention. Use this as a prompt to read aloud. It cannot identify an author.

## Review and edit in the terminal

```bash
python3 tools/deslop.py edit draft.md --output revised.md --lang en
```

Work one line at a time. Type `a` to accept the first available literal edit, `r` to leave the line unchanged, `e` to enter your own line or `u` to undo a decision. Type `s` to save to a new file or `q` to leave without saving. The editor checks the result against the starting draft and requires `SAVE` if tracked facts changed. It reports remaining issues on save. Recheck a line after accepting one of several suggestions. No automatic substitutions are offered for HTML.

## Project settings and batch checks

```toml
lang = "fr-CA"
context = "technical"
avoid = ["solution miracle"]

[allow]
"robuste" = "Nom de la méthode statistique dans le manuel"
```

The commands `rewrite`, `review`, `scan`, `diff`, `edit` and `multilingual` read `.slopmonster.toml` from the current directory. Use `--config PATH` for another file. Explicit `--lang` and `--context` take priority. For `rewrite`, language means the source. The `multilingual` command uses fixed language positions. See the [locale and context list](languages.md). Use literal terms in `avoid` to flag vocabulary. An exact case-insensitive match in `allow` needs a reason and makes a vocabulary hit advisory. Proof claims remain subject to review. The original scorer and MCP tools ignore project settings.

```bash
python3 tools/deslop.py scan ./articles --lang auto --format json
python3 tools/deslop.py diff --base HEAD --format sarif > changes.sarif
python3 tools/deslop.py --format json --text "Please send the file."
```

Folder scans and voice learning look for UTF-8 Markdown, text and HTML files with suffixes `.md`, `.markdown`, `.txt`, `.htm` or `.html`. Recursive scans skip hidden paths, file symlinks and `node_modules`. The diff command runs at the repository root and checks added or modified lines in tracked files against `--base` (default `HEAD`). Stage new files first. It reads the whole current file for context. A deletion alone has no new lines. Use `compare` to check removed commitments.

Choose `--format text|json|sarif|github|html` for the scorer or for `review`, `scan`, `diff` and `multilingual`. The scorer retains its original plain output by default. JSON returns a list of documents with the selected language, scope and six-point score. Each document lists its findings and review status. SARIF 2.1.0 uses one location per finding. GitHub output emits workflow annotations. HTML is self-contained. In review and multilingual commands one file may be `-` for stdin. Review reads unknown suffixes as plain text.

Exit 0 means no blocking finding. Exit 1 asks for review after a scored finding, a tracked change or a conflict. Exit 2 covers invalid inputs. A clean style score can accompany exit 1.

## Annotate a pull request

Use the [composite action](../action.yml) from a trusted checkout. For a fixed revision, replace `v0.4.0` with the full commit ID for that tag. The base must be available locally. Use read-only repository permissions and a pull request event.

```yaml
permissions:
  contents: read
steps:
  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
    with:
      fetch-depth: 0
      persist-credentials: false
  - uses: 3pepe3/SlopMonster@v0.4.0
    with:
      base: ${{ github.event.pull_request.base.sha }}
      lang: auto
```

The required input is `base`. Omit `lang` to use project settings. The action runs the diff command on Python 3.11. An annotation is attached to a file and line. No GitHub token is required by the checker.

## Connect a local MCP client

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-mcp.txt
.venv/bin/python tools/deslop.py mcp
```

Version 0.4.0 uses the MCP Python SDK 2.x. When upgrading an existing environment, reinstall [the requirements](../requirements-mcp.txt) before launching the server. Configure the client to launch the virtual environment's Python with the absolute path to `tools/deslop.py` and the argument `mcp`. The server uses stdio. It accepts pasted content only. The tools are `score(text, lang="en", context="general", markdown=false)`, `compare(original, edited, lang="en")` and `editions(english, french, spanish)`. Comparison requires an explicit language or the default English. No tool takes a local path. To verify the session run `.venv/bin/python tests/test_mcp.py`.

## Keep Studio rules aligned

```bash
python3 tools/export_rules.py > writing-rules.mjs
python3 tools/export_rules.py --check writing-rules.mjs
```

If your sync script reads Python source expressions directly, switch it to the exported data. Version 0.4.0 stores the English three-part list pattern in a named constant.

The [exporter](../tools/export_rules.py) builds the JavaScript data module from Python's scoring rules. The check compares the exported data with an existing module and ignores its licence header. Exit 1 indicates drift and 2 means the file could not be read. Run the consumer's behavioral tests too. Equal data alone cannot check a JavaScript implementation.

[Benchmark results and review format](benchmark.md) · [Full command reference](commands.md)
