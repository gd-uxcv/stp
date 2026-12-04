#!/usr/bin/env python3

import json
import os
import sys
import urllib.request

API_URL   = "https://racinglap.net/api/v1/streams.json"
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playlist.m3u")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


def pick(d, keys, default=""):
    for k in keys:
        v = d.get(k) if isinstance(d, dict) else None
        if v is not None and str(v).strip() != "":
            return str(v).strip()
    return default


def esc(v):
    return str(v).replace("&", "&amp;").replace('"', "&quot;")


def find_events(data):
    events = []
    if isinstance(data, list):
        for item in data:
            events.extend(find_events(item))
        return events
    if not isinstance(data, dict):
        return events
    if isinstance(data.get("channels"), list):
        events.append(data)
        return events
    for k in ("streams", "data", "items", "results",
              "events", "matches", "list", "channels"):
        if isinstance(data.get(k), (list, dict)):
            events.extend(find_events(data[k]))
    return events


def build_m3u(events):
    lines = ["#EXTM3U"]

    for ev in events:
        # ---- series ----
        series_name = ""
        series = ev.get("series")
        if isinstance(series, dict):
            series_name = pick(series, ["name", "key"], "")
        elif isinstance(series, str):
            series_name = series.strip()

        # ---- weekend ----
        weekend = pick(ev, ["weekend", "event", "race", "grand_prix"], "")

        # ---- session: session -> practice -> type ----
        session = pick(ev, ["session", "practice", "type"], "")

        group_title = series_name if series_name else "Sports"

        # ---- display: "Formula 1 vs Abu Dhabi Grand Prix | Practice 3" ----
        parts = [p for p in (series_name, weekend) if p]
        display = " vs ".join(parts)

        if session:
            if display:
                display += " | " + session
            else:
                display = session

        # ---- channel loop ----
        for ch in ev.get("channels", []):
            if not isinstance(ch, dict):
                continue

            ch_name = pick(ch, ["name", "title"], "")
            ch_lang = pick(ch, ["language", "lang", "audio"], "")
            embed   = pick(ch, ["embed", "embed_url", "url", "stream", "link"], "")

            if not embed:
                backups = ch.get("backups")
                if isinstance(backups, list) and backups:
                    embed = str(backups[0])

            if not embed:
                continue

            tvg_id   = ch_name or "Channel"
            tvg_name = f"{ch_name} ({ch_lang})" if (ch_name and ch_lang) else (ch_name or tvg_id)

            logo = pick(ch, ["logo", "image", "thumbnail", "icon"], "")

            final_display = display if display else tvg_name

            line  = '#EXTINF:-1'
            line += f' tvg-id="{esc(tvg_id)}"'
            line += f' tvg-name="{esc(tvg_name)}"'
            if logo:
                line += f' tvg-logo="{esc(logo)}"'
            line += f' group-title="{esc(group_title)}"'
            line += "," + final_display

            lines.append(line)
            lines.append(embed)

    return "\n".join(lines) + "\n"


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
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        data = None

    events  = find_events(data) if data else []

    # DEBUG (temporary) - remove after fixing
    print(f"DEBUG: total events = {len(events)}", file=sys.stderr)
    for ev in events[:3]:
        print(f"DEBUG event: series={ev.get('series')}, weekend={ev.get('weekend')}, "
              f"session={ev.get('session')!r}, type={ev.get('type')!r}", file=sys.stderr)

    content = build_m3u(events)

    if "#EXTINF" in content:
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                f.write(content)
        except OSError:
            pass

    sys.stdout.write(content)


if __name__ == "__main__":
    main()
