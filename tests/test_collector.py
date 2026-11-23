import copy
import io
import logging
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx

from collector.client import CollectionFailure, collect, next_page
from collector.normalize import InvalidFeed, normalize
from db.store import BudgetUnavailable


def event(source_id="test.example/1"):
    return {"id": source_id, "status": "ACTIVE", "headline": "Synthetic road advisory for tests",
            "event_type": "INCIDENT", "event_subtypes": ["Disabled vehicle"],
            "severity": "UNKNOWN", "updated": "2026-11-22T19:00:00Z",
            "roads": [{"name": "I-80", "state": "SOME_LANES_CLOSED"}],
            "geography": {"type": "Point", "coordinates": [-122.3, 37.8]}}


def page(events, offset=0, next_url=None):
    return {"events": events, "pagination": {"offset": offset, "next_url": next_url}}


class Session:
    def __init__(self, budget=45):
        self.attempts, self.budget, self.until = 0, budget, None

    def reserve_attempt(self):
        if self.attempts >= self.budget:
            raise BudgetUnavailable()
        self.attempts += 1

    def cooldown(self, until):
        self.until = until


class CollectorTests(unittest.TestCase):
    def client(self, handler):
        client = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(client.close)
        return client

    def test_disabled_vehicle_is_not_invented_as_collision(self):
        self.assertEqual(normalize(event())["item"]["type"], "other")
        collision = event(); collision["event_subtypes"] = ["Two vehicle accident"]
        self.assertEqual(normalize(collision)["item"]["type"], "collision")

    def test_closed_road_and_severe_are_preserved(self):
        closed = event(); closed["roads"][0]["state"] = "CLOSED"; closed["severity"] = "SEVERE"
        item = normalize(closed)["item"]
        self.assertEqual((item["type"], item["severity"]), ("closure", "severe"))
        self.assertNotIn("/", item["id"])

    def test_geometry_representative_is_first_point_and_all_points_validated(self):
        line = event(); line["geography"] = {"type": "LineString", "coordinates": [[-122, 37], [-121, 38]]}
        item = normalize(line)["item"]
        self.assertEqual((item["latitude"], item["longitude"]), (37, -122))
        line["geography"]["coordinates"][1][1] = 999
        with self.assertRaises(InvalidFeed): normalize(line)

    def test_naive_source_timestamp_rejected(self):
        raw = event(); raw["updated"] = "2026-11-22T19:00:00"
        with self.assertRaises(InvalidFeed): normalize(raw)

    def test_multiple_pages_and_identical_duplicates(self):
        requests = []
        def handler(request):
            requests.append(request)
            if request.url.params["offset"] == "0":
                return httpx.Response(200, json=page([event()], next_url="/traffic/events/?offset=1&limit=1&api_key=ignored"))
            return httpx.Response(200, json=page([event(), event("test.example/2")], offset=1))
        session = Session()
        records = collect("synthetic-test-secret", session, self.client(handler))
        self.assertEqual(len(records), 2)
        self.assertEqual(session.attempts, 2)
        self.assertTrue(all(r.url.scheme == "https" and r.url.host == "api.511.org" for r in requests))
        self.assertEqual(requests[1].url.params["api_key"], "synthetic-test-secret")

    def test_partial_or_conflicting_feed_does_not_return_publishable_snapshot(self):
        for second in [{"error": "provider unavailable"}, page([dict(event(), headline="changed mid-pagination")], offset=1)]:
            def handler(request):
                data = page([event()], next_url="/traffic/events/?offset=1&limit=1") if request.url.params["offset"] == "0" else second
                return httpx.Response(200, json=data)
            with self.subTest(second=second), self.assertRaises(CollectionFailure) as result:
                collect("synthetic-test-secret", Session(), self.client(handler))
            self.assertEqual(result.exception.code, "invalid_feed")

    def test_empty_complete_feed_is_valid(self):
        self.assertEqual(collect("synthetic", Session(), self.client(lambda r: httpx.Response(200, json=page([])))), [])

    def test_off_host_or_looping_pagination_is_rejected(self):
        for url in ["https://example.com/traffic/events?offset=1&limit=1", "/traffic/events?offset=0&limit=1", "/other?offset=1&limit=1"]:
            with self.subTest(url=url), self.assertRaises(InvalidFeed): next_page(url, 0)

    def test_budget_includes_every_retry(self):
        sent = []
        def handler(request):
            sent.append(request)
            return httpx.Response(503)
        session = Session(budget=2)
        with self.assertRaises(CollectionFailure) as result:
            collect("synthetic", session, self.client(handler), sleep=lambda _: None)
        self.assertEqual((result.exception.code, session.attempts, len(sent)), ("budget_exhausted", 2, 2))

    def test_retry_after_persists_cooldown_without_sleeping(self):
        session = Session()
        with self.assertRaises(CollectionFailure) as result:
            collect("synthetic", session, self.client(lambda r: httpx.Response(429, headers={"Retry-After": "900"})), sleep=lambda _: self.fail("must not sleep"))
        self.assertEqual(result.exception.code, "rate_limited")
        self.assertGreater(session.until, datetime.now(timezone.utc)+timedelta(minutes=14))
        self.assertEqual(session.attempts, 1)

    def test_auth_redirect_and_malformed_json_fail_safely(self):
        for response, expected in [(httpx.Response(401), "provider_auth_rejected"), (httpx.Response(302, headers={"Location": "http://example.com"}), "provider_http_error"), (httpx.Response(200, content=b"not-json"), "invalid_feed")]:
            with self.subTest(expected=expected), self.assertRaises(CollectionFailure) as result:
                collect("synthetic-test-secret", Session(), self.client(lambda r: response))
            self.assertEqual(str(result.exception), expected)
            self.assertNotIn("synthetic-test-secret", str(result.exception))

    def test_http_logs_do_not_expose_query_token(self):
        output = io.StringIO(); handler = logging.StreamHandler(output)
        logger = logging.getLogger("httpx"); logger.addHandler(handler)
        self.addCleanup(logger.removeHandler, handler)
        collect("synthetic-test-secret", Session(), self.client(lambda r: httpx.Response(200, json=page([]))))
        self.assertNotIn("synthetic-test-secret", output.getvalue())
