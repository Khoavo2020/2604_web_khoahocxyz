#!/usr/bin/env python3
"""Fetch HTIT berth plan (vessel calls) from the public eport API and merge into
data/htit/vessel-calls.json.

Source: https://eport.htit.com.vn/search?item=vessel (public, no login).
Times returned by the API are Vietnam local time (UTC+7).

Usage: python3 scripts/fetch-htit-vessels.py
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://eport.htit.com.vn/api/catos/public/berth-plan/list-page"
CLIENT_ID = "e5cd7e4891bf95d1d19206ce24a7b32e"  # public client id shipped in the eport web app
PAGE_SIZE = 500
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "htit", "vessel-calls.json")
FIELDS = ["userVoy", "vslCd", "vslNm", "inVoy", "outVoy", "ptnrCode", "berthNo",
          "bargeChk", "eta", "etd", "ata", "atb", "atd"]
VN_TZ = timezone(timedelta(hours=7))


def fetch_page(page):
    query = urllib.parse.urlencode({
        "pageNum": page, "pageSize": PAGE_SIZE,
        "orderByColumn": "eta", "isAsc": "desc",
    })
    req = urllib.request.Request(f"{API}?{query}", headers={
        "clientid": CLIENT_ID,
        "Content-Language": "vi_VN",
        "Accept": "application/json",
        "User-Agent": "khoahoc.xyz-htit-stats/1.0 (+https://khoahoc.xyz)",
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.load(resp)
            if body.get("code") != 200:
                raise RuntimeError(f"API error: {body.get('code')} {body.get('msg')}")
            return body
        except Exception as exc:  # noqa: BLE001
            if attempt == 3:
                raise
            print(f"page {page} failed ({exc}), retrying", file=sys.stderr)
            time.sleep(5 * (attempt + 1))


def fetch_all():
    rows, page = [], 1
    while True:
        body = fetch_page(page)
        batch = body.get("rows") or []
        rows.extend(batch)
        total = body.get("total") or 0
        if not batch or len(rows) >= total:
            break
        page += 1
        time.sleep(1)
    return rows


def clean(row):
    rec = {k: row[k] for k in FIELDS if row.get(k) not in (None, "")}
    return rec


def main():
    rows = fetch_all()
    fresh = {}
    for row in rows:
        if row.get("callYear") == "0000" or not row.get("userVoy"):
            continue  # placeholder records (Storage, TBA, ...)
        fresh[row["userVoy"]] = clean(row)
    if not fresh:
        sys.exit("No vessel calls returned; keeping existing data.")

    existing, old_calls = {}, None
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as fh:
            old_calls = json.load(fh).get("calls", [])
        for rec in old_calls:
            existing[rec["userVoy"]] = rec
    # API rows win; keep older calls the API may have dropped.
    existing.update(fresh)

    calls = sorted(existing.values(),
                   key=lambda r: (r.get("ata") or r.get("eta") or "", r["userVoy"]))
    if calls == old_calls:
        print(f"API rows: {len(rows)}, no change.")
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    payload = {
        "source": "https://eport.htit.com.vn/search?item=vessel",
        "timezone": "Asia/Ho_Chi_Minh",
        "updatedAt": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M"),
        "calls": calls,
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(f"API rows: {len(rows)}, kept calls: {len(calls)} -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
