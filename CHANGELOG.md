# Changelog

Releases are tagged with date-based versions (`vYY.M.D`). Each tag builds and
publishes `ghcr.io/spacegoose02/watchmask` with the matching version tags plus
`:release`.

## v26.12.24

v26.12.11 and v26.12.23 have no images: v26.12.11's release build failed on
two flaky test setup steps, and v26.12.23's image push to the registry timed
out. Their changes ship here, with AI assistant access added.

### New

- The About page's release notes come from Watchmask's own GitHub releases.
- README screenshots retaken, with new BingeBandit and sign-in shots, and the
  Watchmask logo, icon and hero replace the old Floppy images.
- The docs are rewritten for Watchmask.
- AI assistants can use BingeBandit and Cinemask. Four new MCP tools,
  `get_watch_options`, `get_continue_watching`, `list_requests` and
  `request_title`, check whether a title is on your server, list where you
  left off with resume links, and request missing titles. Requests need an app
  token with the new **`requests:write`** scope.
- The container serves the MCP server over HTTP at `/mcp`, so Claude on the
  web, desktop or phone can connect to Watchmask as a custom connector without
  Docker access. Each request must carry its own app token. Set
  `FLOPPY_MCP_HTTP=false` to turn it off. See [the API docs](docs/api.md).
- New API endpoints back these tools: `/api/v1/bingebandit/titles/…`,
  `/api/v1/bingebandit/continue-watching/`, `/api/v1/bingebandit/requests/`
  and `/api/v1/cinemask/requests/`.

### Fixes

- Play, Resume and Request buttons on detail pages keep their labels on one
  line instead of being squeezed into icon-sized boxes; the row wraps when
  short of room.
- The stylesheet build now includes styles Watchmask pages already used,
  including the Resume progress bar, button borders and the Continue Watching
  play circle.
- Help, docs and bug-report links on the About, Import, Advanced, error and
  SQLite recovery pages point at Watchmask instead of Floppy, and so do the
  API contact links. The Floppy Discord link is gone.
- Watching a single episode, or completing a season, marks it watched on
  BingeBandit when **Mark titles watched on BingeBandit** is on. Before, only
  a completed movie or whole show was sent. Deleting an episode's last play,
  or moving a movie out of Completed, marks it unwatched there.
- A BingeBandit library sync that finds no titles at all, for example while
  the server is rescanning, keeps the previous index. It used to remove every
  Play button and take every title out of the Collection.

### Security

- The BingeBandit webhook's username filter matches your own BingeBandit user
  by user id once the card is connected. Your plays keep counting after you
  rename yourself on BingeBandit, and someone who takes your old username
  isn't tracked as you.

### Dependencies

- Django 5.2.20 and sqlparse 0.6.1, for published security advisories.

### Upgrade notes

- No migrations. A plain image pull is enough.

## v26.12.9

### Breaking change: API token

- The **API Token** under Settings > Integrations (the token in every webhook
  URL) no longer authenticates REST API calls. API and MCP clients that use it,
  including the Watchmask MCP server, will get 401s after upgrading. Switch them
  to an app token, which can be limited and revoked. To keep the old behaviour,
  set `USER_TOKEN_API_ACCESS=True`. Webhooks and the ListenBrainz-compatible
  scrobble endpoints keep accepting the token either way.

### Security

- Comic issue pages show the synopsis as text. A ComicVine or GCD description
  with HTML in it could run a script in the viewer's session.
- Sign in with BingeBandit links to a connected Integrations card by
  BingeBandit user id instead of username, so someone who takes over a renamed
  user's old username isn't signed in to their Watchmask account. Cards
  connected earlier learn the id at their next library sync; until then they
  still match on username.
- A BingeBandit sign-in never links itself to an admin account; admins link
  it themselves under Settings > Account.
- BingeBandit and Cinemask requests, including Sign in with BingeBandit, go
  through the same address check as other self-hosted servers: link-local and
  cloud-metadata addresses are refused, and redirects to another host stop.
  Servers on your LAN or on localhost keep working.
