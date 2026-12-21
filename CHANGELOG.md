# Release notes

## 0.4.0 · 2026-12-22

- [Write native editions](docs/native-rewrite.md) directly from a shared brief with a technical glossary and optional voice profiles. Review each edition against the original and set aside unresolved drafts.
- Compare clock times across languages. Keep a fixed appointment such as `RDV à 18h` distinct from a wait such as `RDV dans 2h`. [Schedule examples](docs/native-rewrite.md#keep-the-local-way-of-writing-time)
- Check changes in named responsibilities and common written quantities. Compare three editions and look for contradictory terms without changing the six-point scale.
- Review document patterns and local voice profiles. Use audience questions or request evidence for suggested edits.
- Review Git changes or a folder of copy. Export structured findings and offline HTML. The [guide](docs/editorial-review.md) covers the terminal editor, MCP server and GitHub action.
- Check Studio rule data and run the [multilingual benchmark](docs/benchmark.md).
- Run the local server with the MCP 2.4 SDK. Verify Whisper audio decoding with PyAV 18.1.1 in CI. [Dependency maintenance](AGENTS.md#dependabot)

## 0.3.0 · 2026-12-21

- Score English, French and Spanish with six rule groups. English remains the default. Use `--lang auto` to see the language choice and evidence on stderr.
- Choose a writing context with `--context`. Regional French and Spanish suggestions are advisory. [Language guide](docs/languages.md)
- Use `--lang` with `compare`, `align` and `seo`. Check deadlines, forms of address and changes in responsibility. CV export recognizes additional headings.
- Run the three sample gates and the multilingual regression set from the [verification guide](docs/commands.md#verification).

## 0.2.0 · 2026-12-04

- Choose the Codex skill and optional Whisper models in the [terminal installer](docs/releases.md#interactive-setup). Audio setup accepts repeated `--model` options for scripted installs.

- Added an optional [Whisper setup script](tools/setup_whisper.py) that installs the CPU backend and downloads and verifies a selected English or multilingual model. Choose a language or enable automatic detection. [Setup guide](docs/spoken-scripts.md#transcribe-a-rehearsal-locally)

## 0.1.0 · 2026-12-03

This is the first tagged release of the fork. Run `python3 tools/deslop.py --version` to print the version from the checkout.

- Install the latest stable tag or choose a specific version. [Download, update and uninstall](docs/releases.md)
- The style score is now out of six. Update any report that parses the old denominator. The CLI still exits 0 for a clean draft, 1 for a scored finding and 2 for invalid input.
- The sixth rule flags repeated clause shapes. It keeps separate paragraphs and list items apart and reports the source line with `--lines`. Repeated words and clauses joined by a comma and `and` can produce advisory findings.
- Voiceover writers can review spoken lines before recording and replay differences between a script and a local transcript. Correct the timed words once to export regular SRT or karaoke ASS subtitles. [Recording guide](docs/spoken-scripts.md)
- The fork includes checks for keyword placement, job applications, email replies, blog posts and text recovered from PDF or Word files. See the [command reference](docs/commands.md) and [worked examples](docs/workflows.md).
- Run the scorer with `python3 tools/deslop.py` and the independent editor with `tools/cleanse.sh`. Shared Python modules live in `tools/slopmonster/`. Test scripts moved from `tools/test_*` to `tests/`. The offline demo is [examples/try-workflows.sh](examples/try-workflows.sh).

Ryan Bundy contributed the original clause-pairing implementation in [upstream PR #14](https://github.com/ItsssssJack/SlopMonster/pull/14), following Ben George’s [issue #10](https://github.com/ItsssssJack/SlopMonster/issues/10).
