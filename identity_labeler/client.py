"""Read-only Bluesky retrieval, using a supplied SDK client or public HTTP API."""

import json
import re
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

from .models import Post, Profile

PUBLIC_API = "https://public.api.bsky.app/xrpc/"


def parse_post_url(url: str) -> tuple[str, str]:
    """Accept Bluesky post URLs or AT URIs, never arbitrary fetch destinations."""
    if url.startswith("at://"):
        parts = url[5:].split("/")
        if len(parts) != 3 or parts[1] != "app.bsky.feed.post":
            raise ValueError("Expected an app.bsky.feed.post AT URI")
        actor, key = parts[0], parts[2]
    else:
        parsed = urlsplit(url)
        parts = parsed.path.strip("/").split("/")
        if (parsed.scheme != "https" or parsed.netloc != "bsky.app"
                or len(parts) != 4 or parts[0] != "profile" or parts[2] != "post"):
            raise ValueError("Expected https://bsky.app/profile/<actor>/post/<key>")
        actor, key = unquote(parts[1]), unquote(parts[3])
    if not re.fullmatch(r"[A-Za-z0-9._:%-]+", actor):
        raise ValueError("Invalid actor")
    if not re.fullmatch(r"[A-Za-z0-9._~:-]+", key) or key in {".", ".."}:
        raise ValueError("Invalid post record key")
    return actor, key


class BlueskyReader:
    """Bounded-time, in-memory cached retrieval. No login or write API used.

    A supplied atproto.Client is optional. Otherwise public API requests use the
    Python standard library. network_requests counts actual attempted calls.
    """

    def __init__(self, client=None, timeout: float = 15):
        self.client = client
        self.timeout = timeout
        self.network_requests = 0
        self._profiles = {}
        self._handles = {}
        self._posts = {}

    def _request(self, method: str, params: dict) -> dict:
        self.network_requests += 1
        if self.client is not None:
            group, service, operation = {
                "com.atproto.identity.resolveHandle": ("com", "atproto", "identity.resolve_handle"),
                "app.bsky.feed.getPosts": ("app", "bsky", "feed.get_posts"),
                "app.bsky.actor.getProfile": ("app", "bsky", "actor.get_profile"),
            }[method]
            namespace = getattr(getattr(self.client, group), service)
            section, function = operation.split(".")
            result = getattr(getattr(namespace, section), function)(params=params)
            return result.model_dump(by_alias=True) if hasattr(result, "model_dump") else result
        query = urlencode(params, doseq=True)
        request = Request(PUBLIC_API + method + "?" + query,
                          headers={"User-Agent": "CS5342-Group14-Research/0.1"})
        with urlopen(request, timeout=self.timeout) as response:
            # Bound unexpected response sizes. This endpoint only returns a
            # single post/profile for this prototype.
            body = response.read(5_000_001)
        if len(body) > 5_000_000:
            raise ValueError("API response exceeds size limit")
        result = json.loads(body)
        if not isinstance(result, dict):
            raise ValueError("API response must be an object")
        return result

    def get_post(self, url: str) -> Post:
        if url in self._posts:
            return self._posts[url]
        actor, key = parse_post_url(url)
        did = actor
        if not actor.startswith("did:"):
            if actor not in self._handles:
                self._handles[actor] = self._request(
                    "com.atproto.identity.resolveHandle", {"handle": actor})["did"]
            did = self._handles[actor]
        uri = f"at://{did}/app.bsky.feed.post/{key}"
        posts = self._request("app.bsky.feed.getPosts", {"uris": [uri]}).get("posts", [])
        if len(posts) != 1 or posts[0].get("uri") != uri:
            raise ValueError("Post missing, deleted, or inaccessible")
        raw = posts[0]
        if raw["author"]["did"] != did:
            raise ValueError("Post author does not match requested DID")
        if did not in self._profiles:
            self._profiles[did] = self._request("app.bsky.actor.getProfile", {"actor": did})
        profile = self._profiles[did]
        if profile.get("did") != did:
            raise ValueError("Profile DID mismatch")
        # Empty names become insufficient_data in the policy engine, rather
        # than being interpreted as evidence that the author is legitimate.
        result = Post(url, raw["record"].get("text", ""), Profile(
            did, profile["handle"], profile.get("displayName", "") or "",
            profile.get("description", "") or "", profile.get("avatar", "") or ""))
        self._posts[url] = result
        return result
