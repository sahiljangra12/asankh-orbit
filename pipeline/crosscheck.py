"""Layers 4-5 and Pass B: a second, independent look at a snapshot, using SQLite instead of pandas.

Derived values are recalculated, official aggregates are rebuilt, sampled values are fetched again through a different
API query, and selected series are compared with a second publisher. usage: python pipeline/crosscheck.py DIR [--offline]
"""
import csv, gzip, io, json, math, random, sqlite3, statistics, sys
from pathlib import Path
from common import FetchError, fetch_json, sha256, write_json

d = Path(sys.argv[1]); offline = "--offline" in sys.argv
man = json.loads((d / "manifest.json").read_text())
for f, h in man["files"].items():
    if sha256((d / f).read_bytes()) != h:
        raise SystemExit(f"integrity check failed for {f}")
ents = json.loads((d / "entities.json").read_text()); cat = {c["id"]: c for c in json.loads((d / "catalog.json").read_text())}
db = sqlite3.connect(":memory:")
db.execute("create table o(i text, e text, y int, v real, primary key(i,e,y)) without rowid")
db.executemany("insert into o values(?,?,?,?)", ((r["indicator"], r["entity"], int(r["year"]), float(r["value"])) for r in csv.DictReader(io.StringIO(gzip.decompress((d / "observations.csv.gz").read_bytes()).decode()))))
db.execute("create table e(c text primary key, t text, r text, g text)")
db.executemany("insert into e values(?,?,?,?)", ((c, e["type"], e["region"], e["income"]) for c, e in ents.items()))
tests = []


def record(name, kind, n, ok, tol, detail, blocking=True):
    tests.append({"name": name, "kind": kind, "n": n, "passed": bool(ok), "tolerance": tol, "detail": detail, "blocking": blocking})
    print("PASS" if ok else "FAIL" if blocking else "NOTE", name, "|", detail)


def ratio_test(name, num, den, target, scale=1, tol=0.02):
    q = db.execute("""select a.v*?/b.v, c.v, a.e, a.y from o a join o b on b.i=? and b.e=a.e and b.y=a.y join o c on c.i=? and c.e=a.e and c.y=a.y
                      join e on e.c=a.e where a.i=? and e.t<>'aggregate' and b.v>0 and c.v>0""", (scale, den, target, num)).fetchall()
    if not q:
        return
    off = [(e, y) for r, t, e, y in q if abs(r - t) / t > tol]
    record(name, "recalculation", len(q), len(off) / len(q) < 0.02, f"{tol:.0%} per value, 98% of values", f"{len(q) - len(off)} of {len(q)} values agree")


ratio_test("GDP per capita equals GDP divided by population", "gdp-current", "population-total", "gdp-per-capita")
ratio_test("Real GDP per capita equals real GDP divided by population", "gdp-constant", "population-total", "gdp-per-capita-constant")
ratio_test("Emissions per capita equals emissions divided by population", "co2-emissions", "population-total", "co2-per-capita", 1e6)
ratio_test("Urban share equals urban population divided by total", "urban-population", "population-total", "urban-population-share", 100)

q = db.execute("""select g.v, 100*ln(p.v/q.v) from o g join o p on p.i='population-total' and p.e=g.e and p.y=g.y join o q on q.i=p.i and q.e=p.e and q.y=p.y-1
                  join e on e.c=g.e where g.i='population-growth' and e.t<>'aggregate'""").fetchall() if sqlite3.sqlite_version_info >= (3, 35) else []
if q:
    ok = sum(abs(a - b) < 0.05 for a, b in q)
    record("Population growth equals the log change of population", "recalculation", len(q), ok / len(q) > 0.97, "0.05 percentage points, 97% of values", f"{ok} of {len(q)} values agree")

q = db.execute("""select w.y, w.v, sum(o.v), count(*) from o w join o on o.i=w.i and o.y=w.y join e on e.c=o.e and e.t<>'aggregate'
                  where w.i='population-total' and w.e='WLD' group by w.y""").fetchall()
worst = max(abs(s - w) / w for _, w, s, _ in q)
record("Countries add up to the published world population", "aggregate", len(q), worst < 0.005, "0.5% (Taiwan, China is in the World Bank world total but not listed separately)", f"largest gap in any year is {worst:.2%}")

for reg in sorted({e["region"] for e in ents.values() if e["region"]}):
    q = db.execute("""select w.v, sum(o.v) from o w join o on o.i=w.i and o.y=w.y join e on e.c=o.e and e.r=? where w.i='population-total' and w.e=? group by w.y""", (reg, reg)).fetchall()
    if q:
        worst = max(abs(s - w) / w for w, s in q)
        record(f"Member countries add up to the published population: {next(e['region_name'] for e in ents.values() if e['region'] == reg)}", "aggregate", len(q), worst < 0.02, "2%", f"largest gap in any year is {worst:.2%}")

