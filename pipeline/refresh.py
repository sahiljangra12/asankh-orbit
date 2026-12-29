"""Fetch -> validate -> compare -> snapshot. A failed series keeps its last verified version; nothing is ever invented.

usage: python pipeline/refresh.py --previous DIR --out DIR [--force]
"""
import argparse, csv, datetime as dt, gzip, io, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
from common import FetchError, ROOT, fetch, fetch_json, gz_bytes, registry, sha256, write_json
from validate import check, compare_versions

WB = "https://api.worldbank.org/v2"
SCHEMA = 1
MINIMUM = 100  # a first run with fewer valid indicators is refused
NOW = dt.datetime.now(dt.timezone.utc)
# World Bank economies that are not UN member or observer states. A neutral label, not a political determination.
TERRITORIES = set("ABW ASM BMU CHI CUW CYM FRO GIB GRL GUM HKG IMN MAC MAF MNP NCL PRI PYF SXM TCA VGB VIR XKX TWN".split())
HDR_COLS = {"hdi": "hdi", "hdi_f": "hdi_f", "hdi_m": "hdi_m", "ihdi": "ihdi", "gii": "gii", "gdi": "gdi", "eys": "eys", "mys": "mys"}
HDR_FALLBACK = "https://hdr.undp.org/sites/default/files/2025_HDR/HDR25_Composite_indices_complete_time_series.csv"


def clean(t):
    return re.sub(r"\s+", " ", (t or "")).strip()


def entities():
    raw = fetch_json(f"{WB}/country?format=json&per_page=500")[1]
    out = {}
    for c in raw:
        agg = c["region"]["id"] == "NA"
        out[c["id"]] = {"code": c["id"], "iso2": c["iso2Code"], "name": clean(c["name"]),
                        "type": "aggregate" if agg else ("territory" if c["id"] in TERRITORIES else "country"),
                        "region": None if agg else c["region"]["id"], "income": None if agg else c["incomeLevel"]["id"],
                        "region_name": None if agg else clean(c["region"]["value"]),
                        "income_name": None if agg else clean(c["incomeLevel"]["value"]),
                        "capital": clean(c.get("capitalCity")) or None,
                        "lat": float(c["latitude"]) if c.get("latitude") else None,
                        "lon": float(c["longitude"]) if c.get("longitude") else None}
    if sum(e["type"] != "aggregate" for e in out.values()) < 190:
        raise FetchError("country list is incomplete")
    regions = {e["region"]: e["region_name"] for e in out.values() if e["region"]}
    incomes = {e["income"]: e["income_name"] for e in out.values() if e["income"]}
    for code, e in out.items():
        if e["type"] == "aggregate":
            e["group"] = ("world" if code == "WLD" else "region" if code in regions else "income" if code in incomes else "other")
    return out


def wdi_version():
    return fetch_json(f"{WB}/country/WLD/indicator/SP.POP.TOTL?format=json&per_page=1&source=2")[0].get("lastupdated")


def wdi_series(ind, ents):
    rows, page, pages, info = [], 1, 1, {}
    while page <= pages:
        d = fetch_json(f"{WB}/country/all/indicator/{ind['code']}?format=json&per_page=20000&page={page}&source=2")
        if len(d) < 2 or d[1] is None:
            raise FetchError(f"no data for {ind['code']}: {json.dumps(d)[:160]}")
        info, pages = d[0], d[0]["pages"]
        for o in d[1]:
            code = o["countryiso3code"] or {e["iso2"]: c for c, e in ents.items()}.get(o["country"]["id"], "")
            if o["value"] is not None and code:
                rows.append((code, int(o["date"]), float(o["value"])))
        page += 1
    m = fetch_json(f"{WB}/sources/2/series/{ind['code']}/metadata?format=json")
    md = {x["id"].replace("_", "").replace(" ", "").lower(): clean(x["value"]) for x in m["source"][0]["concept"][0]["variable"][0]["metatype"]}
    name = md.get("indicatorname", "")
    lic = md.get("licensetype", "")
    meta = {"official_name": name, "definition": md.get("longdefinition") or md.get("shortdefinition", ""),
            "aggregation": md.get("aggregationmethod", ""), "limitations": md.get("limitationsandexceptions", ""),
            "method": md.get("statisticalconceptandmethodology", ""), "relevance": md.get("developmentrelevance", ""),
            "original_source": md.get("source", ""), "periodicity": md.get("periodicity", "Annual"), "license": lic,
            "release": info.get("lastupdated"), "source_url": f"https://data.worldbank.org/indicator/{ind['code']}"}
    return rows, meta


