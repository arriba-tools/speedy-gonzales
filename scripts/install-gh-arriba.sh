#!/usr/bin/env bash
# SessionStart hook that installs the gh-arriba extension, which GitHub work goes through.
# Stdout becomes Claude's context, so the script prints one line: where the extension's guide is,
# or that the extension is missing or too old to have its skills.

# Without gh there is nothing to install into, and GitHub work can't run anyway.
command -v gh >/dev/null 2>&1 || exit 0

installed() {
  gh extension list 2>/dev/null | awk '$1 == "gh" && $2 == "arriba" { found = 1 } END { exit !found }'
}

installed || gh extension install arriba-tools/gh-arriba >/dev/null 2>&1

if ! installed; then
  echo "The gh-arriba GitHub CLI extension is missing and could not be installed. Before GitHub" \
    "work, tell the user to run: gh extension install arriba-tools/gh-arriba"
# Listing the skills fails on an extension from before it carried the Dependabot ones.
elif gh arriba --skill list >/dev/null 2>&1; then
  echo "For GitHub work, run \`gh arriba --skill\` first and follow its guide. Never sleep to wait" \
    "on CI. After a push, run: gh arriba pr checks --sha HEAD --wait --fail-fast"
else
  # Upgrading is left to the user, since it can cross a major version of the extension.
  echo "The installed gh-arriba extension is too old to have its skills for agents. Before GitHub" \
    "work, tell the user to run: gh extension upgrade arriba"
fi
exit 0
