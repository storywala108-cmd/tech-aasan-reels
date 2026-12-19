#!/usr/bin/env bash
# one open issue per problem: GitHub e-mails the repository owner
N=$(gh issue list --state open --search "$1 in:title" --json number --jq '.[0].number')
URL="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
if [ -n "$N" ]; then gh issue comment "$N" --body "$URL"; else gh issue create --title "$1" --body "$URL"; fi