def base_year_unit(unit, official):
    """Copy the price base year out of the official name, so a rebasing shows up as a unit change."""
    m = re.search(r"constant (\d{4})(?: US\$| international \$)?", official)
    unit = unit.replace("constant ", f"constant {m[1]} ") if m and unit.startswith("constant ") else unit
    m = re.search(r"\$(\d+(?:\.\d+)?) a day \((\d{4}) PPP\)", official)
    return f"{unit}, living below ${m[1]} a day ({m[2]} PPP)" if m else unit


def csv_text(url):
    b = fetch(url)
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return b, b.decode(enc)
        except UnicodeDecodeError:
            pass
    raise FetchError("unreadable encoding")


def hdr_url():
    try:
        page = fetch("https://hdr.undp.org/data-center/documentation-and-downloads", tries=3).decode("utf-8", "replace")
        links = re.findall(r'href="([^"]*Composite_indices_complete_time_series\.csv)"', page)
        if links:
            u = links[0]
            return u if u.startswith("http") else "https://hdr.undp.org" + u
    except FetchError as e:
        print("hdr page:", e)
    return HDR_FALLBACK


def load_hdr(inds, ents):
    url = hdr_url()
    body, text = csv_text(url)
    df = pd.read_csv(io.StringIO(text))
    edition = re.search(r"HDR(\d\d)", url)
    names = {"hdi": "Human Development Index (HDI)", "hdi_f": "Human Development Index, female", "hdi_m": "Human Development Index, male",
             "ihdi": "Inequality-adjusted Human Development Index (IHDI)", "gii": "Gender Inequality Index (GII)",
             "gdi": "Gender Development Index (GDI)", "eys": "Expected years of schooling", "mys": "Mean years of schooling"}
    defs = {"hdi": "A composite index of average achievement in three dimensions: a long and healthy life, knowledge, and a decent standard of living. It is the geometric mean of the three normalised dimension indices.",
            "hdi_f": "The Human Development Index computed from female life expectancy, schooling and estimated earned income.",
            "hdi_m": "The Human Development Index computed from male life expectancy, schooling and estimated earned income.",
            "ihdi": "The HDI adjusted for inequality in how each dimension is distributed across the population.",
            "gii": "A composite index of gender disadvantage in reproductive health, empowerment and the labour market. Higher values mean more inequality.",
            "gdi": "The ratio of female to male HDI values. A value of 1 means parity.",
            "eys": "Years of schooling that a child of school entry age can expect to receive if current enrolment ratios persist.",
            "mys": "Average number of years of education received by people ages 25 and older."}
    res = {}
    for ind in inds:
        c, rows = HDR_COLS[ind["code"]], []
        for col in df.columns:
            m = re.fullmatch(re.escape(c) + r"_((?:19|20)\d\d)", col)
            if not m:
                continue
            for code, v in zip(df["iso3"], pd.to_numeric(df[col], errors="coerce")):
                if code in ents and ents[code]["type"] != "aggregate" and pd.notna(v):
                    rows.append((code, int(m[1]), float(v)))
        res[ind["id"]] = (rows, {"official_name": names[ind["code"]], "definition": defs[ind["code"]],
            "aggregation": "Not aggregated here. UNDP group values are not republished because its groups differ from World Bank groups.",
            "limitations": "UNDP recalculates the full series in every edition. Do not compare values or ranks across editions.",
            "method": "See the technical notes of the Human Development Report.", "relevance": "", "original_source": "UNDP Human Development Report Office",
            "periodicity": "Annual", "license": "CC BY 3.0 IGO", "release": f"HDR 20{edition[1]}" if edition else url.rsplit('/', 1)[-1],
            "source_url": "https://hdr.undp.org/data-center/documentation-and-downloads"})
    return res, sha256(body)


