"""Lädt 1-Minuten-Kurse von QQQ bei Polygon (Dez. 2024 bis Dez. 2026) nach qqq_1m_polygon.json.

Braucht einen Polygon-API-Schlüssel (hier über die Umgebung eingesetzt, nicht im Code).
Lädt in 30-Tage-Stücken, wartet zwischen den Abrufen 13 Sekunden (Limit des kostenlosen Zugangs)
und speichert nach jedem Stück, damit ein Abbruch nichts verliert.
"""
import json, time, urllib.request, datetime as dt, os
out = "qqq_1m_polygon.json"
bars = json.load(open(out)) if os.path.exists(out) else {}
d = dt.date(2024, 12, 16)
end = dt.date(2026, 12, 12)
while d < end:
    e = min(d + dt.timedelta(days=30), end)
    url = ("https://api.polygon.io/v2/aggs/ticker/QQQ/range/1/minute/%s/%s?adjusted=true&sort=asc&limit=50000"
           % (d, e))
    for attempt in range(5):
        try:
            r = json.load(urllib.request.urlopen(url, timeout=60))
            break
        except Exception as ex:
            print("retry", d, ex, flush=True); time.sleep(20)
    if r.get("status") not in ("OK", "DELAYED"):
        print(d, r.get("status"), r.get("message"), flush=True)
    for b in r.get("results", []):
        bars[str(b["t"])] = [b["o"], b["h"], b["l"], b["c"], b["v"], b.get("vw")]
    print(d, e, r.get("resultsCount"), "total", len(bars), flush=True)
    json.dump(bars, open(out, "w"))
    d = e + dt.timedelta(days=1)
    time.sleep(13)
print("DONE", len(bars))
