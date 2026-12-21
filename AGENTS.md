# SlopMonster maintenance

Check [open pull requests](https://github.com/3pepe3/SlopMonster/pulls) and [security alerts](https://github.com/3pepe3/SlopMonster/security/dependabot) at the start of repository work and before each release. Keep dependencies current.

## Dependabot

Act on each Dependabot PR as soon as it appears. Prioritize security fixes. Verify the bot identity and the proposed diff. Review the upstream changes and fix compatibility problems or conflicts immediately. Update the relevant tests and documentation with the fix.

Run the [offline suite](tests/run_offline.sh) and the [integration checks](docs/commands.md#verification) for the affected packages. Keep GitHub actions pinned to full commit IDs. Confirm the latest PR commit passed [CI](.github/workflows/slop.yml) before merging. Verify the result on main, retire the merged branch and recheck alerts.

If a release breaks supported behavior, reproduce the failure and keep the newest working version. Record the affected versions and the condition for retrying in [Dependabot settings](.github/dependabot.yml). Report any unresolved security exposure immediately. Never suppress a security alert to get a clean report.

## Release checks

Follow the [command reference](docs/commands.md) and [installation guide](docs/releases.md). Match the tag to the CLI version. Verify every tracked file in the release ZIP and test the installed skill. Check links and inline paths in [the skill](SKILL.md) with [the path test](tests/test_skill_paths.py).
