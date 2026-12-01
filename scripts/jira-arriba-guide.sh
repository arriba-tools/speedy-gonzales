#!/usr/bin/env bash
# SessionStart hook that points the session at the guide jira-arriba prints, which Jira work goes
# through. Stdout becomes Claude's context, so the script prints one line: where the guide is, or
# that the CLI is missing or too old to have its skills.

if ! command -v jira-arriba >/dev/null 2>&1; then
  # Installing is left to the user, since the CLI is a download or a cargo build.
  echo "The jira-arriba CLI that Jira work goes through is not installed. Before Jira work, tell" \
    "the user to download it from https://github.com/arriba-tools/jira/releases or to run:" \
    "cargo install --git https://github.com/arriba-tools/jira"
# Listing the skills fails on a CLI from before it carried them.
elif jira-arriba --skill list >/dev/null 2>&1; then
  echo "For Jira work, run \`jira-arriba --skill\` first and follow its guide. To fix a bug from a" \
    "Jira issue, follow: jira-arriba --skill show fix-bug"
else
  echo "The installed jira-arriba CLI is too old to have its skills for agents. Before Jira work," \
    "tell the user to upgrade it from https://github.com/arriba-tools/jira/releases"
fi
exit 0