- A rejected BingeBandit webhook no longer logs the token it was sent with.
- BingeBandit and Cinemask webhooks are refused for deactivated users, like
  the other webhooks.
- `filelock` updated to 4.3.3 for a batch of new advisories.
- The Tailwind build tooling now uses `tar` 8.1.5 (npm override) for a batch of
  `node-tar` advisories. Only the CSS build uses it; the container doesn't.

### Polish

- The BingeBandit card warns when no webhook secret is set.
- The About page's Source Code and License links point at the Watchmask
  repository.

### Upgrade notes

- One database migration (`integrations.0069`) adds an empty BingeBandit user
  id column.

## v26.11.30

### Fixes

- Adding a new movie or show (for example from Add to List) no longer fails
  with a 500 when the database's `app_item` table has a column Watchmask
  doesn't define, such as `watch_providers_us`. A migration lets those unknown
  columns be empty so new items save.

### Security

- `virtualenv` updated to 21.15.14 for PYSEC-2026-4402.

### Upgrade notes

- One database migration (`app.0217`). On PostgreSQL it removes the NOT NULL
  rule only from `app_item` columns that Watchmask doesn't define and that have
  no default. It changes no data and does nothing on SQLite.

## v26.11.15

### New

- **Sign-in providers in Settings**: superusers can add an OpenID Connect
  provider (Tinyauth, Authelia, Pocket ID, Authentik and others) under
  Settings > Advanced, with switches for creating accounts on first sign-in
  and showing the provider on the sign-in page. Client secrets are stored
  encrypted. Providers set through `SOCIAL_PROVIDERS` and
  `SOCIALACCOUNT_PROVIDERS` keep working.
- **Link sign-ins to existing accounts**: with account creation off (the
  default), sign in with your password once, then link a provider under
  Settings > Account > Link or Unlink Sign-ins.
- **Sign in with BingeBandit**: Watchmask shows a BingeBandit link code; approve
  it on BingeBandit and you're signed in. If you already connected that
  BingeBandit server under Integrations with the same username, the first
  sign-in links your account automatically.

### Fixes (ported from upstream Floppy)

- The calendar uses only your own TV rows, so another account's paused or
  dropped show no longer hides it.
- Deleting or editing a single play is safe, and grouped movie history rows are
  marked as tracker rows.
- History caches can't republish stale days, and type-filtered history pages
  load about 6x faster on a cold scan.
- Trakt and MDBList list imports handle the same title in several library
  buckets; episode scores and list removal respect the library bucket.
- History API items include `library_media_type`, and the collection endpoint
  gains an opt-in `strict_library` flag.
- Trakt export refuses modes that would run the full import, padded provider
  names match after trimming, clearing a resume position clears it on every
  copy of the title, and the anime duplicate check only looks at your own
  items.

### Security

- Jellyfin, Seerr, gPodder and Koito now connect through a pinned transport
  that resolves the server once and sticks to that address, closing a
  DNS-rebinding gap, with a request deadline and response size limit.
- `soupsieve` updated to 4.1.1 for four advisories.

### Other

- The container image is labelled as Watchmask (title, description, Unraid
  icon), and docs, issue templates and cleanup workflows point at
  `ghcr.io/spacegoose02/watchmask` instead of the upstream image.

### Upgrade notes

- No database migrations.
- BingeBandit allows about 10 link codes per 15 minutes per IP, and all
  BingeBandit sign-ins come from the Watchmask server's address. A BingeBandit
  admin can approve a code as any BingeBandit user, so they can sign in to any
  Watchmask account linked to BingeBandit.
- If Watchmask sits behind a forward-auth gate such as Tinyauth, see
  `docs/deployment.md` for the sign-in paths to let through.

## v26.11.10

### New

- **BingeBandit lists**: turn on *Copy my BingeBandit watchlist and playlists
  into lists here* in the BingeBandit settings and the watchlist and each
  playlist get a private Watchmask list, checked every 15 minutes. Titles added
  or removed on BingeBandit are added or removed here, renamed playlists keep
  their list, and deleted playlists take their list with them. Episodes in a
  playlist add their show.

