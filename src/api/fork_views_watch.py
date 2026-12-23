# FORK: where to watch a movie or show — BingeBandit Play/Resume links,
# Continue Watching, and BingeBandit/Cinemask requests. These mirror the
# buttons on a detail page so an AI assistant (see mcp_server/) can answer
# "can I watch this now?" and ask for a missing title. URL wiring lives in
# fork_urls.py.
import logging
from http import HTTPStatus as HTTP  # noqa: N814

import requests
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import views as drf_views
from rest_framework.response import Response

from integrations import bingebandit, cinemask
from integrations.models import (
    BingeBanditLibraryItem,
    BingeBanditResumePoint,
    CinemaskRequest,
)

logger = logging.getLogger(__name__)

_NOT_CONNECTED = {
    "bingebandit": "BingeBandit isn't connected. Connect it under Settings → Import Data.",
    "cinemask": "Cinemask isn't connected. Connect it under Settings → Integrations.",
}

_MEDIA_TYPE_PARAM = OpenApiParameter(
    "media_type",
    str,
    OpenApiParameter.PATH,
    enum=["movie", "tv"],
)
_REQUEST_BODY = {
    "application/json": {
        "type": "object",
        "required": ["media_type", "tmdb_id"],
        "properties": {
            "media_type": {"type": "string", "enum": ["movie", "tv"]},
            "tmdb_id": {"type": "string", "description": "The movie's or show's TMDB id."},
        },
    },
}
_RESUME_SCHEMA = {
    "type": "object",
    "properties": {
        "media_type": {"type": "string"},
        "tmdb_id": {"type": "string"},
        "title": {"type": "string"},
        "season_number": {"type": "integer", "nullable": True},
        "episode_number": {"type": "integer", "nullable": True},
        "episode_title": {"type": "string"},
        "position_seconds": {"type": "integer"},
        "duration_seconds": {"type": "integer"},
        "resume_url": {"type": "string"},
        "updated_at": {"type": "string", "format": "date-time"},
    },
}
_CINEMASK_REQUEST_SCHEMA = {
    "type": "object",
    "properties": {
        "request_id": {"type": "integer"},
        "media_type": {"type": "string"},
        "tmdb_id": {"type": "string"},
        "title": {"type": "string"},
        "status": {
            "type": "string",
            "enum": ["pending", "approved", "declined", "available"],
        },
        "updated_at": {"type": "string", "format": "date-time"},
    },
}
_ERROR_SCHEMA = {"type": "object", "properties": {"detail": {"type": "string"}}}


def _target(data):
    """Return (media_type, tmdb_id) from a body or query, or None if invalid."""
    media_type = str(data.get("media_type") or "")
    tmdb_id = str(data.get("tmdb_id") or "").strip()
    if media_type not in bingebandit.KIND_BY_MEDIA_TYPE or not tmdb_id.isdigit():
        return None
    return media_type, tmdb_id


def _refused(service, exc):
    """Return a 502 with the server's reason, without connection internals.

    The client's own messages (a revoked key, a title already on the server,
    Cinemask's reason) are written for people. A network failure's text can
    name internal addresses, so only the log gets it.
    """
    if isinstance(exc.__cause__, requests.RequestException):
        logger.warning("%s request failed: %s", service, exc)
        detail = f"Could not reach {service}. Check that it is running."
    else:
        detail = exc.args[0] if exc.args else f"{service} refused the request."
    return Response({"detail": detail}, status=HTTP.BAD_GATEWAY)


def _bad_target():
    return Response(
        {"detail": "media_type must be movie or tv, and tmdb_id a TMDB id."},
        status=HTTP.BAD_REQUEST,
    )


def _resume(account, point):
    return {
        "media_type": point.media_type,
        "tmdb_id": point.tmdb_id,
        "title": point.title,
        "season_number": point.season_number,
        "episode_number": point.episode_number,
        "episode_title": point.episode_title,
        "position_seconds": point.position_seconds,
        "duration_seconds": point.duration_seconds,
        "resume_url": account.play_url(point.item_id, point.position_seconds),
        "updated_at": point.updated_at.isoformat(),
    }


