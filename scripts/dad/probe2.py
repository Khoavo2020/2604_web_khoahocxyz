import urllib.request, urllib.parse, re, os, datetime, json
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
os.makedirs("probe2", exist_ok=True)
today = datetime.date(2026, 12, 17)
out = {}
for kind in ("arrival", "departure"):
    for delta in (-400, -60, -7, -2, -1, 0, 1):
        d = (today + datetime.timedelta(days=delta)).isoformat()
        q = urllib.parse.urlencode(dict(page=1, f=1, q="", t=0, date=d, time="", isLoadMore="true"))
        url = f"https://danangairport.vn/flights-flight-status-{kind}?{q}"
        try:
            h = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read().decode("utf-8", "replace")
        except Exception as e:
            out[f"{kind}:{d}"] = str(e); continue
        tp = re.findall(r"data-total-pages='(\d+)'", h)
        out[f"{kind}:{d}"] = dict(rows=h.count('class="datarows'), pages=tp, size=len(h))
        if delta in (0, -1, -60):
            open(f"probe2/{kind}_{d}_p1.html", "w").write(h)
        if delta == 0 and tp:
            q2 = q.replace("page=1", "page=2")
            h2 = urllib.request.urlopen(urllib.request.Request(f"https://danangairport.vn/flights-flight-status-{kind}?{q2}", headers={"User-Agent": UA}), timeout=60).read().decode("utf-8", "replace")
            open(f"probe2/{kind}_{d}_p2.html", "w").write(h2)
json.dump(out, open("probe2/summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
