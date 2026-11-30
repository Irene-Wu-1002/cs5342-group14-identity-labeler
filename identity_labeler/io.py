"""Strict snapshot parsing and the team's CSV contract."""

import csv
import json
from pathlib import Path

from .models import Post, Profile, ReferenceIdentity


def read_json(path: str | Path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def profile_from_dict(value: dict) -> Profile:
    if not isinstance(value, dict):
        raise ValueError("Profile must be an object")
    required = ("did", "handle", "display_name", "bio")
    if any(key not in value or not isinstance(value[key], str) for key in required):
        raise ValueError("Profile requires string did, handle, display_name, and bio")
    avatar = value.get("avatar", "")
    if not isinstance(avatar, str):
        raise ValueError("avatar must be a string")
    metadata = {}
    for key in ("avatar_phash", "created_at", "handle_changed_at"):
        item = value.get(key, "")
        if not isinstance(item, str):
            raise ValueError(f"{key} must be a string")
        metadata[key] = item
    followers = value.get("followers_count")
    if followers is not None and (type(followers) is not int or followers < 0):
        raise ValueError("followers_count must be a nonnegative integer or null")
    previous = value.get("previous_handles", [])
    if not isinstance(previous, (list, tuple)) or any(not isinstance(h, str) for h in previous):
        raise ValueError("previous_handles must be a list of strings")
    return Profile(*(value[key] for key in required), avatar=avatar,
                   followers_count=followers, previous_handles=tuple(previous), **metadata)


def post_from_dict(value: dict) -> Post:
    if not isinstance(value, dict):
        raise ValueError("Post must be an object")
    if any(not isinstance(value.get(k), str) for k in ("post_id", "text")):
        raise ValueError("Post requires string post_id and text")
    return Post(value["post_id"], value["text"], profile_from_dict(value.get("author")))


def load_references(path: str | Path) -> list[ReferenceIdentity]:
    values = read_json(path)
    if not isinstance(values, list):
        raise ValueError("Protected index must be a list")
    references = []
    seen = set()
    for value in values:
        profile = profile_from_dict(value["profile"])
        provenance = value.get("provenance")
        if not all((profile.did, profile.handle, profile.display_name)) or not provenance:
            raise ValueError("Reference requires DID, handle, name, and provenance")
        if profile.did in seen:
            raise ValueError("Duplicate reference DID")
        seen.add(profile.did)
        references.append(ReferenceIdentity(profile, provenance))
    return references


def load_snapshots(path: str | Path) -> dict[str, Post]:
    values = read_json(path)
    if not isinstance(values, dict):
        raise ValueError("Snapshots must map input URLs to post objects")
    posts = {}
    for url, value in values.items():
        post = post_from_dict(value)
        if post.post_id != url:
            raise ValueError("Snapshot post_id must match its input URL key")
        posts[url] = post
    return posts


def read_dataset(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or "URL" not in reader.fieldnames:
            raise ValueError("data.csv requires a URL column (course convention)")
        rows = list(reader)
    urls = [row.get("URL", "").strip() for row in rows]
    if not rows or any(not url for url in urls):
        raise ValueError("Dataset is empty or contains an empty URL")
    if len(set(urls)) != len(urls):
        raise ValueError("Duplicate URLs would distort evaluation")
    for row, url in zip(rows, urls):
        row["URL"] = url
    return rows
