"""Shared by the investigations. Reads the frozen extract beside each script, never the live data."""
import gzip, csv, io, json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]


def extract(folder, ids, start):
    """Freeze the observations an investigation needs. Run once per version, with --freeze and a verified snapshot."""
    s = ROOT / "snapshot/current"; o = pd.read_csv(s / "observations.csv.gz"); man = json.loads((s / "manifest.json").read_text())
    o = o[o.indicator.isin(ids) & (o.year >= start)].sort_values(["indicator", "entity", "year"])
    from io import BytesIO
    b = BytesIO()
    with gzip.GzipFile(fileobj=b, mode="wb", mtime=0) as f: f.write(o.to_csv(index=False).encode())
    (folder / "data.csv.gz").write_bytes(b.getvalue())
    e = json.loads((s / "entities.json").read_text()); (folder / "entities.json").write_text(json.dumps({k: {q: v[q] for q in ("name", "type", "region", "region_name", "income", "income_name")} for k, v in e.items()}, ensure_ascii=False, indent=0))
    cat = [c for c in json.loads((s / "catalog.json").read_text()) if c["id"] in ids]
    (folder / "provenance.json").write_text(json.dumps({"data_version": man["version"], "created": man["created"], "indicators": [{q: c[q] for q in ("id", "code", "source", "official_name", "unit", "release", "license", "source_url")} for c in cat]}, ensure_ascii=False, indent=1))


def load(folder):
    return pd.read_csv(folder / "data.csv.gz"), pd.DataFrame(json.loads((folder / "entities.json").read_text())).T


def r(x, n=6):
    if isinstance(x, dict): return {k: r(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [r(v, n) for v in x]
    if isinstance(x, (float, np.floating)): return None if not np.isfinite(x) else float(f"{x:.{n}g}")
    if isinstance(x, np.integer): return int(x)
    return x


def finish(folder, res):
    (folder / "results.json").write_text(json.dumps(r(res), ensure_ascii=False, indent=1)); print(json.dumps(r(res, 4), ensure_ascii=False)[:9000])