def _cinemask_request(row):
    return {
        "request_id": row.request_id,
        "media_type": row.media_type,
        "tmdb_id": row.tmdb_id,
        "title": row.title,
        "status": row.status,
        "updated_at": row.updated_at.isoformat(),
    }


# /api/v1/bingebandit/titles/<media_type>/<tmdb_id>/
class BingeBanditTitleView(drf_views.APIView):
    """Whether a movie or show can be played on the user's BingeBandit server."""

    @extend_schema(
        description=(
            "Report whether a movie or show is in the user's BingeBandit "
            "libraries, with a link to it, and where they stopped if they "
            "watched part of it. `connected` is false, with no other fields, "
            "when BingeBandit isn't connected. Reads Watchmask's library index, "
            "which is refreshed every 6 hours, so a title added since can be "
            "missing."
        ),
        parameters=[_MEDIA_TYPE_PARAM],
        responses={
            200: {
                "type": "object",
                "properties": {
                    "connected": {"type": "boolean"},
                    "media_type": {"type": "string"},
                    "tmdb_id": {"type": "string"},
                    "on_server": {"type": "boolean"},
                    "libraries": {"type": "array", "items": {"type": "string"}},
                    "url": {"type": "string", "nullable": True},
                    "play_url": {"type": "string", "nullable": True},
                    "resume": {**_RESUME_SCHEMA, "nullable": True},
                },
            },
            400: _ERROR_SCHEMA,
        },
    )
    def get(self, request, media_type, tmdb_id):
        """Return the title's BingeBandit availability and resume point."""
        target = _target({"media_type": media_type, "tmdb_id": tmdb_id})
        if not target:
            return _bad_target()
        account = getattr(request.user, "bingebandit_account", None)
        if not account:
            return Response({"connected": False}, status=HTTP.OK)
        media_type, tmdb_id = target

        rows = list(
            BingeBanditLibraryItem.objects.filter(
                user=request.user,
                media_type=media_type,
                tmdb_id=tmdb_id,
            ).values_list("item_id", "library_name"),
        )
        point = BingeBanditResumePoint.objects.filter(
            user=request.user,
            media_type=media_type,
            tmdb_id=tmdb_id,
        ).first()
        item_id = rows[0][0] if rows else None
        return Response(
            {
                "connected": True,
                "media_type": media_type,
                "tmdb_id": tmdb_id,
                "on_server": bool(rows),
                "libraries": sorted({name for _id, name in rows if name}),
                "url": account.item_url(item_id) if item_id else None,
                "play_url": account.play_url(item_id) if item_id else None,
                "resume": _resume(account, point) if point else None,
            },
            status=HTTP.OK,
        )


# /api/v1/bingebandit/continue-watching/
class BingeBanditContinueWatchingView(drf_views.APIView):
    """Movies and shows the user stopped part way on BingeBandit."""

    @extend_schema(
        description=(
            "List the movies and shows the user stopped part way on "
            "BingeBandit, newest first, with links that resume playback. The "
            "same list as Continue Watching on Home. `connected` is false, "
            "with an empty list, when BingeBandit isn't connected."
        ),
        responses={
            200: {
                "type": "object",
                "properties": {
                    "connected": {"type": "boolean"},
                    "results": {"type": "array", "items": _RESUME_SCHEMA},
                },
            },
        },
    )
    def get(self, request):
        """Return the user's BingeBandit resume points."""
        account = getattr(request.user, "bingebandit_account", None)
        if not account:
            return Response({"connected": False, "results": []}, status=HTTP.OK)
        return Response(
            {
                "connected": True,
                "results": [
                    _resume(account, entry["point"])
                    for entry in bingebandit.continue_watching(request.user)
                ],
            },
            status=HTTP.OK,
        )


