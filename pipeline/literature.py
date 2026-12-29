"""Literature log. Confirms every cited DOI against Crossref, checks OpenAlex for retractions, and records keyword searches.

It stores metadata only. It never marks a paper as read: review status is set by hand in research/literature/notes.json.
"""
import datetime as dt, html, json, re, sys, time, urllib.parse
from common import FetchError, ROOT, fetch_json, write_json
L = ROOT / "research/literature"; refs = json.loads((L / "references.json").read_text()); now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
notes = json.loads((L / "notes.json").read_text()) if (L / "notes.json").exists() else {}
old = json.loads((L / "log.json").read_text()) if (L / "log.json").exists() else {"references": {}, "searches": []}
plain = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def item(m):
    y = (m.get("issued", {}).get("date-parts") or [[None]])[0][0]
    return {"doi": m["DOI"].lower(), "title": plain((m.get("title") or [""])[0]), "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])][:12],
            "year": y, "venue": plain((m.get("container-title") or [""])[0]), "volume": m.get("volume"), "issue": m.get("issue"), "pages": m.get("page"), "type": m.get("type"),
            "corrections": [u.get("DOI") for u in m.get("updated-by", [])]}


out = {"checked": now, "references": {}, "searches": []}; bad = []
for rid, r in refs.items():
    for doi in r["dois"]:
        try:
            x = item(fetch_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}", tries=7, timeout=30)["message"]); x["confirmed"] = now
            try:
                x["retracted"] = bool(fetch_json(f"https://api.openalex.org/works/doi:{doi}?select=id,is_retracted", tries=2, timeout=30).get("is_retracted"))
            except FetchError:
                x["retracted"] = old["references"].get(doi, {}).get("retracted")
        except FetchError as e:
            x = old["references"].get(doi)
            if not x:
                bad.append(f"{doi}: {e}"); continue
        x.update({"research": rid, **notes.get(doi, {"review": "metadata only"})}); out["references"][doi] = x; time.sleep(3)
    for q in r["queries"]:
        for src, url in (("Crossref", f"https://api.crossref.org/works?query.bibliographic={urllib.parse.quote(q)}&filter=type:journal-article&rows=8&select=DOI,title,author,issued,container-title,type"),
                         ("OpenAlex", f"https://api.openalex.org/works?search={urllib.parse.quote(q)}&per-page=8&filter=type:article&select=doi,title,publication_year,is_retracted,authorships")):
            try:
                d = fetch_json(url, tries=3, timeout=40)
                hits = [item(m) for m in d["message"]["items"]] if src == "Crossref" else [{"doi": (w.get("doi") or "").replace("https://doi.org/", ""), "title": plain(w.get("title")), "year": w.get("publication_year"), "retracted": w.get("is_retracted")} for w in d["results"]]
                out["searches"].append({"research": rid, "query": q, "source": src, "date": now, "hits": [{k: h.get(k) for k in ("doi", "title", "year", "retracted")} for h in hits]})
            except FetchError as e:
                out["searches"] += [s for s in old["searches"] if s["query"] == q and s["source"] == src] or [{"research": rid, "query": q, "source": src, "date": now, "error": str(e)[:160], "hits": []}]
            time.sleep(3)
write_json(L / "log.json", out, 1)
for d, x in out["references"].items():
    print(d, "|", x["title"][:90], "|", ", ".join(x["authors"])[:70], "|", x["year"], x["venue"], "| retracted:", x.get("retracted"), "| corrections:", x["corrections"])
print(len(out["searches"]), "searches,", sum(bool(s["hits"]) for s in out["searches"]), "with results")
if bad:
    sys.exit("could not confirm: " + "; ".join(bad))
