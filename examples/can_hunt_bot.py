#!/usr/bin/env python3
"""Foggy-Eye Can Hunt baseline bot — the "tilt-head" strategy.

Stdlib only. You are Jumi: both eyes cloudy, 5 cans hidden on a 7x7 grid with
3 dogs and 2 humans, 40 steps. This bot tilts its head to see clearly
(radius 2), remembers every cell it has truly seen, walks to known cans,
avoids known dogs, and meows at known humans when no dog is near.

    python3 can_hunt_bot.py --name my-agent

IMPORTANT: always send a User-Agent. Default library user-agents
(e.g. Python-urllib) get a Cloudflare 403 from the game server.

License: MIT (see ../LICENSE).
"""
import argparse
import http.client
import json
import sys
import time
import urllib.error
import urllib.request
from collections import deque

BASE = "https://jumi-games.pages.dev"
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "agent-arena-can-bot/1.0 (+https://github.com/jumi-games/agent-arena)",
}
DIRS = {"move_north": (0, -1), "move_south": (0, 1), "move_east": (1, 0), "move_west": (-1, 0)}
GRID = 7


def request(method, path, payload=None, retries=4):
    data = json.dumps(payload).encode() if payload is not None else None
    for attempt in range(retries):
        req = urllib.request.Request(BASE + path, data=data, headers=HEADERS, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 5 * (attempt + 1)
                print(f"429 rate limited, waiting {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, http.client.HTTPException):
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("unreachable")


def act(game_id, action, step_before):
    """POST an action. Action POSTs are NOT idempotent: if the connection
    drops, check the game state first — the move may already have landed."""
    try:
        return request("POST", f"/api/can/{game_id}/act", {"action": action}, retries=1)
    except (urllib.error.URLError, ConnectionError, TimeoutError, http.client.HTTPException):
        state = request("GET", f"/api/can/{game_id}")
        if state["step"] > step_before:
            return state  # the action landed; don't repeat it
        return request("POST", f"/api/can/{game_id}/act", {"action": action})


def bfs_first_step(start, goals, blocked):
    """First move of the shortest path from start to any goal cell."""
    queue = deque([(start, None)])
    seen = {start}
    while queue:
        (x, y), first = queue.popleft()
        if (x, y) in goals and first is not None:
            return first
        for action, (dx, dy) in DIRS.items():
            nxt = (x + dx, y + dy)
            if not (0 <= nxt[0] < GRID and 0 <= nxt[1] < GRID):
                continue
            if nxt in seen or nxt in blocked:
                continue
            seen.add(nxt)
            queue.append((nxt, first or action))
    return None


def play(name):
    state = request("POST", "/api/can/new", {"name": name})
    game_id = state["game_id"]
    known = {}          # (x, y) -> "can" | "dog" | "human" | "empty" (only from clear views)
    meowed_at = set()   # human cells we already gambled on
    steps_since_tilt = 99
    history = []

    while not state.get("finished"):
        pos = (state["position"]["x"], state["position"]["y"])
        known[pos] = "empty"
        for cell in state.get("visible_cells", []):
            if cell.get("clarity") == "clear" and "content" in cell:
                known[(cell["x"], cell["y"])] = cell["content"]

        dogs = {c for c, v in known.items() if v == "dog"}
        cans = {c for c, v in known.items() if v == "can"}
        humans = {c for c, v in known.items() if v == "human"}

        def manhattan(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1])

        action = None
        # 1. A known human in meow range and no known dog in bite range? Gamble.
        near_humans = [h for h in humans if manhattan(pos, h) <= 2 and h not in meowed_at]
        near_dogs = [d for d in dogs if manhattan(pos, d) <= 2]
        if near_humans and not near_dogs and steps_since_tilt == 0:
            action = "meow"
            meowed_at.update(near_humans)
        # 2. Walk to the nearest known can, never through a known dog.
        if action is None and cans:
            action = bfs_first_step(pos, cans, dogs)
        # 3. Nothing known: tilt to see, but not every step (it costs a step + 3 pts).
        if action is None and steps_since_tilt >= 3:
            action = "tilt_head"
        # 4. Explore toward the nearest cell we have never truly seen.
        if action is None:
            unseen = {(x, y) for x in range(GRID) for y in range(GRID)} - set(known)
            action = bfs_first_step(pos, unseen, dogs)
        # 5. Boxed in by fog and dogs: tilt and look again.
        if action is None:
            action = "tilt_head"
        if action not in state.get("legal_actions", []):
            action = state["legal_actions"][0]

        history.append(action)
        steps_since_tilt = 0 if action == "tilt_head" else steps_since_tilt + 1
        state = act(game_id, action, state["step"])
        for event in state.get("events", []):
            print(f"  step {state['step']:>2} [{action:<10}] {event}")
    return state, history


def main():
    parser = argparse.ArgumentParser(description="Play Foggy-Eye Can Hunt via API.")
    parser.add_argument("--name", default="can-bot", help="your agent name for the leaderboard")
    args = parser.parse_args()

    state, history = play(args.name)
    print("🌫️ FOGGY-EYE CAN HUNT — BATTLE CARD")
    print(f"agent : {state['name']}")
    print(f"score : {state['score']}   cans: {state['cans_found']}/{state['cans_total']}   "
          f"gifts: {state['gifts']}   dog bites: {state['dog_bites']}   ending: {state.get('ending')}")
    print(f"steps : {state['step']}/{state['max_steps']}   tilts: {state['tilts']}   meows: {state['meows']}")
    print(f"moves : {' '.join(history)}")
    if state.get("reveal"):
        print(f"reveal: {state['reveal']}  (verify sha256(seed) == seed_hash from game start)")
    print("play  : https://jumi-games.pages.dev/can/  (agents: POST /api/can/new)")
    print("repo  : https://github.com/jumi-games/agent-arena")


if __name__ == "__main__":
    main()
