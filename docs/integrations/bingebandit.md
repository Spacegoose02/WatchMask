# BingeBandit

[BingeBandit](https://github.com/Spacegoose02/BingeBandit) is a self-hosted
media server. Watchmask connects to it in two ways, and you can use either or
both:

- **The webhook** sends plays to Watchmask as they happen. It tracks progress
  and drives the Now Playing card and Continue Watching.
- **The connection** (server URL and API key) lets Watchmask read your
  BingeBandit libraries, history, watchlist and playlists. It adds Play and
  Resume buttons, library badges, list sync, collection sync and history
  import.

![The BingeBandit card on the Import page](../screenshots/readme/bingebandit.jpg)

## Connect your server

1. In BingeBandit, open **Account → API keys** and create a key.
2. In Watchmask, open **Settings → Import Data** and select the
   **BingeBandit** card.
3. Enter the server URL (for example `http://192.168.1.10:8484`) and the API
   key, then select **Connect BingeBandit**.

The card shows **Connected** and lists your libraries when the key works.
Watchmask indexes your BingeBandit libraries when you connect, then every
6 hours. Play buttons and library badges appear after the first index.

Servers on your LAN or on `localhost` work. Link-local and cloud-metadata
addresses are refused, and a redirect to another host stops the request.

## Track plays with the webhook

1. Copy your webhook URL from **Settings → Integrations → BingeBandit
   Integration**. It has the form
   `https://watchmask.example.com/webhook/bingebandit/<your token>`.
2. In BingeBandit, open **Settings → Webhooks** and add a webhook with that
   URL.
3. Keep the format on **BingeBandit JSON**. The Plex-style format is refused
   with a message that says so.
4. Turn on these events:

   | Event | What Watchmask does |
   |---|---|
   | `playback.start` | Marks the movie or episode in progress after 30 seconds of play |
   | `playback.finished` | Marks it watched and clears its resume point |
   | `playback.stop` | Saves where you stopped, for Continue Watching and Resume |
   | `player.play`, `player.pause`, `player.resume`, `player.stop` | Update the Now Playing card |

BingeBandit sends every user's plays to the webhook. To track only your own,
enter your BingeBandit username(s) on the Import page card (comma-separated),
or add `?users=yourname` to the webhook URL. Both filters apply. Once the
card is connected, your own BingeBandit user is matched by its user id
rather than its name, so your plays keep counting after you rename yourself,
and someone who takes your old name isn't tracked as you. Other names in the
list are matched by name.

### Webhook secret

Optional, and recommended. Set a secret on the webhook in BingeBandit, then
enter the same secret on the Import page card. Watchmask then checks the
`X-BingeBandit-Signature` header (`sha256=<HMAC of the body>`) and refuses
requests that do not match. The card warns you when no secret is set.

Webhooks for a deactivated Watchmask account are refused.

## Import your history

On the connected card, pick a library (or all libraries) and select
**Import**. Watchmask imports the finished movie and episode plays from
BingeBandit's history. You can repeat the import on a schedule with
**Import Frequency** at the top of the Import page, the same as for Plex.

## Play, Resume and Continue Watching

- A movie or show that is in your BingeBandit library gets a **Play** button
  on its Watchmask page. It opens the title in BingeBandit.
- When you stopped part way, the button becomes **Resume · 51:40** and opens
  BingeBandit's player at that position.
- **Continue Watching** on Home lists the titles you stopped part way, newest
  first, with a progress bar.
- Media cards get a badge when the title is in your BingeBandit library.
- A title that is not on the server gets a **Request on BingeBandit** button
  instead.

## Library chips and smart lists

Library sync keeps each BingeBandit library separate. The Movies and TV pages
get one filter chip per library (for example *Movies*, *Kids Movies*, *TV
Shows*). In the list editor, a smart list's **library** rule picks one or more
BingeBandit libraries. A library list shows everything in that library,
watched or not.

## Options on the card

| Option | Effect |
|---|---|
| Mark everything on the server as collected | Titles on the server are added to your Collection and removed when they leave the server. New titles are matched on TMDB, up to 500 per sync. |
| Mark titles watched on BingeBandit when I complete them here | Watching an episode, or completing a movie, season or show, in Watchmask marks it watched on BingeBandit too. Deleting an episode's last play, or moving a movie out of Completed, marks it unwatched there. Shows are never unmarked, because a show leaves Completed on its own when a new episode airs. |
| Copy my BingeBandit watchlist and playlists into lists here | Your watchlist and each playlist become a private Watchmask list, checked every 15 minutes. See below. |

### List sync

BingeBandit owns the synced lists. Titles added or removed on BingeBandit are
added or removed in Watchmask at the next sync. A renamed playlist keeps its
list, and a deleted playlist deletes its list. Episodes in a playlist add
their show. Changes you make to a synced list in Watchmask are replaced at the
next sync.

## Sign in with BingeBandit

A superuser can add **Sign in with BingeBandit** under **Settings →
Advanced** with the BingeBandit server URL. People then sign in by approving a
link code on BingeBandit, the same way a TV is signed in.

- If you already connected that BingeBandit server on the Import page, your
  first BingeBandit sign-in links to your account automatically. The link
  matches on your BingeBandit user id, not your username, so a renamed
  username can't be taken over.
- A BingeBandit sign-in never links itself to an admin account. Admins link it
  themselves under **Settings → Account → Link or Unlink Sign-ins**.
- BingeBandit allows about 10 link codes per 15 minutes per IP address, and
  every sign-in comes from the Watchmask server's address.
- A BingeBandit administrator can approve a code as any BingeBandit user, so
  they can sign in to any Watchmask account linked to BingeBandit.

More: [single sign-on](../deployment.md#single-sign-on-and-sign-in-with-bingebandit).

## Troubleshooting

- **Webhook returns 400 and says the format is wrong:** set the webhook's
  format to BingeBandit JSON.
- **Play buttons stay after a library was emptied:** Watchmask ignores a sync
  that finds no titles at all, so a server that is rescanning or lost its media
  mount doesn't remove every Play button. Disconnect and reconnect to clear the
  index on purpose.
- **No Play buttons:** wait for the first library index (on connect, then
  every 6 hours). Only movies and shows with a TMDB id can be matched.
- **Plays from other people show up:** add your username on the card or
  `?users=` to the webhook URL.
- **The card says Error:** check that the server URL is reachable from the
  Watchmask container and that the API key was not revoked.
