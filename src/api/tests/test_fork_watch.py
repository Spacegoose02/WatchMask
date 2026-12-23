# FORK: tests for the BingeBandit and Cinemask endpoints behind the MCP
# server's watch-options, continue-watching and request tools.
from http import HTTPStatus as HTTP  # noqa: N814
from unittest.mock import patch

import requests

from integrations import bingebandit, cinemask
from integrations.imports import helpers
from integrations.models import (
    BingeBanditAccount,
    BingeBanditLibraryItem,
    BingeBanditResumePoint,
    CinemaskAccount,
    CinemaskRequest,
    IntegrationToken,
)

from .base import FloppyApiTestCase


class _Base(FloppyApiTestCase):
    def connect_bingebandit(self, user=None):
        return BingeBanditAccount.objects.create(
            user=user or self.user1,
            base_url="http://bb.local",
            api_key=helpers.encrypt("bb_key"),
        )

    def connect_cinemask(self, user=None):
        return CinemaskAccount.objects.create(
            user=user or self.user1,
            base_url="http://cinemask.local",
            api_key=helpers.encrypt("cmk_key"),
            add_to_tracking=False,
        )


class BingeBanditTitleTests(_Base):
    """GET bingebandit/titles/<media_type>/<tmdb_id>/."""

    def test_not_connected(self):
        response = self.client.get(
            "/api/v1/bingebandit/titles/movie/701/",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.OK)
        self.assertEqual(response.json(), {"connected": False})

    def test_title_on_the_server_with_a_resume_point(self):
        self.connect_bingebandit()
        for library in ("Movies", "Kids Movies"):
            BingeBanditLibraryItem.objects.create(
                user=self.user1,
                media_type="movie",
                tmdb_id="701",
                item_id=42,
                library_name=library,
            )
        BingeBanditResumePoint.objects.create(
            user=self.user1,
            media_type="movie",
            tmdb_id="701",
            item_id=42,
            title="Movie 1",
            position_seconds=3100,
            duration_seconds=7200,
        )
        # Another user's library says nothing about this user's.
        BingeBanditLibraryItem.objects.create(
            user=self.user2,
            media_type="movie",
            tmdb_id="702",
            item_id=7,
        )

        body = self.client.get(
            "/api/v1/bingebandit/titles/movie/701/",
            **self.auth_headers,
        ).json()

        self.assertTrue(body["on_server"])
        self.assertEqual(body["libraries"], ["Kids Movies", "Movies"])
        self.assertEqual(body["url"], "http://bb.local/item/42")
        self.assertEqual(body["play_url"], "http://bb.local/play/42")
        self.assertEqual(body["resume"]["resume_url"], "http://bb.local/play/42?t=3100")
        self.assertEqual(body["resume"]["position_seconds"], 3100)

        missing = self.client.get(
            "/api/v1/bingebandit/titles/movie/702/",
            **self.auth_headers,
        ).json()
        self.assertFalse(missing["on_server"])
        self.assertIsNone(missing["play_url"])
        self.assertIsNone(missing["resume"])

    def test_rejects_other_media_types(self):
        response = self.client.get(
            "/api/v1/bingebandit/titles/anime/701/",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.BAD_REQUEST)


class BingeBanditContinueWatchingTests(_Base):
    """GET bingebandit/continue-watching/."""

    def test_lists_resume_points(self):
        self.connect_bingebandit()
        BingeBanditResumePoint.objects.create(
            user=self.user1,
            media_type="tv",
            tmdb_id="1001",
            item_id=99,
            title="TV Show 1",
            season_number=1,
            episode_number=3,
            position_seconds=600,
            duration_seconds=2700,
        )
        body = self.client.get(
            "/api/v1/bingebandit/continue-watching/",
            **self.auth_headers,
        ).json()
        self.assertTrue(body["connected"])
        self.assertEqual(len(body["results"]), 1)
        entry = body["results"][0]
        self.assertEqual((entry["season_number"], entry["episode_number"]), (1, 3))
        self.assertEqual(entry["resume_url"], "http://bb.local/play/99?t=600")

    def test_not_connected(self):
        body = self.client.get(
            "/api/v1/bingebandit/continue-watching/",
            **self.auth_headers,
        ).json()
        self.assertEqual(body, {"connected": False, "results": []})


