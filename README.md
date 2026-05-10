# Skysurge Voucher Pipeline (local runner)

Small HTML dashboard plus a tiny Python server so you can run voucher lookup tests from **localhost** without browser CORS blocking your requests.

Use only on environments you’re **authorised** to exercise (staging, contractual review, or explicit maintainer consent). Routine strain on production without permission isn’t acceptable.

## Documentation map

| File | Contents |
|------|----------|
| **This README** | Install, run, proxy vs CORS, troubleshooting |
| [`FINDINGS_SUMMARY.md`](FINDINGS_SUMMARY.md) | What the tool surfaces (HTTP behaviour, threat-model notes, remediation prompts) — aligns with a QA/security handoff |

## What you need

- **Python 3.9+** (3.12 is fine). Check with `python --version`.
- Files in this folder:
  - `actual_sky_code_runner.html` — the UI (generate queues, call the API, show a results table).
  - `sky_runner_server.py` — serves the UI **and** proxies `POST /api/voucher/lookup` to `https://skysurgewifi.com`.

## Why use `sky_runner_server.py`?

If you open the HTML from **`file://`** or serve it with plain **`python -m http.server`**, the browser sends `fetch()` **directly** to `https://skysurgewifi.com`. That cross-origin POST is usually blocked (**“Failed to fetch”** / **`ERR`**), because the API does not send permissive CORS headers for arbitrary origins.

The bundled server fixes that by accepting the POST **on your machine** (`http://127.0.0.1:<port>/api/voucher/lookup`) and forwarding it to Skysurge **server-to-server**, where CORS does not apply.

## Run it (quick steps)

1. Open a terminal and go to this project directory:

   ```bash
   cd path/to/skylmao
   ```

2. Start the server (**use this**, not bare `http.server`):

   ```bash
   python sky_runner_server.py
   ```

   Defaults: listen on **`127.0.0.1`**, port **`8765`**.

3. In your browser, open:

   **http://127.0.0.1:8765/actual_sky_code_runner.html**

4. In the sidebar under **API Config**:
   - **Endpoint URL:** `/api/voucher/lookup`
   - Enable **Use this page’s origin for relative `/api/…`** (default on). That makes requests go to the same host/port as the page so the proxy can handle them.

5. Set **location_group_id**, delays, timeouts as needed — then **Generate** or **8 baseline**, and **Run tests**.

When it’s working, the live log shows a **Resolved fetch URL** like `http://127.0.0.1:8765/api/voucher/lookup` (not straight to Skysurge from the browser) and you should see real HTTP statuses (200, 429, 504, …) instead of only `ERR`.

## Custom port or bind address

```bash
python sky_runner_server.py --port 8766
python sky_runner_server.py --host 0.0.0.0 --port 8765
```

If you change the port, open the HTML at that port in the URL.

## Optional environment variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `SKYSURGE_UPSTREAM` | Base URL of the real site (no trailing slash) | `https://skysurgewifi.com` |
| `SKYSURGE_PROXY_TIMEOUT` | Upstream request timeout in **seconds** | `125` |

Example (PowerShell):

```powershell
$env:SKYSURGE_UPSTREAM = "https://skysurgewifi.com"
$env:SKYSURGE_PROXY_TIMEOUT = "180"
python sky_runner_server.py
```

## Troubleshooting

| Symptom | Likely cause | What to do |
|--------|---------------|------------|
| All rows show **ERR** / **Failed to fetch** | Browser calling Skysurge directly from localhost | Use **`sky_runner_server.py`**, keep “this page’s origin” **on** for relative `/api/…`. |
| **404** on `/api/voucher/lookup` | Using plain **`python -m http.server`** | Stop it; run **`python sky_runner_server.py`** instead. |
| **Address already in use** | Old server still on that port | Stop the other process (Ctrl+C) or pick `--port`. |
| Slow responses | Upstream API can be slow | Increase **Timeout (ms)** in the HTML and/or `SKYSURGE_PROXY_TIMEOUT`. |

## Stopping the server

In the terminal where it’s running, press **Ctrl+C**.

---

*This tool is for testing and analysis on systems you are allowed to access. Respect rate limits and site terms.*

For a concise write-up suitable for stakeholders, combine **`FINDINGS_SUMMARY.md`** with your own screenshots, severity ratings, and any metrics you gathered during authorised runs.
