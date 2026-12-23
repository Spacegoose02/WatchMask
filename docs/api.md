# API and MCP server

Watchmask has a REST API at `/api/v1` and an MCP server that lets AI
assistants use your library. Both act as one Watchmask user.

## Authentication: app tokens

Create an **app token** under **Settings → Integrations → App tokens**, one
per app or device. An app token can be limited to some permissions (scopes)
and revoked on its own. Watchmask shows the secret once, when you create it.

Send the token in one of these headers:

```http
X-API-Key: <token>
Authorization: Bearer <token>
```

```bash
curl -H "X-API-Key: $WATCHMASK_TOKEN" https://watchmask.example.com/api/v1/
```

The scopes and which endpoint needs each one are described in
[API token scopes](architecture/api-scopes.md).

### The API Token in webhook URLs does not work for the API

Since v26.12.9, the **API Token** shown under Settings → Integrations (the
token in every webhook URL) no longer authenticates REST API calls. An API or
MCP client that still uses it gets `401`. Create an app token and use that
instead.

Webhooks and the ListenBrainz-compatible scrobble endpoints keep accepting
the API Token.

If you can't change a client yet, the server can allow the old behaviour with
`USER_TOKEN_API_ACCESS=True` (see
[environment variables](deployment.md#environment-variables)). This gives the
webhook token full API access, so turn it off again once your clients use app
tokens.

## API references on your server

| Path | What it is |
|---|---|
| `/api/docs/` | A read-only index of the API, served by your instance |
| `/api/openapi.yaml` | The reviewed OpenAPI contract for supported integrations and the MCP server |
| `/api/schema/` | The full schema generated from the running code, for diagnostics |

## MCP server

The Docker image includes the Watchmask MCP server, so an assistant such as
Claude Code or Claude Desktop can search, track and manage your library. With
the example Compose file (container name `floppy`):

```bash
claude mcp add watchmask \
  --env FLOPPY_TOKEN="$WATCHMASK_TOKEN" \
  -- docker exec -i -e FLOPPY_TOKEN floppy python -m floppy_mcp.server
```

`FLOPPY_TOKEN` must be an app token. The variable, module and container names
keep their old `floppy` spelling so existing setups keep working. Source
installs, other transports and the list of tools are in the
[MCP server README](../mcp_server/README.md).

### Connect Claude on the web, desktop or phone

The container also serves the MCP server at `/mcp` on the same address as the
web UI, so Claude can use Watchmask as a custom connector without Docker
access. Claude connects from Anthropic's servers, so your Watchmask must be
reachable from the internet over HTTPS, for example through your reverse
proxy or a tunnel.

1. Create an app token for Claude. Tick the permissions you want it to have.
   Add **requests:write** if Claude may request movies and shows on
   BingeBandit or Cinemask.
2. In Claude, open **Settings → Connectors → Add custom connector**.
3. Enter `https://watchmask.example.com/mcp` as the URL.
4. Choose **API key** and enter the app token. If the dialog doesn't offer
   **API key**, choose **No sign-in** and add a request header named
   `Authorization` with the value `Bearer <token>`.

The connector then works in Claude on the web, the desktop app and the
phone apps. Every call is made with that token's permissions, and revoking
the token disconnects Claude. Requests without a token get `401`. Set
`FLOPPY_MCP_HTTP=false` to turn `/mcp` off.

## Other client guides

- [FlexGet and download tools](integrations/flexget.md): read lists and report
  owned media.
- [Recommendations API](integrations/recommendations-api.md): for
  media-server plugins.
- [Tracking clients](integrations/nuvio-client-guide.md): what a third-party
  player implements to sync plays.
- [WeTrakr](integrations/wetrakr.md): sending plays out to WeTrakr.
