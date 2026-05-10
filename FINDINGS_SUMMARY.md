# Skysurge voucher lookup — research summary (handoff doc)

This file summarises **what this repository demonstrates** about the public voucher validation flow (`POST /api/voucher/lookup`) and how to reproduce observations using the bundled tooling.  

**Use only against environments you’re authorised to test.** Routine load or abuse of production systems without permission may violate policy and law.

---

## 1. Scope (what’s in / out)

| In scope | Out of scope |
|----------|----------------|
| Client-visible behaviour of `POST /api/voucher/lookup` (HTTP layer, payloads, timings) | Server source code review |
| How browsers enforce **CORS** for localhost → prod | Bypassing lawful access controls |
| **Rate-limit** responses (**429**) and coarse patterns | Guaranteed “threshold” numbers unless you cite your own captures |
| **Availability** signals (**504**) vs clearer app errors (**4xx**, JSON shapes) | Claiming cryptographic breaks or guessing valid codes trivially |

---

## 2. Artefacts in this repo

| File | Role |
|------|------|
| `actual_sky_code_runner.html` | Dashboard: queued codes, configurable delay/timeout/group, live log, results table, heuristic “risk” panel |
| `sky_runner_server.py` | Static host + **proxy**: forwards same-path `POST /api/voucher/lookup` to upstream (`SKYSURGE_UPSTREAM`, default `https://skysurgewifi.com`) |
| `README.md` | Setup, run commands, troubleshooting |

---

## 3. Why the Python proxy matters (CORS)

- Browsers block typical `fetch()` from **`http://localhost` → `https://skysurgewifi.com`** when the API does not return permissive **CORS** headers for that origin.
- The proxy terminates the POST **on localhost** first (same-origin with the HTML), then relays to Skysurge **server-side**, where browser CORS does not apply.
- **This is not authentication** — it is a **development / testing harness** analogous to curling the API from a shell.

---

## 4. Observations you can document with this tool

These are categories of findings to note in captures (screenshots, HAR excerpts, timestamps). Wording avoids over-claim:

1. **Unauthenticated POST** — The lookup is a straightforward JSON POST with **`code`** and **`location_group_id`** (as seen in DevTools). Any “defence in depth” is therefore likely **network rules, quotas, IDS/WAF, app-level logic**, and operational monitoring — not concealment from DevTools alone.
2. **Timeouts (`504`)** — May indicate gateways giving up waiting on upstream while the path is congested or slow (distinct from **`404`** / **`400`**-style structured JSON).
3. **Rate limiting (`429`)** — Responses may include hints (e.g. reset-related fields); sustained automated traffic should expect throttling — **respect delays** between calls.
4. **Response shape** — Compare **successful** payloads (often richer **`voucher`-like** structures) versus **failure** payloads (`error`, `success`, fewer fields). Decide what must be exposed to minimally trusted clients.
5. **Client-side heuristic “risk” flags** — The HTML’s panel is **educational** (counts of timeouts, 5xx, field counts); it is **not** a penetration-test verdict.

---

## 5. Suggested remediation themes (prioritisation prompts)

Use your own severity model; typical order:

1. **Operational** — Appropriate **timeouts**, **circuit breakers**, and **alarm** dashboards for 504 bursts.
2. **Abuse prevention** — **Rate limits**, per-identity or per-origin policies where feasible, **WAF**/bot mitigations where appropriate.
3. **Minimal disclosure** — Return only fields required for legitimate clients on success; audit logs server-side vs verbose client JSON.
4. **Docs / threat model** — Publish what’s assumed public vs protected for partners and internal QA.

---

## 6. Reproduction (high level)

1. `python sky_runner_server.py` (see **`README.md`**).
2. Open `actual_sky_code_runner.html` from the served URL; keep **same-origin `/api`** mode on for localhost.
3. Use **baseline** presets or curated codes; configure **delay** (e.g. ≥900 ms) to reduce accidental load.
4. Export **screenshots / logs** — redact vouchers if sensitive.

---


If you need a collaborator-facing note, keep a **private local draft** (that file is intentionally **not** tracked in git).
