"""AO-2026-002. How does average income relate to life expectancy across countries?"""
import sys; from pathlib import Path; H = Path(__file__).parent; sys.path.insert(0, str(H.parent))
from common import *; from scipy import stats
if "--freeze" in sys.argv: extract(H, ["life-expectancy", "gdp-per-capita-ppp", "gdp-per-capita-constant", "population-total"], 1990)
o, E = load(H); w = o.pivot_table(index=["entity", "year"], columns="indicator", values="value").reset_index(); w = w[w.entity.map(E.type) != "aggregate"]; YR = 2023


def fit(d, x="gdp-per-capita-ppp", log=True, weight=None):
    d = d.dropna(subset=[x, "life-expectancy"]); X = np.column_stack([np.ones(len(d)), np.log10(d[x]) if log else d[x]]); y = d["life-expectancy"].to_numpy(); W = np.ones(len(d)) if weight is None else (d[weight] / d[weight].mean()).to_numpy()
    inv = np.linalg.inv(X.T @ (X * W[:, None])); b = inv @ X.T @ (W * y); e = y - X @ b; h = np.einsum("ij,jk,ik->i", X, inv, X) * W; V = inv @ (X.T @ (X * ((W * e) ** 2 / (1 - h) ** 2)[:, None])) @ inv; se = np.sqrt(np.diag(V)); q = stats.t.ppf(0.975, len(d) - 2); m = np.average(y, weights=W)
    return {"n": len(d), "slope": b[1], "se": se[1], "lo": b[1] - q * se[1], "hi": b[1] + q * se[1], "intercept": b[0], "r2": 1 - (W * e ** 2).sum() / (W * (y - m) ** 2).sum(), "spearman": stats.spearmanr(d[x], y)[0]}, dict(zip(d.entity, e))


d = w[w.year == YR]; main, resid = fit(d); res = {"year": YR, "main": main, "total_economies": int((E.type != "aggregate").sum())}
doub = main["slope"] * np.log10(2); res["per_doubling"] = {"est": doub, "lo": main["lo"] * np.log10(2), "hi": main["hi"] * np.log10(2)}
s = sorted(resid.items(), key=lambda z: z[1]); g = d.set_index("entity"); pt = lambda k, v: {"code": k, "country": E.name[k], "gap": v, "life": g.loc[k, "life-expectancy"], "gdp": g.loc[k, "gdp-per-capita-ppp"]}; res["below"] = [pt(*z) for z in s[:6]]; res["above"] = [pt(*z) for z in s[::-1][:6]]; res["resid_sd"] = float(np.std(list(resid.values()), ddof=2))
# Diminishing returns: separate slopes for poorer and richer halves.
dd = d.dropna(subset=["gdp-per-capita-ppp", "life-expectancy"]); med = dd["gdp-per-capita-ppp"].median(); res["median_gdp"] = med; res["halves"] = {"poorer": fit(dd[dd["gdp-per-capita-ppp"] <= med])[0], "richer": fit(dd[dd["gdp-per-capita-ppp"] > med])[0], "linear_r2": fit(dd, log=False)[0]["r2"]}
res["by_year"] = [{"year": y, **fit(w[w.year == y])[0]} for y in (1990, 2000, 2010, 2019, 2021, YR)]
# The Preston shift: life expectancy predicted at the same real income in different years, on a fixed set of countries.
fixed = set.intersection(*(set(w[(w.year == y)].dropna(subset=["gdp-per-capita-ppp", "life-expectancy"]).entity) for y in (1990, YR))); at = lambda y, v: (lambda f: f["intercept"] + f["slope"] * np.log10(v))(fit(w[(w.year == y) & w.entity.isin(fixed)])[0]); res["shift"] = {"n": len(fixed), "levels": [{"gdp": v, "y1990": at(1990, v), "end": at(YR, v)} for v in (2000, 5000, 20000, 50000)]}
big = d[d["population-total"] >= 1e6]; res["sens"] = {"over_1m": fit(big)[0], "pop_weighted": fit(d.dropna(subset=["population-total"]), weight="population-total")[0], "constant_usd": fit(d, "gdp-per-capita-constant")[0], "no_ssa": fit(d[d.entity.map(E.region) != "SSF"])[0]}
# Changes within countries: do countries that grew faster also gain more years of life?
p = w[w.entity.isin(fixed)].pivot(index="entity", columns="year"); dg = np.log10(p["gdp-per-capita-ppp"][YR] / p["gdp-per-capita-ppp"][1990]); dl = p["life-expectancy"][YR] - p["life-expectancy"][1990]; b = stats.linregress(dg, dl); res["changes"] = {"n": len(dg), "spearman": stats.spearmanr(dg, dl)[0], "pearson": stats.pearsonr(dg, dl)[0], "slope": b.slope, "r2": b.rvalue ** 2}
res["points"] = [[k, round(x, 1), round(y, 2)] for k, x, y in zip(dd.entity, dd["gdp-per-capita-ppp"], dd["life-expectancy"])]
finish(H, res)
