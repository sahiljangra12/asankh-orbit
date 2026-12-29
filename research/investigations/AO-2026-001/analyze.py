"""AO-2026-001. How has access to electricity changed, and where do people without it live now?"""
import sys; from pathlib import Path; H = Path(__file__).parent; sys.path.insert(0, str(H.parent))
from common import *
if "--freeze" in sys.argv: extract(H, ["electricity-access", "electricity-access-rural", "electricity-access-urban", "population-total"], 1990)
o, E = load(H); w = o.pivot_table(index=["entity", "year"], columns="indicator", values="value").reset_index()
c = w[w.entity.map(E.type) != "aggregate"].dropna(subset=["electricity-access", "population-total"]).copy()
c["without"] = (1 - c["electricity-access"] / 100) * c["population-total"]; c["region"] = c.entity.map(E.region_name)
Y0, Y1 = 2000, int(c.year.max()); res = {"start": Y0, "end": Y1}
wld = w[w.entity == "WLD"].set_index("year"); res["world"] = {y: wld.loc[y, "electricity-access"] for y in (Y0, 2010, Y1)}; res["world_series"] = [[int(y), v] for y, v in wld["electricity-access"].dropna().items() if y >= Y0]
panel = [e for e, g in c[c.year.between(Y0, Y1)].groupby("entity") if g.year.nunique() == Y1 - Y0 + 1]; b = c[c.entity.isin(panel) & (c.year >= Y0)]
res["panel_n"] = len(panel); res["coverage_pop"] = b[b.year == Y1]["population-total"].sum() / wld.loc[Y1, "population-total"]
t = b.pivot_table(index="year", columns="region", values="without", aggfunc="sum"); res["without_total"] = {y: t.loc[y].sum() for y in (Y0, 2010, Y1)}
res["without_series"] = {k: [[int(y), v] for y, v in t[k].items()] for k in t}
res["by_region"] = [{"region": k, "without_start": t.loc[Y0, k], "without_end": t.loc[Y1, k], "share_end": t.loc[Y1, k] / t.loc[Y1].sum(), "share_start": t.loc[Y0, k] / t.loc[Y0].sum()} for k in t.loc[Y1].sort_values(ascending=False).index]
reg = {k: g for k, g in b.groupby("region")}; res["access_region"] = {k: {y: 100 * (1 - g[g.year == y].without.sum() / g[g.year == y]["population-total"].sum()) for y in (Y0, Y1)} for k, g in reg.items()}
l = b[b.year == Y1].nlargest(10, "without"); res["largest"] = [{"code": e, "country": E.name[e], "without": x, "access": a} for e, x, a in zip(l.entity, l.without, l["electricity-access"])]; res["top10_share"] = l.without.sum() / t.loc[Y1].sum()
# Did population growth absorb the gains? Hold population at its first-year level.
ssa = b[b.region == "Sub-Saharan Africa"].pivot(index="entity", columns="year"); a0, a1, p0, p1 = (ssa[v][y] for v, y in (("electricity-access", Y0), ("electricity-access", Y1), ("population-total", Y0), ("population-total", Y1)))
res["ssa"] = {"without_start": ((1 - a0 / 100) * p0).sum(), "without_end": ((1 - a1 / 100) * p1).sum(), "without_end_if_population_fixed": ((1 - a1 / 100) * p0).sum(), "connected_added": (a1 / 100 * p1).sum() - (a0 / 100 * p0).sum(), "population_added": (p1 - p0).sum()}
u = b[(b.year == Y1)].dropna(subset=["electricity-access-rural", "electricity-access-urban"]); u = u[u.region == "Sub-Saharan Africa"]; res["ssa_median_rural"] = u["electricity-access-rural"].median(); res["ssa_median_urban"] = u["electricity-access-urban"].median(); res["ssa_n"] = len(u)
# Sensitivity: all countries with data in each year instead of a fixed panel, and earlier or later end years.
al = c[c.year.isin([Y0, Y1])].groupby("year").without.sum(); res["sens_all"] = {int(k): v for k, v in al.items()}; res["sens_world_series"] = {y: (1 - wld.loc[y, "electricity-access"] / 100) * wld.loc[y, "population-total"] for y in (Y0, Y1)}; res["sens_prev_year"] = t.loc[Y1 - 1].sum()
finish(H, res)
