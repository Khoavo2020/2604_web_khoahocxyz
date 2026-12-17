#!/usr/bin/env python3
"""Fetch arrival flights at Da Nang airport (DAD) from danangairport.vn and merge
them into data/dad/arrivals/YYYY-MM.json. Also refresh data/dad/airlines.json
(airline -> ground handler, from the airport's "Airline information" page).

Source: https://danangairport.vn/flights-flight-status-arrival (public HTML,
server-rendered, no login, gzip). The page takes ?date=YYYY-MM-DD&page=N
(8 flights per page) and keeps past dates back to about 2025-01, so history can
be backfilled. Times are Vietnam local time.

Usage:
  python3 scripts/fetch-dad-flights.py                 # last 4 days (default)
  python3 scripts/fetch-dad-flights.py --start 2025-01-01 --end 2025-01-31
"""
import argparse
import gzip
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

BASE = "https://danangairport.vn"
UA = "Mozilla/5.0 (compatible; khoahoc.xyz-dad-stats/1.0; +https://khoahoc.xyz)"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "dad")
COLS = ["id", "date", "sched", "actual", "from", "flight", "airline", "terminal", "status"]
VN_TZ = timezone(timedelta(hours=7))
DELAY = 0.4  # seconds between requests, to be polite


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return body.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                raise
            print(f"  retry {url}: {e}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))


def text(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", htmllib.unescape(s)).strip()


ROW_RE = re.compile(r'<tr class="datarows[^"]*"\s+data-flight-id="(\d+)"(.*?)</tr>', re.S)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S)


def parse_rows(h, day):
    """Return {id: row}. Each flight appears twice (desktop + mobile); keep the desktop one."""
    out = {}
    for m in ROW_RE.finditer(h):
        fid = int(m.group(1))
        if fid in out:
            continue
        tds = TD_RE.findall(m.group(2))
        if len(tds) < 8:
            continue
        times = re.findall(r"<div[^>]*>\s*(\d{1,2}:\d{2})\s*</div>", tds[0])
        sched = times[0] if times else text(tds[0])[:5]
        actual = times[1] if len(times) > 1 else ""
        origin = text(tds[1])
        code = re.search(r"\(([A-Z0-9]{3})\)\s*$", origin)
        flight = re.sub(r"<span.*?</span>", "", tds[4], flags=re.S)
        term = re.sub(r"<span.*?</span>", "", tds[5], flags=re.S)
        out[fid] = [fid, day, sched, actual, code.group(1) if code else origin,
                    text(flight).replace(" ", ""), text(tds[3]), text(term), text(tds[7])]
    return out


def fetch_day(day):
    rows, page, total = {}, 1, 1
    while page <= total:
        q = urllib.parse.urlencode(dict(page=page, f=1, q="", t=0, date=day, time="", isLoadMore="true"))
        h = get(f"{BASE}/flights-flight-status-arrival?{q}")
        tp = re.search(r"data-total-pages='(\d+)'", h)
        total = int(tp.group(1)) if tp else page
        got = parse_rows(h, day)
        if not got:
            break
        rows.update(got)
        page += 1
        time.sleep(DELAY)
    return rows


def fetch_airlines():
    h = get(f"{BASE}/flights-airline-informations")
    h = re.sub(r"<svg.*?</svg>", "", h, flags=re.S)
    out = {}
    blocks = re.split(r'<strong class="pt-3">', h)[1:]
    for b in blocks:
        name = text(b[: b.find("</strong>")])
        code = re.search(r"iata=([A-Z0-9]{2})", b)
        if not code or code.group(1) in out:
            continue
        gh = b.split("Ground handling Contact", 1)
        handler = ""
        if len(gh) == 2:
            seg = gh[1][: gh[1].find("</ul>")].lower()
            if "sags" in seg:
                handler = "SAGS"
            elif "viags" in seg or "vietnamairlines" in seg:
                handler = "VIAGS"
            elif "vietjet" in seg:
                handler = "Vietjet"
            elif re.search(r"[a-z0-9]", text(seg)):
                handler = "Other"
        out[code.group(1)] = {"name": name, "handler": handler}
    return out


def load(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def save(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.replace(tmp, path)


def main():
    today = datetime.now(VN_TZ).date()
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=(today - timedelta(days=3)).isoformat())
    ap.add_argument("--end", default=today.isoformat())
    ap.add_argument("--skip-airlines", action="store_true")
    ap.add_argument("--index-only", action="store_true")
    args = ap.parse_args()
    if args.index_only:
        write_index()
        return
    os.makedirs(OUT_DIR, exist_ok=True)

    if not args.skip_airlines:
        try:
            airlines = fetch_airlines()
            if len(airlines) >= 20:
                path = os.path.join(OUT_DIR, "airlines.json")
                old = load(path, {})
                old.update(airlines)
                save(path, dict(sorted(old.items())))
                print(f"airlines: {len(airlines)}")
        except Exception as e:  # noqa: BLE001
            print(f"airlines fetch failed: {e}", file=sys.stderr)

    arr_dir = os.path.join(OUT_DIR, "arrivals")
    os.makedirs(arr_dir, exist_ok=True)
    d, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    months = {}
    while d <= end:
        day = d.isoformat()
        rows = fetch_day(day)
        print(f"{day}: {len(rows)} arrivals", flush=True)
        ym = day[:7]
        if ym not in months:
            data = load(os.path.join(arr_dir, f"{ym}.json"), {"cols": COLS, "rows": []})
            months[ym] = {r[0]: r for r in data["rows"]}
        if rows:
            # replace everything we had for this day with the fresh copy
            months[ym] = {k: v for k, v in months[ym].items() if v[1] != day}
            months[ym].update(rows)
        d += timedelta(days=1)

    for ym, rows in months.items():
        if not rows:
            continue
        ordered = sorted(rows.values(), key=lambda r: (r[1], r[2], r[0]))
        save(os.path.join(arr_dir, f"{ym}.json"), {"cols": COLS, "rows": ordered})
    write_index()


def write_index():
    arr_dir = os.path.join(OUT_DIR, "arrivals")
    avail = sorted(f[:7] for f in os.listdir(arr_dir) if re.fullmatch(r"\d{4}-\d{2}\.json", f))
    save(os.path.join(OUT_DIR, "index.json"), {
        "months": avail,
        "updated": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M"),
        "source": f"{BASE}/flights-flight-status-arrival",
    })

if __name__ == "__main__":
    main()
