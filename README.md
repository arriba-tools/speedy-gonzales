# speedy-gonzales marketplace

Claude Code marketplace plugin that speeds up everyday dev workflows.

## Installation

```bash
/plugin marketplace add arriba-tools/speedy-gonzales
/plugin install arriba@speedy-gonzales
```

GitHub work goes through the [gh-arriba](https://github.com/arriba-tools/gh-arriba) extension. The
plugin installs it at the start of a session when it is missing, or install it yourself:

```bash
gh extension install arriba-tools/gh-arriba
```

At the start of a session the plugin also points Claude at `gh arriba --skill`, the guide to its
commands that the extension prints for agents. The extension also carries the skills for reviewing
Dependabot PRs and triaging Dependabot security alerts, so ask Claude for either. An extension too
old to list its skills needs `gh extension upgrade arriba`, and the plugin says so until it is
upgraded.

Jira work goes through the [jira-arriba](https://github.com/arriba-tools/jira) CLI. Download it
from its [releases](https://github.com/arriba-tools/jira/releases) and put it on your `PATH`, or
build it:

```bash
cargo install --git https://github.com/arriba-tools/jira
```

At the start of a session the plugin points Claude at `jira-arriba --skill`, the guide to its
commands that the CLI prints for agents. The CLI also carries the skill for fixing a bug from a Jira
issue, so ask Claude for it. When the CLI is missing or too old to list its skills, the plugin says
so instead, until it is installed or upgraded.

TestRail work goes through the [testrail-arriba](https://github.com/arriba-tools/testrail) CLI.
Download it from its [releases](https://github.com/arriba-tools/testrail/releases) and put it on
your `PATH`, or build it:

```bash
cargo install --git https://github.com/arriba-tools/testrail
```

At the start of a session the plugin points Claude at `testrail-arriba --skill`, the guide to its
commands that the CLI prints for agents. When the CLI is missing or too old to list its skills, the
plugin says so instead, until it is installed or upgraded.

## Commands

| Command | Description |
|---------|-------------|
| `/comment-cleanup` | Walk through changed comments and pick a writing variation |

## Skills

| Skill | Description |
|-------|-------------|
| `/diagram` | House style and grid-layout primitives for Python-rendered SVG and ASCII diagrams |
| `/extract-asm` | Extract function assembly from an object or assembly file |
| `/graph-data` | House style and shared SVG primitives for Python-rendered data graphs |
| `/testrail` | TestRail CLI (`testrail-arriba`) commands for plans, runs, tests, cases, and results with per-step screenshots |

## Requirements

- [GitHub CLI](https://cli.github.com/) (`gh`) - most commands
- [gh-arriba](https://github.com/arriba-tools/gh-arriba) extension - GitHub work and the Dependabot skills, installed automatically
- [jira-arriba](https://github.com/arriba-tools/jira) - Jira work and the bug fixing skill (optional)
- [Atlassian CLI](https://developer.atlassian.com/cloud/acli/) (`acli`) - the login `jira-arriba` uses unless `JIRA_*` variables are set (optional)
- [testrail-arriba](https://github.com/arriba-tools/testrail) - `/testrail` skill (optional)
