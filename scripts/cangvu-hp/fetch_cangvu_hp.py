#!/usr/bin/env python3
"""Fetch Hai Phong Maritime Administration daily vessel plans and build PHP stats.

Source: https://csdltau.cangvuhaiphong.gov.vn/pages/ship_plan.aspx?d=N
(d=0 is today, d=-1 yesterday, ...). The site only answers from Vietnamese IPs,
so this runs on a Raspberry Pi via cron (see README.md in this folder).

Outputs:
  data/cangvu-hp/days/YYYY-MM-DD.json  every movement of that day (all berths)
  data/cangvu-hp/php-calls.json        arrivals/departures at PHP berths only

Usage:
  python3 scripts/cangvu-hp/fetch_cangvu_hp.py              # d = -5 .. 1
  python3 scripts/cangvu-hp/fetch_cangvu_hp.py --from -60   # try a longer backfill
  python3 scripts/cangvu-hp/fetch_cangvu_hp.py --file plan.html   # parse a saved page
"""
import argparse
import glob
import html
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://csdltau.cangvuhaiphong.gov.vn/pages/ship_plan.aspx?d={d}"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "data", "cangvu-hp")
DAYS_DIR = os.path.join(OUT_DIR, "days")
VN_TZ = timezone(timedelta(hours=7))

# Berth names (column "Từ"/"Đến") that belong to PHP (Cảng Hải Phòng JSC).
PHP_BERTHS = {
    "HTIT": "HTIT",
    "TAN VU": "TAN VU",
    "CHUA VE": "CHUA VE",
    "HOANG DIEU": "HOANG DIEU",
}
MIN_LOA = 50.0  # skip tugs, pilot boats and other harbour craft

SECTIONS = [
    ("rời cảng", "out"),
    ("di chuyển", "move"),
    ("vào cảng", "in"),
]
FIELDS = ["no", "time", "name", "draft", "loa", "dwt", "gt", "tugs", "channel", "from", "to", "agent", "pilot"]


def num(text):
    text = (text or "").strip().replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def clean(cell):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def parse(page):
    m = re.search(r"KẾ HOẠCH ĐIỀU ĐỘNG TÀU NGÀY\s*(\d{2})/(\d{2})/(\d{4})", page)
    if not m:
        raise ValueError("date header not found")
    day = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    result = {"date": day, "out": [], "move": [], "in": []}
    # Split the page at each section title, then read the first table after it.
    marks = []
    for title, key in SECTIONS:
        i = page.find("Kế hoạch tàu " + title)
        if i >= 0:
            marks.append((i, key))
    marks.sort()
    for n, (start, key) in enumerate(marks):
        end = marks[n + 1][0] if n + 1 < len(marks) else len(page)
        chunk = page[start:end]
        for row in re.findall(r"<tr[^>]*>(.*?)(?=<tr|</table|$)", chunk, re.S):
            cells = [clean(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            if len(cells) < 11 or not cells[0].isdigit():
                continue
            rec = dict(zip(FIELDS, cells))
            result[key].append({
                "time": rec.get("time", ""),
                "name": rec.get("name", ""),
                "loa": num(rec.get("loa")),
                "dwt": num(rec.get("dwt")),
                "gt": num(rec.get("gt")),
                "from": rec.get("from", "").upper(),
                "to": rec.get("to", "").upper(),
                "agent": rec.get("agent", ""),
            })
    return result


def fetch(d):
    req = urllib.request.Request(URL.format(d=d), headers={"User-Agent": "Mozilla/5.0 (khoahoc.xyz PHP stats)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                raise
            print(f"d={d}: {exc}, retrying", file=sys.stderr)
            time.sleep(10)


def save_day(day):
    os.makedirs(DAYS_DIR, exist_ok=True)
    path = os.path.join(DAYS_DIR, day["date"] + ".json")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(day, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    return path


def build_php():
    """Arrival = a vessel entering a PHP berth (from sea or shifting from elsewhere).
    Departure = a vessel leaving a PHP berth (to sea or shifting elsewhere)."""
    events = []
    for path in sorted(glob.glob(os.path.join(DAYS_DIR, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            day = json.load(fh)
        for kind in ("in", "move", "out"):
            for r in day.get(kind, []):
                if r.get("loa") is not None and r["loa"] < MIN_LOA:
                    continue
                to_b, from_b = PHP_BERTHS.get(r["to"]), PHP_BERTHS.get(r["from"])
                ts = f"{day['date']} {r['time'] or '00:00'}"
                base = {"name": r["name"], "dwt": int(r["dwt"]) if r.get("dwt") else None, "agent": r.get("agent", "")}
                if kind in ("in", "move") and to_b and from_b != to_b:
                    events.append(dict(base, berth=to_b, dir="in", ts=ts, other=r["from"]))
                if kind in ("out", "move") and from_b and to_b != from_b:
                    events.append(dict(base, berth=from_b, dir="out", ts=ts, other=r["to"]))
    events.sort(key=lambda e: (e["ts"], e["berth"], e["name"]))
    payload = {
        "source": "https://csdltau.cangvuhaiphong.gov.vn/pages/ship_plan.aspx",
        "timezone": "Asia/Ho_Chi_Minh",
        "updatedAt": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M"),
        "berths": sorted(set(PHP_BERTHS.values())),
        "events": events,
    }
    with open(os.path.join(OUT_DIR, "php-calls.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    return len(events)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", type=int, default=-5, help="first d offset (default -5)")
    ap.add_argument("--to", dest="end", type=int, default=1, help="last d offset (default 1 = tomorrow)")
    ap.add_argument("--file", help="parse a saved HTML page instead of fetching")
    args = ap.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            day = parse(fh.read())
        print(day["date"], {k: len(day[k]) for k in ("out", "move", "in")}, "->", save_day(day))
    else:
        seen = set()
        for d in range(args.start, args.end + 1):
            try:
                day = parse(fetch(d))
            except Exception as exc:  # noqa: BLE001
                print(f"d={d}: skipped ({exc})", file=sys.stderr)
                continue
            if day["date"] in seen:
                continue  # site clamps out-of-range offsets to the same day
            seen.add(day["date"])
            print(f"d={d}", day["date"], {k: len(day[k]) for k in ("out", "move", "in")})
            save_day(day)
            time.sleep(2)
    print("PHP events:", build_php())


if __name__ == "__main__":
    main()