def load_owid(source, inds, ents):
    repo = "co2-data" if source == "owid-co2" else "energy-data"
    stem = "owid-co2" if source == "owid-co2" else "owid-energy"
    body, text = csv_text(f"https://raw.githubusercontent.com/owid/{repo}/master/{stem}-data.csv")
    _, book = csv_text(f"https://raw.githubusercontent.com/owid/{repo}/master/{stem}-codebook.csv")
    df = pd.read_csv(io.StringIO(text), low_memory=False)
    cb = pd.read_csv(io.StringIO(book)).fillna("").set_index("column")
    df.loc[df["country"] == "World", "iso_code"] = "WLD"
    df.loc[df["country"] == "Kosovo", "iso_code"] = "XKX"
    start = 1850 if source == "owid-co2" else 2000
    res = {}
    for ind in inds:
        d = df[df["iso_code"].isin(ents.keys()) & df[ind["code"]].notna() & (df["year"] >= start)]
        if source == "owid-energy":
            # Publish only rows that Ember covers. electricity_demand is an Ember-only column; rows without it may rest on
            # Energy Institute data, whose terms limit republication.
            d = d[d["electricity_demand"].notna()]
        rows = [(a, int(b), float(c)) for a, b, c in zip(d["iso_code"], d["year"], d[ind["code"]])]
        k = cb.loc[ind["code"]]
        src = clean(re.sub(r"\s*\[[^\]]*\]", "", k["source"]))
        rel = re.search(r"\((\d{4})\)", src)
        note = clean(k.get("description_key", "")) if source == "owid-co2" else ""
        res[ind["id"]] = (rows, {"official_name": clean(k["title"]), "definition": clean(k["description"]), "aggregation": "World values are the source's own totals.",
            "limitations": note or "Early years combine more than one underlying source, so small breaks can appear.",
            "method": "Processed and harmonised by Our World in Data from the sources named here.", "relevance": "", "original_source": src,
            "periodicity": "Annual", "license": "CC BY 4.0", "release": rel[1] if rel else "", "source_url": f"https://github.com/owid/{repo}"})
    return res, sha256(body)


def withhold(iid, rows, rules):
    """Set aside values that break a documented plausibility rule. They are listed publicly with the source's own number."""
    keep, held = [], []
    for e, y, v in rows:
        r = next((r for r in rules if iid in r["indicators"] and (v > r.get("above", float("inf")) or v < r.get("below", float("-inf")))), None)
        if r:
            held.append({"entity": e, "year": y, "source_value": v, "reason": r["reason"]})
        else:
            keep.append((e, y, v))
    return keep, held


def partial_groups(rows, meta, ents, weight):
    """Set aside group values that rest on too few countries.

    A source may average only the countries that have already reported. When a big economy is still missing, the group value
    jumps although nothing changed. Test, for each of the last six years: the countries with data hold less than 80% of the
    GDP held by those of the best earlier year, and the world value moves by more than 10%. From there on, group values are withheld.
    """
    if meta["kind"] not in ("share", "ratio", "rate", "balance") or not weight:
        return rows, []
    agg = {c for c, e in ents.items() if e["type"] == "aggregate"}; cover, world = {}, {}
    for e, y, v in rows:
        if e == "WLD":
            world[y] = v
        elif e not in agg:
            cover[y] = cover.get(y, 0) + weight.get(e, 0)
    if not world or not cover:
        return rows, []
    last, cut = max(max(world), max(cover)), None
    for y in range(last - 5, last + 1):
        best = max((w for k, w in cover.items() if y - 10 <= k < y), default=0)
        if y in world and y - 1 in world and best and cover.get(y, 0) < 0.8 * best and abs(world[y] - world[y - 1]) > 0.1 * max(abs(world[y - 1]), 1):
            cut = y; break
    if cut is None:
        return rows, []
    why = "Group value from too few countries. Large economies had not reported this year, so the figure is not comparable with earlier years."
    return [r for r in rows if not (r[0] in agg and r[1] >= cut)], [{"entity": e, "year": y, "source_value": v, "reason": why} for e, y, v in rows if e in agg and y >= cut]