class BingeBanditRequestTests(_Base):
    """POST bingebandit/requests/."""

    def test_not_connected_is_a_conflict(self):
        response = self.client.post(
            "/api/v1/bingebandit/requests/",
            {"media_type": "movie", "tmdb_id": "701"},
            format="json",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.CONFLICT)

    @patch.object(bingebandit.BingeBanditClient, "request_title", return_value={})
    def test_sends_the_title_from_the_item(self, request_title):
        self.connect_bingebandit()
        response = self.client.post(
            "/api/v1/bingebandit/requests/",
            {"media_type": "movie", "tmdb_id": "701"},
            format="json",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.CREATED)
        args, kwargs = request_title.call_args
        self.assertEqual(args, ("movie", "701", "Movie 1"))
        self.assertEqual(kwargs["poster"], "https://example.com/movie-1.jpg")

    @patch.object(
        bingebandit.BingeBanditClient,
        "request_title",
        side_effect=bingebandit.BingeBanditError("Requests are off."),
    )
    def test_refusal_is_a_bad_gateway(self, _request_title):
        self.connect_bingebandit()
        response = self.client.post(
            "/api/v1/bingebandit/requests/",
            {"media_type": "movie", "tmdb_id": "701"},
            format="json",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.BAD_GATEWAY)
        self.assertEqual(response.json()["detail"], "Requests are off.")

    @patch(
        "integrations.bingebandit.send_to_self_hosted",
        side_effect=requests.ConnectionError("http://10.0.0.5:8484 refused"),
    )
    def test_unreachable_server_hides_its_address(self, _send):
        self.connect_bingebandit()
        response = self.client.post(
            "/api/v1/bingebandit/requests/",
            {"media_type": "movie", "tmdb_id": "701"},
            format="json",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.BAD_GATEWAY)
        self.assertNotIn("10.0.0.5", response.json()["detail"])
        self.assertIn("Could not reach BingeBandit", response.json()["detail"])

    def test_needs_requests_write(self):
        self.connect_bingebandit()
        _token, raw = IntegrationToken.generate(
            user=self.user1,
            name="reader",
            scopes=["catalog:read", "progress:read"],
        )
        response = self.client.post(
            "/api/v1/bingebandit/requests/",
            {"media_type": "movie", "tmdb_id": "701"},
            format="json",
            HTTP_X_API_KEY=raw,
        )
        self.assertEqual(response.status_code, HTTP.FORBIDDEN)
        allowed = self.client.get(
            "/api/v1/bingebandit/titles/movie/701/",
            HTTP_X_API_KEY=raw,
        )
        self.assertEqual(allowed.status_code, HTTP.OK)


class CinemaskRequestsTests(_Base):
    """GET and POST cinemask/requests/."""

    def test_lists_and_filters_requests(self):
        self.connect_cinemask()
        for request_id, tmdb_id, status in ((1, "701", "available"), (2, "702", "pending")):
            CinemaskRequest.objects.create(
                user=self.user1,
                request_id=request_id,
                media_type="movie",
                tmdb_id=tmdb_id,
                status=status,
            )
        everything = self.client.get(
            "/api/v1/cinemask/requests/",
            **self.auth_headers,
        ).json()
        self.assertTrue(everything["connected"])
        self.assertEqual([row["request_id"] for row in everything["results"]], [2, 1])

        one = self.client.get(
            "/api/v1/cinemask/requests/?media_type=movie&tmdb_id=701",
            **self.auth_headers,
        ).json()
        self.assertEqual([row["status"] for row in one["results"]], ["available"])

        other_user = self.client.get(
            "/api/v1/cinemask/requests/",
            **self.auth_headers2,
        ).json()
        self.assertEqual(other_user, {"connected": False, "results": []})

    @patch.object(
        cinemask.CinemaskClient,
        "create_request",
        return_value={"id": 9, "kind": "movie", "tmdbId": 701, "title": "Movie 1"},
    )
    def test_request_is_saved(self, create_request):
        self.connect_cinemask()
        response = self.client.post(
            "/api/v1/cinemask/requests/",
            {"media_type": "movie", "tmdb_id": "701"},
            format="json",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.CREATED)
        create_request.assert_called_once_with("movie", "701")
        self.assertEqual(response.json()["status"], "pending")
        self.assertTrue(
            CinemaskRequest.objects.filter(user=self.user1, request_id=9).exists(),
        )

    def test_not_connected_is_a_conflict(self):
        response = self.client.post(
            "/api/v1/cinemask/requests/",
            {"media_type": "tv", "tmdb_id": "1001"},
            format="json",
            **self.auth_headers,
        )
        self.assertEqual(response.status_code, HTTP.CONFLICT)