### Upgrade notes

- Runs two new database migrations (`integrations.0068` and
  `lists.0018_bingebandit_list_sync`). List sync is off until you turn it on.

## v26.11.3

### Fixed

- **Discover RSS feeds carry cover art**: each item has a `<media:thumbnail>`
  with its poster, so feed readers such as LootDen's wishlist show covers
  instead of letter placeholders. Radarr and Sonarr ignore the extra element.

## v26.11.2

### New

- **BingeBandit library chips**: library sync keeps each server library
  separately, so the Movies and TV lists get a chip per library (for example
  Movies, Kids Movies, TV Shows, Kids TV Shows).
- **Smart list `library` rule**: pick BingeBandit libraries with chips in the
  list editor. A library list shows everything in that library, watched or not.
- **BingeBandit collection**: titles on the server are marked collected and
  un-collected when they're removed. New titles are matched on TMDB, 500 per
  sync.
- **Request on BingeBandit**: a button on movie and show pages that aren't on
  the server.
- Optional push of completions back to BingeBandit, and an optional webhook
  secret that checks `X-BingeBandit-Signature`.
- **LootDen**: connect with a personal API token from the Import page (Games).
  Games sync every hour with play time summed across devices; hours only go
  up, and statuses you set by hand are kept. Matched game pages get a
  "Play on LootDen" button.

### Performance

- List pages compute the breakdown and completion only on a full page load,
  using a subquery for completion.
- Smart-list sync is chunked, and bulk collection syncs skip per-item signal
  work. The Plex collection sync is locked and rebuilds caches once.

### Upgrade notes

- Runs three new database migrations (`integrations.0065` to `0067`). They are
  safe to re-run.
- Library chips appear after the next BingeBandit library sync.

## v26.11.1 — Rebased on Floppy

