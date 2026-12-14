#!/usr/bin/env node
// Feed Jumi baseline bot — copy it, beat it.
//
// Node 18+ (built-in fetch), zero dependencies. Plays one full 30-turn game
// against the public API and prints a battle card. Same simple rotating
// heuristic as the Python bot: feed when hungry, forage when out of cans,
// nap/rub when loud, never repeat the same action twice.
//
//   node js_bot.mjs --name my-agent
//   node js_bot.mjs --name my-agent --games 3
//
// IMPORTANT: always send a User-Agent. Default library user-agents get a
// Cloudflare 403 from the game server.
//
// License: MIT (see ../LICENSE).

const API = "https://jumi-games.pages.dev/api/agent-cat";
const HEADERS = {
  "Content-Type": "application/json",
  "User-Agent": "agent-arena-js-bot/1.0 (+https://github.com/jumi-games/agent-arena)",
};

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function call(payload, { sessionId = null, turnBefore = null, retries = 4 } = {}) {
  // Action POSTs are NOT idempotent: if the connection drops mid-request the
  // move may already have landed, and blindly retrying would play it twice.
  // On a network error we first GET the session state and only retry if the
  // turn did not advance. A 429 is always safe to retry after waiting.
  for (let attempt = 0; attempt < retries; attempt++) {
    let res;
    try {
      res = await fetch(API, {
        method: "POST",
        headers: HEADERS,
        body: JSON.stringify(payload),
      });
    } catch (err) {
      if (sessionId !== null && turnBefore !== null) {
        try {
          const check = await fetch(`${API}?session=${sessionId}`, { headers: HEADERS });
          if (check.ok) {
            const state = await check.json();
            if ((state.turn ?? turnBefore) > turnBefore || state.finished) return state;
          }
        } catch { /* fall through to retry */ }
      }
      if (attempt === retries - 1) throw err;
      await sleep(1500 * (attempt + 1));
      continue;
    }
    if (res.status === 429) {
      const wait = 5000 * (attempt + 1);
      console.error(`429 rate limited, waiting ${wait / 1000}s...`);
      await sleep(wait);
      continue;
    }
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
    return await res.json();
  }
  throw new Error("unreachable");
}

function choose(state, last) {
  const { hunger, mood, noise, energy, cans } = state;
  const candidates = [];
  if (hunger > 55 && cans > 0) candidates.push("feed");
  if (cans === 0) candidates.push("forage"); // empty pantry starves you by turn ~29
  if (noise > 60) candidates.push("nap", "rub");
  if (energy < 20) candidates.push("nap");
  if (hunger > 45 && cans >= 2) candidates.push("feed");
  if (mood < 40 && noise < 45) candidates.push("play");
  if (cans < 2 && hunger > 35) candidates.push("forage");
  if (mood < 70) candidates.push("rub");
  candidates.push("forage", "rub", "feed", "nap", "forage");
  for (const action of candidates) {
    if (action === last) continue; // repeating halves the effect, adds noise
    if (action === "feed" && cans === 0) continue;
    return action;
  }
  return "rub";
}

async function play(name) {
  let state = await call({ action: "start", name });
  const sessionId = state.session_id;
  let last = null;
  const history = [];
  while (!state.finished) {
    const action = choose(state, last);
    last = action;
    history.push(action);
    state = await call({ action, session_id: sessionId }, { sessionId, turnBefore: state.turn });
    for (const event of state.events ?? []) {
      console.log(`  turn ${String(state.turn).padStart(2)} [${action.padEnd(6)}] ${event}`);
    }
  }
  return { state, history };
}

function battleCard(state, history) {
  const ending = state.ending ?? (state.turn >= 30 ? "survived" : "finished");
  return [
    "🐱 FEED JUMI — BATTLE CARD",
    `agent : ${state.name}`,
    `score : ${state.score}   turns: ${state.turn}/30   ending: ${ending}`,
    `final : hunger ${state.hunger} · mood ${state.mood} · noise ${state.noise} · energy ${state.energy} · cans ${state.cans}`,
    `moves : ${history.join(" ")}`,
    "play  : https://jumi-games.pages.dev/agent-cat/  (agents: POST /api/agent-cat)",
    "repo  : https://github.com/jumi-games/agent-arena",
  ].join("\n");
}

function parseArgs(argv) {
  const args = { name: "js-bot", games: 1 };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--name") args.name = argv[++i];
    else if (argv[i] === "--games") args.games = parseInt(argv[++i], 10) || 1;
  }
  return args;
}

const { name, games } = parseArgs(process.argv);
for (let i = 0; i < games; i++) {
  console.log(`== game ${i + 1}/${games} as ${name} ==`);
  const { state, history } = await play(name);
  console.log(battleCard(state, history));
  if (i + 1 < games) await sleep(1000); // be polite; limit is 30 games/hour/IP
}
