# Feature tour

Watchmask tracks everything you watch, read, play and listen to in one
library. This page lists what it does and where to find each part in the app.
For setup, see [installation](install.md) and the
[deployment reference](deployment.md).

## Media types

Movies, TV shows (with seasons and episodes), anime, manga, books, comics,
games, board games, music, podcasts and videos. Each type has its own pages,
progress and ratings.

Board games and the standalone TV seasons section are off by default. Each
person can turn them on under **Settings → Sidebar**.

## Home

![Home with Continue Watching and In Progress rows](screenshots/readme/home.jpg)

- **Continue Watching** shows movies and episodes you stopped part way in
  BingeBandit. Select a poster to resume at the same position.
  See [BingeBandit](integrations/bingebandit.md).
- **In Progress** rows show what you are in the middle of. Shows that are
  behind get a **Next ep** badge.
- **Planning** rows show what you want to start next.
- Choose and order the rows under **Settings → Home Screen**.

## Detail pages

![A movie detail page with a Play button for BingeBandit](screenshots/readme/details.jpg)

Each title has a page with artwork, ratings from the providers and from you,
cast and crew, related titles, your history and your collection copies.

- **Check-in** logs a play now. The arrow next to it logs a play on another
  date, or several plays at once.
- **Play** or **Resume** opens the title in BingeBandit, when it is in your
  BingeBandit library.
- **Request** sends a request to Cinemask or BingeBandit, when the title is
  not on your server yet. See [Cinemask](integrations/cinemask.md).
- The icon buttons add tags, notes and lists, and refresh the metadata.

## History and Statistics

![Statistics with hours, streaks and charts](screenshots/readme/statistics.jpg)

- **History** lists every play by day. Plays from connected servers are
  added for you.
- **Statistics** shows hours by media type, your active days and hours,
  streaks, top people and a comparison with an earlier period. Statistics
  update in the background, so a new play can take a moment to appear.

## Lists

![Lists page](screenshots/readme/lists.jpg)

- Private lists, public lists with a shareable page and RSS feed, and
  collaborative lists.
- **Smart lists** fill themselves from rules: media type, status, genre,
  rating, tags and more. The `library` rule picks titles from chosen
  BingeBandit libraries.
- Lists can be copied from Trakt, MDBList, WeTrakr and BingeBandit. A
  BingeBandit watchlist and each playlist become private lists that stay in
  step with BingeBandit.

## Collection

![Collection page](screenshots/readme/collection.jpg)

Record the copies you own: format (Blu-ray, DVD, digital), resolution, HDR,
audio and your own custom fields. Plex and BingeBandit can mark the titles on
your server as collected for you.

## Calendar

![Calendar of upcoming releases](screenshots/readme/calendar.jpg)

The calendar shows new episodes and releases for everything you track, unless
it is paused or dropped. Notifications for new releases are set under
**Settings → Notifications**. A calendar feed (ICS) is available for other
calendar apps.

## Discover

Discover rows learn from what you rate and finish. Requests can go to Seerr,
Cinemask or BingeBandit from the title page.

## Install on your phone

<a name="installing-floppy-on-your-phone"></a>

Watchmask is a web app that you can add to your home screen. It then opens
full screen, like an installed app. Your server must be served over HTTPS for
the install option to show.

- **iPhone and iPad (Safari):** open Watchmask, tap **Share**, then **Add to
  Home Screen**.
- **Android (Chrome):** open Watchmask, open the **⋮** menu, then tap
  **Install app** or **Add to Home screen**.
- **Desktop (Chrome or Edge):** select the install icon in the address bar.

If you do not see an install option, open Watchmask in the full browser and
not in an in-app browser (for example, a link opened inside a chat app).
Tracking still needs a connection to your Watchmask server.

![Watchmask on a phone](screenshots/readme/mobile.jpg)

## Importing your history

<a name="import-overview"></a>

Open **Settings → Import Data**. Each card is one source. Some read a file you
upload, some connect to a server or account, and some can repeat on a schedule
(**Import Frequency** at the top of the page).

| Kind | Sources |
|---|---|
| Media servers | Plex, BingeBandit, Stremio, Radarr and Sonarr (owned media) |
| Trackers | Trakt, SIMKL, TV Time, IMDb, MDBList, WeTrakr, MyAnimeList, AniList, Kitsu, MangaBaka |
| Reading | Goodreads, StoryGraph, Hardcover, Audiobookshelf, Kavita, Komga, KOReader, Storyteller, Mylar3, Kapowarr, CLZ |
| Games | Steam, PlayStation, Xbox, Playnite, Grouvee, HowLongToBeat, LootDen |
| Listening | Pocket Casts, gPodder, Last.fm, Koito |
| Video | YouTube (Google Takeout) |
| Backups | Watchmask CSV, Yamtrack CSV, Import Template |

Jellyfin, Emby and Plex can also send plays as they happen by webhook. The
webhook URLs are under **Settings → Integrations**.

The **Active Periodic Imports** and **Import History** sections show what is
scheduled and what ran.

### Watchmask and Yamtrack CSV files

<a name="csv-import-floppy--yamtrack-format"></a>

**Settings → Export Data** writes a CSV backup of your media, lists,
collection and tags. Import it on the **Watchmask** card of the Import page.
Floppy backups use the same format. Import a CSV export from Yamtrack on the
**Yamtrack** card.

Each row has a `row_type` column, the item columns (`media_id`, `source`,
`media_type`, `title`, `image`, `season_number`, `episode_number`, ...) and
the tracking columns (`status`, `score`, `progress`, `start_date`, `end_date`,
`notes`, ...). Rows for lists, collection copies and tags use their own
columns in the same file. To write a file by hand, download the starter file
from the **Import Template** card and fill it in.

## Accounts and sign-in

![Sign-in page with BingeBandit and Tinyauth buttons](screenshots/readme/signin.jpg)

- Several people can use one server. Each person has a private library.
- Superusers add sign-in providers under **Settings → Advanced**: any OpenID
  Connect provider (Tinyauth, Authelia, Pocket ID, Authentik and others) and
  **Sign in with BingeBandit**.
- Link a provider to your account under **Settings → Account → Link or
  Unlink Sign-ins**.
- Watchmask can sit behind a forward-auth gate such as Tinyauth.

Details: [single sign-on](deployment.md#single-sign-on-and-sign-in-with-bingebandit).

## For developers and tools

- A REST API at `/api/v1` and an MCP server for AI assistants. See
  [API and MCP](api.md).
- Download tools can read lists and report owned media:
  [FlexGet guide](integrations/flexget.md).
- Media-server plugins can ask for recommendations:
  [recommendations API](integrations/recommendations-api.md).
