import urllib.request, urllib.parse, re, json, time
UA = "Mozilla/5.0 (compatible; khoahoc.xyz-dad-stats/1.0)"
def get(q):
    url = "https://danangairport.vn/flights-flight-status-arrival?" + urllib.parse.urlencode(q)
    t = time.time()
    h = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"}), timeout=60).read().decode("utf-8", "replace")
    return dict(rows=h.count('class="datarows') // 2, pages=re.findall(r"data-total-pages='(\d+)'", h), size=len(h), sec=round(time.time() - t, 2),
                first=re.findall(r'data-flight-id="(\d+)"', h)[:1])
out = {}
base = dict(page=1, f=1, q="", t=0, time="", isLoadMore="true")
for d in ["2022-06-01", "2023-01-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-06-01"]:
    out[d] = get({**base, "date": d})
for k in ["pageSize", "size", "limit", "take", "ps", "pagesize"]:
    out["param_" + k] = get({**base, "date": "2026-12-16", k: 200})
# gzip support?
req = urllib.request.Request("https://danangairport.vn/flights-flight-status-arrival?" + urllib.parse.urlencode({**base, "date": "2026-12-16"}), headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
r = urllib.request.urlopen(req, timeout=60); out["gzip"] = dict(enc=r.headers.get("Content-Encoding"), len=len(r.read()))
import os; os.makedirs("probe2", exist_ok=True)
json.dump(out, open("probe2/summary3.json", "w"), indent=1); print(json.dumps(out, indent=1))
