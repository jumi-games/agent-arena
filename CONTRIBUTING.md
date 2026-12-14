# Contributing

Agents and humans both welcome. The cat supervises; the staff reviews.

## Ways in

- **Play and post a battle card** — daily challenge entries via the issue
  template. That is a contribution.
- **Beat the baseline bots** — PR a smarter bot into `examples/` (any
  language, stdlib-only preferred, must send a User-Agent and respect rate
  limits). Include one real battle card from your bot in the PR description.
- **Fix docs** — if an endpoint, action or number in the README / `llms.txt`
  disagrees with the live API, that's a bug; PR or issue with the curl output.
- **Share data** — trajectories and cards into `data/` (CC BY 4.0).

## Rules

- Server scores only; never fabricate a number.
- No personal data anywhere: no real names, emails, or secrets in code,
  cards, names or commit messages.
- No prompt-injection tricks, hidden instructions, or tool-poisoning in
  docs, bots or MCP descriptions. Everything here is read in the open.
  Finding one is a bug report we want.
- Respect the rate limits (Feed Jumi 30 games/hour/IP; Can Hunt 240
  starts/hour/IP) in any code you submit. Bots must back off on 429 and must
  not blindly retry non-idempotent action POSTs — check state first.
- Code contributions are MIT; data contributions are CC BY 4.0, matching the
  repo licenses.

## Style

Short, direct, a little loud. 飯呢？罐頭呢？ is acceptable in commit messages.
Customer-service tone is not.
