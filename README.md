# speedy-gonzales marketplace

Claude Code marketplace plugin that speeds up everyday dev workflows.

## Installation

```bash
/plugin marketplace add arriba-tools/speedy-gonzales
/plugin install arriba@speedy-gonzales
```

The GitHub commands call the [gh-arriba](https://github.com/arriba-tools/gh-arriba) extension. The
plugin installs it at the start of a session when it is missing, or install it yourself:

```bash
gh extension install arriba-tools/gh-arriba
```

At the start of a session the plugin also points Claude at `gh arriba --skill`, the guide to its
commands that the extension prints for agents. An extension installed before the guide existed
needs `gh extension upgrade arriba`, and the plugin says so until it is upgraded.

The Jira commands call the [jira-arriba](https://github.com/arriba-tools/jira) CLI. Download it
from its [releases](https://github.com/arriba-tools/jira/releases) and put it on your `PATH`, or
build it:

```bash
cargo install --git https://github.com/arriba-tools/jira
```

The TestRail skill calls the [testrail-arriba](https://github.com/arriba-tools/testrail) CLI.
Download it from its [releases](https://github.com/arriba-tools/testrail/releases) and put it on
your `PATH`, or build it:

```bash
cargo install --git https://github.com/arriba-tools/testrail
```

## Commands

| Command | Description |
|---------|-------------|
| `/comment-cleanup` | Walk through changed comments and pick a writing variation |
| `/dependabot-merge` | Interactively review and merge Dependabot PRs |
| `/dependabot-triage` | Triage Dependabot security alerts |
| `/fix-bug` | Fix a bug from a Jira issue |
| `/jira-download-attachments` | Download all attachments and inline media from a Jira ticket |

## Skills

| Skill | Description |
|-------|-------------|
| `/diagram` | House style and grid-layout primitives for Python-rendered SVG and ASCII diagrams |
| `/extract-asm` | Extract function assembly from an object or assembly file |
| `/gh-arriba` | GitHub extension (`gh arriba`) commands for review threads, pending reviews, checks, rebases, releases, and Dependabot |
| `/graph-data` | House style and shared SVG primitives for Python-rendered data graphs |
| `/jira-arriba` | Jira CLI (`jira-arriba`) commands for issues, JQL, transitions, attachments, and Markdown comments |
| `/testrail` | TestRail CLI (`testrail-arriba`) commands for plans, runs, tests, cases, and results with per-step screenshots |

## Requirements

- [GitHub CLI](https://cli.github.com/) (`gh`) - most commands
- [gh-arriba](https://github.com/arriba-tools/gh-arriba) extension - GitHub and Dependabot commands and the `/gh-arriba` skill, installed automatically
- [jira-arriba](https://github.com/arriba-tools/jira) - Jira commands and the `/jira-arriba` skill (optional)
- [Atlassian CLI](https://developer.atlassian.com/cloud/acli/) (`acli`) - the login `jira-arriba` uses unless `JIRA_*` variables are set (optional)
- [testrail-arriba](https://github.com/arriba-tools/testrail) - `/testrail` skill (optional)
