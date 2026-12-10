# Cinemask

Connect a Cinemask server to request movies and shows from their Watchmask
pages, see each request's status, and add your requests to Watchmask as
Planning.

## Connect

1. In Cinemask, open **Account → API keys** and create a **full-access** key.
   Read-only keys can't send requests. Requests are made as the Cinemask user
   who owns the key.
2. In Watchmask, open **Settings → Integrations → Cinemask Integration**.
3. Enter the Cinemask server URL and the key (it starts with `cmk_`), then
   select **Connect Cinemask**.

Cinemask uses the same address check as other self-hosted servers. Servers on
your LAN or on `localhost` work. Link-local and cloud-metadata addresses are
refused, and a redirect to another host stops the request.

## Request a title

Movie and show pages get a **Request** button when the title is not
requested yet. After you request it, the button shows the request's status:
*Requested*, *Approved*, *Declined* or *Available*.

## Keep statuses up to date

Watchmask checks your requests every 30 minutes. Select **Sync now** on the
card to check at once. For instant updates, add the webhook:

1. In Cinemask, open **Settings → API and webhooks** and tick **Send webhook
   events**.
2. Set the URL to the one shown on the Watchmask card. It has the form
   `https://watchmask.example.com/webhook/cinemask/<your token>`.
3. Choose the `request.created` and `request.available` events and select
   **Save and send a test**.

Webhooks for a deactivated Watchmask account are refused.

## Settings

| Setting | Effect |
|---|---|
| Add requested movies and shows to Watchmask as Planning | New requests are added to your library with the Planning status. |
| Other Cinemask requesters to add | Your own requests are always added. The webhook covers the whole Cinemask server, so leave this blank to add everyone's requests, or list the usernames whose requests you want (comma-separated). |

Disconnecting removes the key and the request statuses from Watchmask. It
does not delete your requests on Cinemask or the titles already added to your
library.
