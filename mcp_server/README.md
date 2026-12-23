# Watchmask MCP Server

An MCP (Model Context Protocol) server that wraps the Watchmask REST API
(`src/api/`) so AI agents (Claude Code, Claude Desktop, etc.) can search,
track, and manage a user's Watchmask library — with the same level of
access as the web UI.

Rather than exposing every REST route 1:1, this server groups them into 24
agent-shaped tools (`search_media`, `track_media`, `manage_list`, ...) so an
agent's tool list stays legible and each call maps to a coherent user
intent.

## Setup

The Docker image bundles this package, so if you're running Watchmask via
Docker there's nothing to install — see "Running (Docker)" below. For a
source/non-Docker install:

```bash
cd /path/to/watchmask
uv sync --locked
```

Configure the server with two environment variables. They, the `floppy_mcp`
package and the `floppy` container keep the names Watchmask inherited, so
existing setups keep working:

- `FLOPPY_URL` — the Watchmask origin plus any configured base prefix. The client
  appends `/api/v1/`. Use `https://watchmask.example.com` for a root install or
  `https://watchmask.example.com/floppy` for a `/floppy` prefix. Do not include
  `/api/v1`. The URL must use HTTP or HTTPS, include a host, and have no query
  or fragment. A trailing slash is optional.
- `FLOPPY_TOKEN` — an app token created under Settings → Integrations in the
  web UI. The `API Token` shown there (the one in webhook URLs) no longer works
  for the API unless the server sets `USER_TOKEN_API_ACCESS=True`. Never put a
  token in commits, logs, screenshots, or shared shell history. If one is
  exposed, revoke it in Settings → Integrations. Sent as an `X-API-Key` header.

The Watchmask host also publishes these API references:

- `/api/docs/` — offline, read-only API index.
- `/api/openapi.yaml` — reviewed, committed 41-operation subset for supported integrations and MCP.
- `/api/schema/` — full dynamic diagnostic schema.

## Running (Docker)

The image ships `floppy_mcp` and already sets `FLOPPY_URL` internally, so
`docker exec` into the running container always runs the MCP server version
that shipped with that image — no separate install or update step, and no
drift between the app and the tool code:

```bash
claude mcp add watchmask \
  --env FLOPPY_TOKEN="$FLOPPY_TOKEN" \
  -- docker exec -i -e FLOPPY_TOKEN floppy python -m floppy_mcp.server
```

(`floppy` is the container name from `docker-compose.yml` — adjust if you
renamed it.)

## Running (source install)

Stdio transport (for Claude Code / Claude Desktop):

Set both variables before starting the server. `FLOPPY_URL` is the instance
origin (or base prefix), not an `/api/v1` URL.

```bash
FLOPPY_URL=https://watchmask.example.com \
FLOPPY_TOKEN='replace-with-your-api-token' \
uv run --no-sync python -m floppy_mcp.server
```

Register a root install with Claude Code as shown below. For an instance under
the `/floppy` prefix, set `FLOPPY_URL=https://watchmask.example.com/floppy` instead.

```bash
claude mcp add watchmask \
  --env FLOPPY_URL=https://watchmask.example.com \
  --env FLOPPY_TOKEN="$FLOPPY_TOKEN" \
  -- uv run --directory /path/to/watchmask --no-sync python -m floppy_mcp.server
```

The source workspace is installed from the shared root lock, so changes under
`mcp_server/` are available without a separate package install. Run
`uv sync --locked` again when dependency metadata or `uv.lock` changes. The
Docker exec path above stays current automatically.

## Running over HTTP (Claude on the web, desktop or phone)

```bash
FLOPPY_URL=https://watchmask.example.com \
uv run --no-sync python -m floppy_mcp.server --http --host 127.0.0.1 --port 8002
```

