#!/usr/bin/env bash
# SessionStart hook that points the session at the guide testrail-arriba prints, which TestRail work
# goes through. Stdout becomes Claude's context, so the script prints one line: where the guide is,
# or that the CLI is missing or too old to have its skills.

if ! command -v testrail-arriba >/dev/null 2>&1; then
  # Installing is left to the user, since the CLI is a download or a cargo build.
  echo "The testrail-arriba CLI that TestRail work goes through is not installed. Before TestRail" \
    "work, tell the user to download it from https://github.com/arriba-tools/testrail/releases or" \
    "to run: cargo install --git https://github.com/arriba-tools/testrail"
# Listing the skills fails on a CLI from before it carried them.
elif testrail-arriba --skill list >/dev/null 2>&1; then
  echo "For TestRail work, run \`testrail-arriba --skill\` first and follow its guide."
else
  echo "The installed testrail-arriba CLI is too old to have its skills for agents. Before TestRail" \
    "work, tell the user to upgrade it from https://github.com/arriba-tools/testrail/releases"
fi
exit 0