for iid in ("electricity-access", "urban-population-share", "internet-users"):
    q = db.execute("""select w.y, w.v, sum(o.v*p.v)/sum(p.v), sum(p.v) from o w join o on o.i=w.i and o.y=w.y join e on e.c=o.e and e.t<>'aggregate'
                      join o p on p.i='population-total' and p.e=o.e and p.y=o.y where w.i=? and w.e='WLD' and w.y>=2010 group by w.y""", (iid,)).fetchall()
    if q:
        gap = max(abs(a - b) for _, a, b, _ in q)
        record(f"Population-weighted world average rebuilt: {cat[iid]['title']}", "aggregate", len(q), gap < 3, "3 percentage points (coverage differs by year)", f"largest gap since 2010 is {gap:.2f} points", blocking=False)


def ranks(x):
    o = sorted(range(len(x)), key=x.__getitem__); r = [0.0] * len(x); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r


def cross(name, iid, other, minr, note, year_min=2000):
    """Rank correlation is the test, because one faulty country can dominate an ordinary correlation. Both are reported."""
    mine = {(e, y): v for e, y, v in db.execute("select o.e,o.y,o.v from o join e on e.c=o.e where i=? and e.t<>'aggregate' and y>=?", (iid, year_min))}
    ks = [k for k in mine if k in other]
    if len(ks) < 50:
        record(name, "cross-source", len(ks), False, "at least 50 matched values", "too few matched values", blocking=False); return
    a, b = [mine[k] for k in ks], [other[k] for k in ks]
    r, rs = statistics.correlation(a, b), statistics.correlation(ranks(a), ranks(b))
    md = statistics.median(abs(x - y) for x, y in zip(a, b))
    gap = {}
    for k, x, y in zip(ks, a, b):
        gap.setdefault(k[0], []).append(abs(x - y))
    top = sorted(gap, key=lambda e: -statistics.median(gap[e]))[:3]
    record(name, "cross-source", len(ks), rs > minr, f"rank correlation above {minr}", f"rank correlation {rs:.3f}, correlation {r:.3f}, median absolute difference {md:.3g} {cat[iid]['unit']}. Largest typical gaps: {', '.join(ents[e]['name'] for e in top)}. {note}", blocking=False)


def mine(iid):
    return {(e, y): v for e, y, v in db.execute("select e,y,v from o where i=?", (iid,))}


cross("CO₂ per person: World Bank (EDGAR) against Global Carbon Budget", "co2-per-capita", mine("co2-territorial-pc-gcp"), 0.93, "The two use different inventories and treatment of bunker fuels and cement, so equality is not expected.")
cross("Renewable electricity: World Bank (IEA) against Ember", "renewable-electricity-output", mine("renewable-electricity-share"), 0.95, "Differences reflect how waste and pumped storage are counted.")
if not offline:
    try:
        g = fetch_json("https://ghoapi.azureedge.net/api/WHOSIS_000001?$filter=Dim1%20eq%20%27SEX_BTSX%27", tries=3)["value"]
        cross("Life expectancy: World Bank (UN Population Division) against WHO", "life-expectancy", {(x["SpatialDim"], int(x["TimeDim"])): x["NumericValue"] for x in g if x["NumericValue"] is not None}, 0.95, "WHO builds its own life tables, so small gaps are expected, above all during 2020–2021.")
    except (FetchError, KeyError) as e:
        print("NOTE WHO unavailable", e)
    rnd = random.Random(20261229); wdi = [c for c in cat.values() if c["source"] == "wdi"]; ok = n = 0; miss = []
    for c in rnd.sample(wdi, 25):
        rows = db.execute("select o.e,y,v from o join e on e.c=o.e where i=? and e.t<>'aggregate'", (c["id"],)).fetchall()
        e, y, v = rnd.choice(rows)
        try:
            got = fetch_json(f"https://api.worldbank.org/v2/country/{e}/indicator/{c['code']}?format=json&date={y}&source=2", tries=3)[1][0]["value"]
        except (FetchError, KeyError, IndexError, TypeError) as ex:
            print("NOTE sample skipped", c["code"], ex); continue
        n += 1; hit = got is not None and math.isclose(got, v, rel_tol=1e-9); ok += hit
        if not hit:
            miss.append((c["code"], e, y, v, got))
    record("Random values fetched again from the official API", "source", n, ok == n, "exact match", f"{ok} of {n} match {miss[:3] if miss else ''}".strip(), blocking=n > 0)
write_json(d / "crosscheck.json", {"version": man["version"], "tests": tests}, 1)
bad = [t["name"] for t in tests if t["blocking"] and not t["passed"]]
if bad:
    raise SystemExit("blocking checks failed: " + "; ".join(bad))