This serves MCP at `/mcp` over streamable HTTP, stateless with JSON
responses. The Docker image runs it for you and its nginx proxies `/mcp` to
it, so `https://watchmask.example.com/mcp` works as a Claude custom
connector; see [API and MCP](../docs/api.md#connect-claude-on-the-web-desktop-or-phone).
Set `FLOPPY_MCP_HTTP=false` on the container to leave it off.

Over HTTP there is no `FLOPPY_TOKEN`: each request must carry its own app
token as `Authorization: Bearer <token>` or `X-API-Key: <token>`, and every
API call it makes uses that token and its scopes. A request without one gets
`401` before it reaches MCP. Host-header checks are off because the server
sits behind nginx under the public host name; a DNS-rebinding page can't add
the token, so it gets nothing.

## Tools

| Tool | Purpose |
|---|---|
| `search_media` | Provider search for new media to track |
| `search_tracked_media` | Search the user's own library by title |
| `get_discover` | Personalized Discover recommendation rows |
| `get_home` | Home-page rows (continue watching, etc.) |
| `get_media` | Detail for one tracked item / season / episode |
| `list_tracked_media` | List the library, filtered by type/status |
| `track_media` | Start or update tracking (status/score/progress/dates) |
| `untrack_media` | Remove a tracked item (or season/episode) |
| `update_progress` | Increase/decrease progress by one unit |
| `log_episode_play` | Record a TV episode watch |
| `log_song_play` | Record a music listen |
| `log_podcast_play` | Record a podcast episode play |
| `list_custom_lists` | List the user's custom lists |
| `manage_list` | Create/rename/delete lists; add/remove tracked items |
| `manage_tags` | Create/rename/delete tags; tag/untag items |
| `get_history` | Day-grouped consumption timeline |
| `get_statistics` | Full statistics dashboard for a date range |
| `run_import` | Queue a one-off library import (mal/anilist/kitsu/steam) |
| `get_task_status` | Poll a background task (import, bulk play, sync, ...) |
| `manage_settings` | Read/update user preferences |
| `get_watch_options` | Can the user play a movie or show now on BingeBandit (play and resume links), and its Cinemask request status |
| `get_continue_watching` | What the user stopped part way on BingeBandit, with resume links |
| `list_requests` | The user's Cinemask requests and their status |
| `request_title` | Request a movie or show on Cinemask (default) or BingeBandit; needs the `requests:write` scope |

Every tool carries MCP annotations: `readOnlyHint` is true for the 13 tools
that only read, so an assistant can call them without asking. Tools that can
remove or overwrite something (`untrack_media`, `track_media`,
`update_progress`, `manage_list`, `manage_tags`, `manage_settings`,
`run_import`) set `destructiveHint`; the `log_*_play` tools and
`request_title` only add.

### Notes on tool contracts

- `manage_settings` accepts `{"action": "get"}` to read preferences. To update
  them, pass a `fields` object, for example
  `{"action": "update", "fields": {"rating_scale": "0-10"}}`.
  Preference names belong inside `fields`, not alongside `action`.

- `track_media` reads the title before writing. When completing an already
  tracked title, it targets the returned `Planning`/`In progress` consumption
  with the exact history PATCH route, so automatic completion does not leave a
  stale planning row. Set `new_play=true` to append a separate play; an
  untracked title is created with POST. The underlying generic POST remains an
  append operation and defaults an omitted status to `Planning`.

- **`status`** on `track_media` accepts the display names Watchmask uses in
  the UI (`"Planning"`, `"In progress"`, `"Paused"`, `"Completed"`,
  `"Dropped"`); the tool translates them to the API's numeric wire format
  internally.
- **`manage_list`**'s `add_item`/`remove_item` actions operate on already
  *tracked* media (`media_type`/`source`/`media_id`), not on raw list-row
  ids — track the item first with `track_media` if it isn't tracked yet.
- Tools return structured errors instead of raising. API errors include
  `{"error": true, "status_code": ..., "detail": ...}`. Invalid configuration
  and network failures return `{"error": true, "detail": ...}`.
- **Known upstream quirk**: `GET` on a `source=manual` media item that
  doesn't exist returns HTTP 500 instead of 404 (the generic media-detail
  view can't distinguish "not found" from other metadata-provider errors
  for sources with no provider). `track_media` already handles this
  gracefully by falling through to create-or-report-validation-errors, but
  other tools calling `get_media` on a manual id that may not exist should
  check `result.get("error")`.

## Testing

```bash
cd /path/to/watchmask
uv sync --locked --package floppy-mcp --extra dev
uv run --package floppy-mcp --extra dev --no-sync pytest mcp_server/tests/ -q
```

Tests mock the REST API with `respx` and assert each tool sends the
expected HTTP method/path/params/body — no live Watchmask instance needed
for the unit suite. They were also verified end-to-end against a running
`manage.py runserver` + Celery worker instance covering tracking, list
membership, tags, history, statistics, settings, and async task dispatch.

## Design notes

- One shared `httpx.AsyncClient` per process (`client.py`), created lazily
  on first request so `FLOPPY_URL`/`FLOPPY_TOKEN` can be set after
  import (useful in tests).
- `_call()` in `server.py` is the single place that turns REST errors into
  a structured payload — no tool duplicates that error handling.
- Not a 1:1 route mirror by design — see the plan rationale: ~15–20
  agent-shaped tools beat ~150 raw endpoint wrappers for an agent's context
  budget and decision quality.
