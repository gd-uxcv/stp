#!/usr/bin/env python3
"""
racinglap.net streams.json -> M3U playlist
Saves to playlist.m3u AND prints to stdout
"""

import json
import os
import sys
import urllib.request
import urllib.parse

API_URL   = "https://racinglap.net/api/v1/streams.json"
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playlist.m3u")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


def pick(d, keys, default=""):
    """Return first non-empty value from dict for given keys."""
    for k in keys:
        v = d.get(k)
        if v is not None and str(v) != "":
            return str(v)
    return default


def extract_streams(data):
    """Recursively find stream items in any JSON shape."""
    if not isinstance(data, (list, dict)):
        return []

    # List of items
    if isinstance(data, list):
        out = []
        for item in data:
            if isinstance(item, dict) and any(
                k in item for k in
                ("url", "stream", "link", "stream_url", "embed", "embed_url", "id")
            ):
                out.append(item)
            else:
                out.extend(extract_streams(item))
        return out

    # Dict — look for common container keys
    for k in ("streams", "data", "items", "results", "events",
              "matches", "channels", "list"):
        if isinstance(data.get(k), (list, dict)):
            return extract_streams(data[k])

    # Single stream object
    if any(k in data for k in ("url", "stream", "embed", "embed_url", "id")):
        return [data]

    return []


def build_m3u(streams):
    lines = ["#EXTM3U"]

    for s in streams:
        name     = pick(s, ["name", "title", "channel"], "F1 TV").strip()
        language = pick(s, ["language", "lang", "audio"], "").strip()

        # series
        series_name = ""
        series = s.get("series")
        if isinstance(series, dict):
            series_name = pick(series, ["name", "key"], "").strip()
        elif isinstance(series, str):
            series_name = series.strip()

        weekend = pick(s, ["weekend", "event", "race", "gp", "grand_prix"], "").strip()
        session = pick(s, ["session", "practice", "type"], "").strip()

        sid   = pick(s, ["id", "stream_id", "key"], "").strip()
        embed = pick(s, ["embed", "embed_url", "url", "stream",
                         "link", "stream_url"], "").strip()

        if not embed and sid:
            embed = "https://weellz.live/beta?stream=" + urllib.parse.quote(sid)
        if not embed:
            continue

        logo        = pick(s, ["logo", "image", "thumbnail", "poster", "icon"], "").strip()
        tvg_name    = (name + " " + language).strip()
        group_title = series_name if series_name else "Sports"

        # display title = series - weekend | session
        parts = [p for p in (series_name, weekend) if p]
        display = " - ".join(parts)
        if session:
            display += (" | " if display else "") + session
        if not display:
            display = tvg_name

        line  = '#EXTINF:-1'
        line += f' tvg-id="{esc(name)}"'
        line += f' tvg-name="{esc(tvg_name)}"'
        if logo:
            line += f' tvg-logo="{esc(logo)}"'
        line += f' group-title="{esc(group_title)}"'
        line += "," + display

        lines.append(line)
        lines.append(embed)

    return "\n".join(lines) + "\n"


def esc(v):
    """Escape double quotes for M3U attributes."""
    return str(v).replace("&", "&amp;").replace('"', "&quot;")


def fetch_json(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    try:
        data = fetch_json(API_URL)
    except Exception:
        data = None

    streams = extract_streams(data) if data else []
    content = build_m3u(streams)

    # ---- Save to file (only if streams found) ----
    if streams:
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                f.write(content)
        except OSError:
            pass

    # ---- Output ----
    sys.stdout.write(content)


if __name__ == "__main__":
    main()
