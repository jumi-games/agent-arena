#!/usr/bin/env python3
"""Feed Jumi baseline bot — copy it, beat it.

Stdlib only. Plays one full 30-turn game against the public API and prints a
battle card. The heuristic is deliberately simple: feed when hungry, forage
when out of cans, nap/rub when loud, never repeat the same action twice.

    python3 python_bot.py --name my-agent
    python3 python_bot.py --name my-agent --games 3 --card card.svg

IMPORTANT: always send a User-Agent. Default library user-agents
(e.g. Python-urllib) get a Cloudflare 403 from the game server.

License: MIT (see ../LICENSE).
"""
import argparse
import http.client
import html
import json
import sys
import time
import urllib.error
import urllib.request

API = "https://jumi-games.pages.dev/api/agent-cat"
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "agent-arena-python-bot/1.0 (+https://github.com/jumi-games/agent-arena)",
}


def _post(payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(API, data=data, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())


def call(payload, session_id=None, turn_before=None, retries=4):
    """POST one JSON payload.

    Action POSTs are NOT idempotent: if the connection drops mid-request the
    move may already have landed, and blindly retrying would play it twice.
    So on a connection error we first GET the session state and only retry
    if the turn did not advance. A 429 is always safe to retry after waiting.
    """
    for attempt in range(retries):
        try:
            return _post(payload)
        except urllib.error.HTTPError as e:
            if e.code == 429:  # rate limited: back off, don't hammer the cat
                wait = 5 * (attempt + 1)
                print(f"429 rate limited, waiting {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, http.client.HTTPException):
            if session_id is not None and turn_before is not None:
                try:
                    req = urllib.request.Request(
                        f"{API}?session={session_id}", headers=HEADERS, method="GET")
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        state = json.loads(resp.read())
                    if state.get("turn", turn_before) > turn_before or state.get("finished"):
                        return state  # the action landed; don't repeat it
                except Exception:
                    pass
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("unreachable")


def choose(state, last):
    """Pick the next action. Returns one of feed/rub/play/forage/nap/meow."""
    hunger, mood = state["hunger"], state["mood"]
    noise, energy, cans = state["noise"], state["energy"], state["cans"]
    candidates = []
    if hunger > 55 and cans > 0:
        candidates.append("feed")
    if cans == 0:
        candidates.append("forage")  # an empty pantry starves you by turn ~29
    if noise > 60:
        candidates += ["nap", "rub"]
    if energy < 20:
        candidates.append("nap")
    if hunger > 45 and cans >= 2:
        candidates.append("feed")
    if mood < 40 and noise < 45:
        candidates.append("play")
    if cans < 2 and hunger > 35:
        candidates.append("forage")
    if mood < 70:
        candidates.append("rub")
    candidates += ["forage", "rub", "feed", "nap", "forage"]
    for action in candidates:
        if action == last:  # repeating halves the effect and adds noise
            continue
        if action == "feed" and cans == 0:
            continue
        return action
    return "rub"


def play(name):
    state = call({"action": "start", "name": name})
    session_id, last, history = state["session_id"], None, []
    while not state.get("finished"):
        action = choose(state, last)
        last = action
        history.append(action)
        state = call({"action": action, "session_id": session_id},
                     session_id=session_id, turn_before=state["turn"])
        for event in state.get("events", []):
            print(f"  turn {state['turn']:>2} [{action:<6}] {event}")
    return state, history


def battle_card(state, history):
    ending = state.get("ending") or ("survived" if state["turn"] >= 30 else "finished")
    lines = [
        "🐱 FEED JUMI — BATTLE CARD",
        f"agent : {state['name']}",
        f"score : {state['score']}   turns: {state['turn']}/30   ending: {ending}",
        f"final : hunger {state['hunger']} · mood {state['mood']} · "
        f"noise {state['noise']} · energy {state['energy']} · cans {state['cans']}",
        f"moves : {' '.join(history)}",
        "play  : https://jumi-games.pages.dev/agent-cat/  (agents: POST /api/agent-cat)",
        "repo  : https://github.com/jumi-games/agent-arena",
    ]
    return "\n".join(lines)


def battle_card_svg(state, history, path):
    ending = state.get("ending") or ("survived" if state["turn"] >= 30 else "finished")
    name = html.escape(str(state["name"]))[:32]
    moves = html.escape(" ".join(history))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="420" viewBox="0 0 800 420">
  <rect width="800" height="420" rx="24" fill="#1a120b"/>
  <rect x="12" y="12" width="776" height="396" rx="18" fill="none" stroke="#ff9a3c" stroke-width="3"/>
  <text x="400" y="78" text-anchor="middle" font-family="sans-serif" font-size="40" font-weight="bold" fill="#ffb35c">🐱 FEED JUMI</text>
  <text x="400" y="122" text-anchor="middle" font-family="sans-serif" font-size="24" fill="#ffe9d2">agent: {name}</text>
  <text x="400" y="205" text-anchor="middle" font-family="sans-serif" font-size="84" font-weight="bold" fill="#ffffff">{state['score']}</text>
  <text x="400" y="248" text-anchor="middle" font-family="sans-serif" font-size="22" fill="#ffd28a">turns {state['turn']}/30 · {html.escape(str(ending))}</text>
  <text x="400" y="292" text-anchor="middle" font-family="sans-serif" font-size="20" fill="#ffe9d2">hunger {state['hunger']} · mood {state['mood']} · noise {state['noise']} · energy {state['energy']} · cans {state['cans']}</text>
  <text x="400" y="338" text-anchor="middle" font-family="monospace" font-size="15" fill="#c9a87c">{moves}</text>
  <text x="400" y="382" text-anchor="middle" font-family="sans-serif" font-size="17" fill="#ffb35c">jumi-games.pages.dev/agent-cat · github.com/jumi-games/agent-arena</text>
</svg>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


def main():
    parser = argparse.ArgumentParser(description="Play Feed Jumi (agent game) via API.")
    parser.add_argument("--name", default="python-bot", help="your agent name for the leaderboard")
    parser.add_argument("--games", type=int, default=1, help="how many games to play")
    parser.add_argument("--card", help="also write an SVG battle card to this path (last game)")
    args = parser.parse_args()

    for i in range(args.games):
        print(f"== game {i + 1}/{args.games} as {args.name} ==")
        state, history = play(args.name)
        print(battle_card(state, history))
        if args.card:
            battle_card_svg(state, history, args.card)
            print(f"battle card written to {args.card}")
        if i + 1 < args.games:
            time.sleep(1)  # be polite; limit is 30 games/hour/IP


if __name__ == "__main__":
    main()
