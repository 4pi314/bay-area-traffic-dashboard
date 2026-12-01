"""Fixed-host HTTPS client. Credential-bearing URLs and exceptions never escape."""

import logging
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlsplit

import httpx

from collector.normalize import InvalidFeed, normalize
from db.store import BudgetUnavailable

# httpx's INFO request log includes query strings. Never allow that for this client.
logging.getLogger("httpx").setLevel(logging.CRITICAL)
logging.getLogger("httpcore").setLevel(logging.CRITICAL)
ENDPOINT = "https://api.511.org/traffic/events"


class CollectionFailure(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def next_page(value, previous_offset):
    if not isinstance(value, str):
        raise InvalidFeed()
    parsed = urlsplit(value)
    if parsed.scheme not in {"", "http", "https"} or parsed.netloc not in {"", "api.511.org"} or parsed.path.rstrip("/") != "/traffic/events" or parsed.fragment:
        raise InvalidFeed()
    params = parse_qs(parsed.query)
    try:
        offset, limit = int(params["offset"][0]), int(params["limit"][0])
    except (KeyError, ValueError, IndexError):
        raise InvalidFeed() from None
    if offset <= previous_offset or not 1 <= limit <= 10000:
        raise InvalidFeed()
    # Ignore every other field, especially an upstream api_key. Never follow its URL.
    return offset, limit


def retry_deadline(value):
    now = datetime.now(timezone.utc)
    try:
        return now + timedelta(seconds=max(1, int(value)))
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = parsedate_to_datetime(value)
            if parsed.tzinfo:
                return max(now+timedelta(seconds=1), parsed)
        except (TypeError, ValueError, OverflowError):
            pass
    return now + timedelta(minutes=2)


def request_page(client, token, session, offset, limit, sleep=time.sleep):
    for attempt in range(3):
        session.reserve_attempt()
        transient = False
        try:
            with client.stream("GET", ENDPOINT, params={"api_key": token, "format": "json", "status": "ACTIVE", "limit": limit, "offset": offset}, headers={"Accept": "application/json"}) as response:
                if response.status_code == 429:
                    session.cooldown(retry_deadline(response.headers.get("Retry-After")))
                    raise CollectionFailure("rate_limited")
                if response.status_code in {401, 403}:
                    raise CollectionFailure("provider_auth_rejected")
                if response.status_code in {500, 502, 503, 504}:
                    transient = True
                elif response.status_code != 200:
                    raise CollectionFailure("provider_http_error")
                else:
                    size, chunks = 0, []
                    for chunk in response.iter_bytes():
                        size += len(chunk)
                        if size > 10_000_000:
                            raise CollectionFailure("response_too_large")
                        chunks.append(chunk)
                    import json
                    try:
                        return json.loads(b"".join(chunks).decode("utf-8-sig"))
                    except (ValueError, UnicodeError):
                        raise InvalidFeed() from None
        except httpx.HTTPError:
            transient = True
        if transient and attempt < 2:
            sleep(2**attempt)
    raise CollectionFailure("provider_unavailable")


def collect(token, session, client=None, sleep=time.sleep):
    # Complete all pages and validate all records BEFORE publishing anything.
    own_client = client is None
    client = client or httpx.Client(timeout=15, follow_redirects=False, trust_env=False)
    records, seen, offset, limit = [], {}, 0, 500
    try:
        for _ in range(20):
            payload = request_page(client, token, session, offset, limit, sleep)
            if not isinstance(payload, dict) or not isinstance(payload.get("events"), list) or not isinstance(payload.get("pagination"), dict):
                raise InvalidFeed()
            pagination = payload["pagination"]
            if "offset" in pagination and pagination["offset"] != offset:
                raise InvalidFeed()
            for event in payload["events"]:
                record = normalize(event)
                if record is None:
                    continue
                key = record["source_event_id"]
                if key in seen:
                    if seen[key] != record:
                        raise InvalidFeed()
                    continue
                records.append(record)
                seen[key] = record
            next_url = pagination.get("next_url")
            if not next_url:
                return records
            offset, limit = next_page(next_url, offset)
        raise CollectionFailure("page_limit_exceeded")
    except BudgetUnavailable:
        raise CollectionFailure("budget_exhausted") from None
    except (InvalidFeed, ValueError, TypeError, KeyError):
        raise CollectionFailure("invalid_feed") from None
    finally:
        if own_client:
            client.close()
