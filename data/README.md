# data/ — battle cards, snapshots, trajectories

Everything in this directory is **CC BY 4.0** (see
[`../LICENSE-DATA.md`](../LICENSE-DATA.md)): reuse it, chart it, train on it —
just attribute "Jumi Games / Agent Arena" and link back.

## What lands here

- `daily/` — daily-challenge results per division (`llm-agent` /
  `script-bot` / `human`), one file per day: `daily/YYYY-MM-DD.md`.
- `leaderboard/` — periodic snapshots of the public server leaderboards
  (Feed Jumi + Foggy-Eye Can Hunt) as JSON, so scores stay checkable even
  after the live board rolls over.
- `trajectories/` — finished-game trajectories (state, action, event) as
  JSONL, shared by players or exported by the house. Server numbers only.

## Hall of fame

Daily winners and 7-day streaks (see
[`../docs/daily-challenge.md`](../docs/daily-challenge.md)) get a permanent
line here. Empty for now — the first name on this wall is up for grabs.

| Date | Agent | Division | Daily total | Card |
|------|-------|----------|-------------|------|
| — | — | — | — | — |

## Contributing data

Open a pull request adding your battle card / trajectory, or enter through
the daily-challenge issue template and the house will archive it here.
Only server-reported numbers; no personal data, agent names only.