def read_snapshot(d):
    d = Path(d) if d else None
    if not d or not (d / "manifest.json").exists():
        return None
    man = json.loads((d / "manifest.json").read_text())
    blob = (d / "observations.csv.gz").read_bytes()
    if sha256(blob) != man["files"]["observations.csv.gz"]:
        raise SystemExit("previous snapshot failed its integrity check")
    obs = {}
    for r in csv.DictReader(io.StringIO(gzip.decompress(blob).decode())):
        obs.setdefault(r["indicator"], {})[(r["entity"], int(r["year"]))] = float(r["value"])
    return {"manifest": man, "obs": obs, "catalog": {c["id"]: c for c in json.loads((d / "catalog.json").read_text())},
            "entities": json.loads((d / "entities.json").read_text()), "validation": json.loads((d / "validation.json").read_text())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--previous"); ap.add_argument("--out", required=True); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    reg, prev, stamp = registry(), read_snapshot(a.previous), NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
    reg_hash = sha256(b"".join((ROOT / f).read_bytes() for f in ("registry/indicators.tsv", "registry/data-rules.json", "pipeline/refresh.py", "pipeline/validate.py")))[:16]
    log = []
    try:
        ents = entities()
    except FetchError as e:
        if not prev:
            raise
        log.append(f"country list unavailable, kept previous: {e}"); ents = prev["entities"]
    results, versions = {}, {}
    old_versions = prev["manifest"].get("source_versions", {}) if prev else {}
    same_registry = prev and prev["manifest"].get("registry_hash") == reg_hash and not a.force
    wdi = [r for r in reg if r["source"] == "wdi"]
    try:
        versions["wdi"] = wdi_version()
        if same_registry and versions["wdi"] == old_versions.get("wdi"):
            log.append(f"wdi unchanged ({versions['wdi']})")
        else:
            def one(ind):
                try:
                    return ind["id"], wdi_series(ind, ents)
                except (FetchError, KeyError, IndexError, ValueError, TypeError) as e:
                    return ind["id"], f"{type(e).__name__}: {e}"
            with ThreadPoolExecutor(5) as ex:
                results.update(ex.map(one, wdi))
    except FetchError as e:
        log.append(f"wdi unavailable: {e}")
    for sid, loader in (("hdr", load_hdr), ("owid-co2", lambda i, e: load_owid("owid-co2", i, e)), ("owid-energy", lambda i, e: load_owid("owid-energy", i, e))):
        inds = [r for r in reg if r["source"] == sid]
        try:
            res, versions[sid] = loader(inds, ents)
            if same_registry and versions[sid] == old_versions.get(sid):
                log.append(f"{sid} unchanged")
            else:
                results.update(res)
        except (FetchError, KeyError, ValueError) as e:
            log.append(f"{sid} unavailable: {type(e).__name__}: {e}")
    rules = json.loads((ROOT / "registry/data-rules.json").read_text())["rules"]
    if prev and not results:
        print("\n".join(log)); print("NO_CHANGE")
        return
    approved = json.loads((ROOT / "registry/approved-changes.json").read_text())
    obs, catalog, validation, quarantine, updates = {}, [], {}, [], []
    g = results.get("gdp-constant"); g = g[0] if isinstance(g, tuple) else [(e, y, v) for (e, y), v in prev["obs"].get("gdp-constant", {}).items()] if prev else []
    weight = {e: v for e, y, v in sorted(g, key=lambda r: r[1]) if ents.get(e, {}).get("type") != "aggregate"}  # latest real GDP
    for ind in reg:
        iid, r = ind["id"], results.get(ind["id"])
        old = prev["obs"].get(iid) if prev else None
        old_meta = prev["catalog"].get(iid) if prev else None
        reasons = []
        if isinstance(r, tuple):
            rows, meta = r
            meta = {**{k: ind[k] for k in ("id", "source", "code", "topics", "title", "kind", "decimals")},
                    "unit": base_year_unit(ind["unit"], meta["official_name"]), **meta}
            rows, held = withhold(ind["id"], rows, rules)
            res = check(rows, meta, ents.keys(), NOW.year)
            if not res["errors"]:
                rows, partial = partial_groups(rows, meta, ents, weight); held += partial
            res["withheld"] = held
            new = {(e, y): v for e, y, v in rows}
            reasons = list(res["errors"])
            diff, summary = compare_versions(old, new, old_meta, meta) if not reasons else ([], {})
            if diff and approved.get(iid) != meta.get("release"):
                reasons += diff
            if not reasons:
                countries = [k for k in new if ents[k[0]]["type"] != "aggregate"]
                yrs = [y for _, y in new]
                meta.update(retrieved=stamp, first_year=min(yrs), last_year=max(yrs), n_obs=len(new), n_countries=len({c for c, _ in countries}),
                            median_latest=int(pd.Series({c: y for c, y in sorted(countries)}).median()) if countries else None)
                obs[iid] = new; catalog.append(meta); validation[iid] = {**res, "checked": stamp, "change": summary}
                if any(summary.values()):
                    updates.append({"id": iid, **summary})
                continue
        elif isinstance(r, str):
            reasons = [r]
        if reasons:
            quarantine.append({"id": iid, "code": ind["code"], "source": ind["source"], "title": ind["title"], "reasons": reasons, "at": stamp, "kept_previous": bool(old)})
        if old:
            obs[iid] = old; catalog.append(old_meta); validation[iid] = prev["validation"].get(iid, {})
    if len(catalog) < (0.9 * len(prev["catalog"]) if prev else MINIMUM):
        print("\n".join(log)); print(json.dumps(quarantine, indent=1)[:6000])
        raise SystemExit(f"only {len(catalog)} indicators passed; refusing to publish")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n"); w.writerow(["indicator", "entity", "year", "value"])
    for iid in sorted(obs):
        for (e, y), v in sorted(obs[iid].items()):
            w.writerow([iid, e, y, repr(v)])
    blob = gz_bytes(buf.getvalue().encode()); (out / "observations.csv.gz").write_bytes(blob)
    write_json(out / "entities.json", ents, 1); write_json(out / "catalog.json", catalog, 1)
    write_json(out / "validation.json", validation, 1); write_json(out / "quarantine.json", quarantine, 1)
    version = NOW.strftime("%Y.%m.%d.%H%M")
    hist = (prev["manifest"].get("history", []) if prev else [])[-60:]
    hist.append({"version": version, "at": stamp, "changed": len(updates), "added": sum(u["added"] for u in updates), "revised": sum(u["revised"] for u in updates),
                 "removed": sum(u["removed"] for u in updates), "quarantined": len(quarantine), "sources": sorted({c["source"] for c in catalog if c["id"] in {u["id"] for u in updates}})})
    write_json(out / "manifest.json", {"schema": SCHEMA, "version": version, "created": stamp, "registry_hash": reg_hash,
        "source_versions": {**old_versions, **versions}, "n_indicators": len(catalog), "n_observations": sum(map(len, obs.values())),
        "files": {f: sha256((out / f).read_bytes()) for f in ("observations.csv.gz", "entities.json", "catalog.json", "validation.json", "quarantine.json")}, "history": hist}, 1)
    print("\n".join(log)); print(f"{version}: {len(catalog)} indicators, {sum(map(len, obs.values()))} observations, {len(quarantine)} quarantined")
    for q in quarantine:
        print(" -", q["id"], q["code"], "|", "; ".join(q["reasons"])[:220])


if __name__ == "__main__":
    main()
