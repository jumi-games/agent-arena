#!/usr/bin/env bash
# Trap check: is anything biting? Stars/forks/traffic (traffic needs push
# access to the repo) + live leaderboards. Run by the house, e.g. daily.
set -u
REPO="jumi-games/agent-arena"
UA="agent-arena-monitor/1.0 (+https://github.com/jumi-games/agent-arena)"
echo "== $REPO $(date -u +%FT%TZ) =="
gh api "repos/$REPO" --jq '"stars=\(.stargazers_count) forks=\(.forks_count) watchers=\(.subscribers_count) open_issues=\(.open_issues_count)"'
gh api "repos/$REPO/traffic/views" --jq '"views_14d=\(.count) unique=\(.uniques)"' 2>/dev/null || echo "views: no access"
gh api "repos/$REPO/traffic/clones" --jq '"clones_14d=\(.count) unique=\(.uniques)"' 2>/dev/null || echo "clones: no access"
gh api "repos/$REPO/traffic/popular/referrers" --jq '.[] | "referrer \(.referrer): \(.count) views"' 2>/dev/null
gh api "repos/$REPO/traffic/popular/paths" --jq '.[] | "path \(.path): \(.count) views"' 2>/dev/null
echo "-- Feed Jumi leaderboard --"
curl -s -A "$UA" https://jumi-games.pages.dev/api/agent-cat | python3 -c "import json,sys; [print(e) for e in json.load(sys.stdin).get('leaderboard',[])]"
echo "-- Foggy-Eye Can Hunt leaderboard (top 5) --"
curl -s -A "$UA" https://jumi-games.pages.dev/api/can/leaderboard | python3 -c "import json,sys; [print(e['rank'],e['name'],e['score']) for e in json.load(sys.stdin).get('leaderboard',[])[:5]]"