Watchmask now sits on top of current [Floppy](https://github.com/dannyvfilms/Floppy)
(`latest` at 928bc40, 31 Oct 2026) instead of the 10 July snapshot it was
forked from. That brings in about 2,300 Floppy commits, including:

- A shared library-query engine that pages the media list, API, smart lists,
  list pages and Home shelves in SQL.
- New covering indexes (items by media type, Media by user and dates,
  episodes by season and date, Discover candidates, calendar events).
- SQLite tuning: per-connection cache and mmap, `IMMEDIATE` transactions,
  daily `PRAGMA optimize`, and bounded background verification at startup.
- Lists that no longer load every item to render menus or pages, and smart
  list rules evaluated in the background.
- Home renders only a warm first group and loads the rest per row.
- Statistics kept warm by a durable background sync.
- Redis cache compression and single-flight cache rebuilds.
- Bounded Celery memory, staged large imports, and many new integrations and
  sync paths (incremental watched/progress sync API, rating sync-back, MAL
  sync, Komga, Kavita, Hardcover, Kapowarr, Mylar3 and more).

### Watchmask changes carried over

- Cinemask requests and the BingeBandit integration (webhook tracking,
  history import, Play/Resume buttons, library badges, Continue Watching).
- Watchmask name and raccoon logo, docker image
  `ghcr.io/spacegoose02/watchmask`.
- HTMX polling pauses in hidden tabs; background Celery runs under `nice`.
- Board games and the standalone TV seasons section are switched off
  by default. Each user can turn them back on under Settings.

### Upgrade notes

- Back up your database first. This release runs Floppy's migrations from
  July to October (several hundred, including index builds), which can take
  a while on a large SQLite database.
- Watchmask's own integrations migrations keep their names and are joined to
  Floppy's chain by `integrations.0064_merge_watchmask_integrations`, so an
  existing Watchmask database upgrades in place.
- The background web process count and memory defaults now follow Floppy's
  host-size tiers; see `docs/deployment.md` if you had tuned
  `WEB_CONCURRENCY` or `GUNICORN_THREADS`.

## v26.10.31

### New

- **BingeBandit Play and Resume**: connected users' BingeBandit libraries are
  indexed on connect and every 6 hours. Detail pages show a Play button that
  opens the title in BingeBandit, and media cards show a badge when a title is
  in the library.
- **Continue Watching**: `playback.stop` webhooks save where a movie or episode
  stopped part way. Home lists these under Continue Watching, and the detail
  page button becomes Resume, opening BingeBandit's player at that position.

### Performance

- The Postgres connection pool now matches the gunicorn thread count, so
  requests no longer queue for a free connection, and workers no longer inherit
  the master's pool.
- The IMDB dataset refresh runs at most once a day, 10 minutes after startup,
  instead of on every restart.
- Celery workers and beat run at lower CPU priority so web requests win when
  the server is busy.
- HTMX polling pauses while the tab is hidden, and the service worker skips
  non-static requests.
- The live BingeBandit status check times out after 5 seconds.
- The nginx access log records request and upstream timings.

### Upgrade notes

- Runs one new database migration
  (`integrations.0018_bingebandit_library_resume`) on start.
- To see Play buttons and badges for an existing BingeBandit connection, wait
  for the first library index (on connect, then every 6 hours).

## v26.10.29

### New

- **BingeBandit import card**: connect a BingeBandit server from the Import
  page with an API key, pick a library, and import finished movie and episode
  plays from its history export. Imports can be scheduled like Plex's. The
  usernames saved on the card also filter the webhook, alongside `?users=`.
- The BingeBandit webhook now says what's wrong when it receives the
  Plex-style format, instead of a bare 400: set the webhook's Format to
  BingeBandit JSON.

### Fixes

- Completing a show or season no longer crashes when the provider payload is
  missing seasons, episodes or progress, and a provider error (an ID TMDB no
  longer knows, or an outage) during an import or webhook keeps the saved
  record instead of failing.
- The TV details page no longer crashes on TMDB responses without a score.
- Bulk play dates keep the chosen time of day, air-date bulk saves skip
  episodes without an air date, and music plays spread evenly when release
  dates are missing.
- The music origin filter shows country names again.
- Lint now passes in CI, and many outdated tests were brought up to date with
  the current code.

### Upgrade notes

- Runs one new database migration (`integrations.0017_bingebanditaccount`) on
  start.

## v26.10.28 — First Watchmask release

### Rebrand

- Yamtrack is now **Watchmask**, with a new raccoon logo in the sidebar, public
  header and sign-in screen, and a new favicon and PWA icon set.
- User-facing text uses the new name: page titles, the About page,
  notifications, the PWA manifest, export filenames, the ICS/TOTP issuer and
  outbound User-Agent strings.
- Internal identifiers are unchanged (`YAMTRACK_*` environment variables, the
  `/yamtrack` container paths, database names, URL names, the RSS namespace and
  import source keys), so existing data, imports and configuration keep
  working.
- The Docker image moves to `ghcr.io/spacegoose02/watchmask`. To switch an
  existing install, change the `image:` line and keep your volumes and
  environment as they are.

### New integrations

- **BingeBandit**: track progress from BingeBandit's JSON webhooks.
  `playback.start` marks items in progress, `playback.finished` marks them
  watched, and `player.*` events drive the Now Playing card. An optional
  `?users=` filter on the webhook URL limits tracking to chosen BingeBandit
  users.
- **Cinemask**: connect a Cinemask server with a full-access API key to request
  movies and shows from their detail pages, see each request's status, and add
  requests to your library as Planning. Statuses refresh every 30 minutes and
  instantly through Cinemask's `request.created` / `request.available`
  webhook, with a requester allowlist like the Jellyseerr integration.

### Upgrade notes

- Runs one new database migration (`integrations.0016_cinemask`) on start.
- This release is based on the July 2026 Yamtrack fork code. Do not point an
  install that already runs a newer upstream image (`ghcr.io/dannyvfilms/yamtrack`
  from mid-July 2026 onward) at this image: its database has migrations this
  release does not know about.