# /api/v1/bingebandit/requests/
class BingeBanditRequestView(drf_views.APIView):
    """Ask the user's BingeBandit server to add a movie or show."""

    @extend_schema(
        description=(
            "Ask the BingeBandit server's admin to add a movie or show, the "
            "same as Request on BingeBandit on a detail page. Returns 409 when "
            "BingeBandit isn't connected and 502 when BingeBandit refuses."
        ),
        request=_REQUEST_BODY,
        responses={
            201: {
                "type": "object",
                "properties": {
                    "requested": {"type": "boolean"},
                    "media_type": {"type": "string"},
                    "tmdb_id": {"type": "string"},
                },
            },
            400: _ERROR_SCHEMA,
            409: _ERROR_SCHEMA,
            502: _ERROR_SCHEMA,
        },
    )
    def post(self, request):
        """Send the request to BingeBandit."""
        target = _target(request.data)
        if not target:
            return _bad_target()
        account = getattr(request.user, "bingebandit_account", None)
        if not account:
            return Response(
                {"detail": _NOT_CONNECTED["bingebandit"]},
                status=HTTP.CONFLICT,
            )
        media_type, tmdb_id = target
        try:
            bingebandit.request_title(account, media_type, tmdb_id)
        except bingebandit.BingeBanditError as exc:
            return _refused("BingeBandit", exc)
        return Response(
            {"requested": True, "media_type": media_type, "tmdb_id": tmdb_id},
            status=HTTP.CREATED,
        )


# /api/v1/cinemask/requests/
class CinemaskRequestsView(drf_views.APIView):
    """The user's Cinemask requests, and sending a new one."""

    @extend_schema(
        description=(
            "List the user's Cinemask requests with their last known status, "
            "newest first. Pass media_type and tmdb_id to check one title. "
            "Statuses are refreshed every 30 minutes, or at once when the "
            "Cinemask webhook is set up. `connected` is false, with an empty "
            "list, when Cinemask isn't connected."
        ),
        parameters=[
            OpenApiParameter("media_type", str, enum=["movie", "tv"]),
            OpenApiParameter("tmdb_id", str),
        ],
        responses={
            200: {
                "type": "object",
                "properties": {
                    "connected": {"type": "boolean"},
                    "results": {"type": "array", "items": _CINEMASK_REQUEST_SCHEMA},
                },
            },
            400: _ERROR_SCHEMA,
        },
    )
    def get(self, request):
        """Return the user's Cinemask requests."""
        rows = CinemaskRequest.objects.filter(user=request.user)
        if request.query_params.get("media_type") or request.query_params.get("tmdb_id"):
            target = _target(request.query_params)
            if not target:
                return _bad_target()
            rows = rows.filter(media_type=target[0], tmdb_id=target[1])
        return Response(
            {
                "connected": bool(getattr(request.user, "cinemask_account", None)),
                "results": [
                    _cinemask_request(row) for row in rows.order_by("-request_id")[:100]
                ],
            },
            status=HTTP.OK,
        )

    @extend_schema(
        description=(
            "Request a movie or show on Cinemask, the same as Request on a "
            "detail page. Cinemask returns the open request instead of making "
            "a duplicate. Adds the title to the library as Planning when that "
            "Cinemask setting is on. Returns 409 when Cinemask isn't connected "
            "and 502 when Cinemask refuses."
        ),
        request=_REQUEST_BODY,
        responses={
            201: _CINEMASK_REQUEST_SCHEMA,
            400: _ERROR_SCHEMA,
            409: _ERROR_SCHEMA,
            502: _ERROR_SCHEMA,
        },
    )
    def post(self, request):
        """Send the request to Cinemask."""
        target = _target(request.data)
        if not target:
            return _bad_target()
        account = getattr(request.user, "cinemask_account", None)
        if not account:
            return Response(
                {"detail": _NOT_CONNECTED["cinemask"]},
                status=HTTP.CONFLICT,
            )
        try:
            row = cinemask.send_request(account, *target)
        except cinemask.CinemaskError as exc:
            return _refused("Cinemask", exc)
        if row is None:
            return Response(
                {"detail": "Cinemask accepted the request but didn't return it."},
                status=HTTP.BAD_GATEWAY,
            )
        return Response(_cinemask_request(row), status=HTTP.CREATED)
