"""Failure behaviour of the pipeline, with controlled fixtures instead of live sources."""
import io, json, subprocess, sys, tempfile, unittest, urllib.error
from pathlib import Path
from unittest import mock
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / "pipeline"))
import common, refresh, validate  # noqa: E402

META = {"kind": "share", "unit": "% of population", "license": "CC BY-4.0", "official_name": "X (% of population)"}
E = {"IND", "USA", "WLD"}
ok = lambda: [(e, y, 10.0 + y - 2000 + len(e) + (e == "USA")) for e in ("IND", "USA") for y in range(2000, 2020)]


class Validation(unittest.TestCase):
    def st(self, rows, **m): return validate.check(rows, {**META, **m}, E, 2026)
    def test_good(self): self.assertEqual(self.st(ok())["status"], "passed")
    def test_malformed(self):
        for bad, word in (([("IND", 2000, 5.0)] * 2, "duplicate"), ([("ZZZ", 2000, 5.0)], "unknown entity"), ([("IND", 3000, 5.0)], "invalid years"), ([("IND", "2000", 5.0)], "invalid years"), ([("IND", 2001, None)], "non-numeric"), ([("IND", 2001, float("nan"))], "non-numeric"), ([("IND", 2001, float("inf"))], "non-numeric"), ([("IND", 2001, True)], "non-numeric")):
            r = self.st(ok() + bad); self.assertEqual(r["status"], "failed", word); self.assertIn(word, " ".join(r["errors"]))
    def test_empty_unit_licence(self):
        self.assertEqual(self.st([])["status"], "failed"); self.assertEqual(self.st(ok(), unit="")["status"], "failed")
        for l in ("", "SIPRI terms and conditions", "CC BY-NC-SA 3.0 IGO", "CC BY-ND 4.0"): self.assertEqual(self.st(ok(), license=l)["status"], "failed", l)
        for l in ("CC BY-4.0", "CC BY 3.0 IGO", "CC BY 4.0"): self.assertEqual(self.st(ok(), license=l)["status"], "passed", l)
    def test_range(self): self.assertEqual(self.st([(e, y, v * 100) for e, y, v in ok()])["status"], "failed")
    def test_constant(self): self.assertEqual(self.st([("IND", y, 5.0) for y in range(2000, 2010)])["status"], "failed")
    def test_versions(self):
        old = {(e, y): v for e, y, v in ok()}
        self.assertEqual(validate.compare_versions(old, dict(old), META, META), ([], {"added": 0, "removed": 0, "revised": 0}))
        self.assertTrue(validate.compare_versions(old, old, META, {**META, "unit": "constant 2021 US$"})[0])
        self.assertTrue(validate.compare_versions(old, {k: v * 1000 for k, v in old.items()}, META, META)[0])
        self.assertTrue(validate.compare_versions(old, dict(list(old.items())[:10]), META, META)[0])
        r, s = validate.compare_versions(old, {**old, ("IND", 2005): 15.1, ("IND", 2020): 30.0}, META, META); self.assertEqual((r, s), ([], {"added": 1, "removed": 0, "revised": 1}))


class Units(unittest.TestCase):
    def test_base_year(self):
        self.assertEqual(refresh.base_year_unit("constant US$", "GDP (constant 2015 US$)"), "constant 2015 US$")
        self.assertEqual(refresh.base_year_unit("constant international $", "GDP, PPP (constant 2021 international $)"), "constant 2021 international $")
        self.assertIn("$3.00 a day (2021 PPP)", refresh.base_year_unit("% of population", "Poverty headcount ratio at $3.00 a day (2021 PPP) (% of population)"))
    def test_withhold(self):
        k, h = refresh.withhold("government-debt", [("SOM", 2021, 1220628.0), ("IND", 2021, 50.0), ("DOM", 2024, -0.2)], json.loads((R / "registry/data-rules.json").read_text())["rules"]); self.assertEqual(len(k), 1); self.assertEqual({x["source_value"] for x in h}, {1220628.0, -0.2})


class PartialGroups(unittest.TestCase):
    ents = {"WLD": {"type": "aggregate"}, "SAS": {"type": "aggregate"}, **{c: {"type": "country"} for c in ("USA", "CHN", "IND", "FRA")}}; w = {"USA": 26, "CHN": 18, "IND": 4, "FRA": 3}
    def rows(self, last, world): return [(c, y, 35.0) for y in range(2010, 2025) for c in self.w] + [("WLD", y, 35.0) for y in range(2010, 2025)] + [("SAS", 2025, 9.0), ("WLD", 2025, world)] + [(c, 2025, 15.0) for c in last]
    def test_false_cliff(self):
        k, h = refresh.partial_groups(self.rows(["FRA", "IND"], 15.1), {"kind": "share"}, self.ents, self.w); self.assertEqual({(x["entity"], x["year"]) for x in h}, {("WLD", 2025), ("SAS", 2025)}); self.assertIn(("FRA", 2025, 15.0), k); self.assertIn(("WLD", 2024, 35.0), k)
    def test_leaves_real_changes_and_smooth_estimates(self):
        for last, world in ((["USA", "CHN", "IND", "FRA"], 15.1), (["FRA"], 35.6)): self.assertEqual(refresh.partial_groups(self.rows(last, world), {"kind": "share"}, self.ents, self.w)[1], [])


class Network(unittest.TestCase):
    def test_retry_then_fail(self):
        calls, naps = [], []
        def op(*a, **k): calls.append(1); raise TimeoutError("slow")
        with self.assertRaises(common.FetchError): common.fetch("https://api.worldbank.org/x", tries=4, opener=op, sleep=naps.append)
        self.assertEqual(len(calls), 4); self.assertEqual(naps, sorted(naps)); self.assertLessEqual(max(naps), 60)
    def test_rate_limit_retried_not_found_is_not(self):
        for code, n in ((429, 3), (404, 1)):
            c = []
            def op(req, timeout): c.append(1); raise urllib.error.HTTPError(req.full_url, code, "", {}, io.BytesIO())
            with self.assertRaises(common.FetchError): common.fetch("https://api.worldbank.org/x", tries=3, opener=op, sleep=lambda s: None)
            self.assertEqual(len(c), n)
    def test_hosts(self):
        for u in ("https://evil.example/x", "http://api.worldbank.org/x", "https://api.worldbank.org.evil.example/x"):
            with self.assertRaises(common.FetchError): common.fetch(u, opener=lambda *a, **k: self.fail("must not connect"))


class Recovery(unittest.TestCase):
    """A broken or missing source must leave the last verified data in place."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); self.reg = [r for r in common.registry() if r["source"] == "wdi"][:12]
        self.ents = {c: {"code": c, "iso2": c[:2], "name": c, "type": "country", "region": "SAS", "income": "LMC", "region_name": "a", "income_name": "b"} for c in ("IND", "USA", "CAN")}
        self.rows = [(c, y, 10 + i + (y - 2000) * 0.5) for i, c in enumerate(self.ents) for y in range(2000, 2020)]
    def tearDown(self): self.t.cleanup()
    def run_it(self, out, series, prev=None, version="v1"):
        argv = ["refresh.py", "--out", str(self.d / out)] + (["--previous", str(self.d / prev)] if prev else [])
        def raise_(*a, **k): raise common.FetchError("offline")
        with mock.patch.object(sys, "argv", argv), mock.patch.object(refresh, "registry", lambda: self.reg), mock.patch.object(refresh, "entities", lambda: self.ents), mock.patch.object(refresh, "wdi_version", (lambda: version) if version else raise_), mock.patch.object(refresh, "wdi_series", series), mock.patch.object(refresh, "load_hdr", raise_), mock.patch.object(refresh, "load_owid", raise_), mock.patch("builtins.print"), mock.patch.object(refresh, "MINIMUM", 5):
            refresh.main()
    def good(self, ind, ents): return self.rows, {"official_name": ind["title"], "license": "CC BY-4.0", "release": "r", "definition": "d"}
    def test_flow(self):
        self.run_it("a", self.good); a = refresh.read_snapshot(self.d / "a"); self.assertEqual(len(a["catalog"]), 12)
        bad_id = self.reg[3]["id"]
        def partly(ind, ents):
            if ind["id"] == bad_id: return [("IND", 2000, None)], {"official_name": "x", "license": "CC BY-4.0", "release": "r2"}
            if ind["id"] == self.reg[4]["id"]: raise common.FetchError("HTTP 503")
            return self.good(ind, ents)
        self.run_it("b", partly, "a", "v2"); b = refresh.read_snapshot(self.d / "b")
        self.assertEqual(b["obs"], a["obs"]); q = json.loads((self.d / "b/quarantine.json").read_text()); self.assertEqual({x["id"] for x in q}, {bad_id, self.reg[4]["id"]}); self.assertTrue(all(x["kept_previous"] for x in q))
        self.run_it("c", self.good, "a", None); self.assertFalse((self.d / "c").exists(), "an offline source must not create a version")
        self.run_it("d", self.good, "a", "v1"); self.assertFalse((self.d / "d").exists(), "unchanged data must not create a version")
        def all_bad(ind, ents): raise common.FetchError("HTTP 500")
        with self.assertRaises(SystemExit): self.run_it("e", all_bad, None, "v3")
    def test_tampered_snapshot(self):
        self.run_it("a", self.good); p = self.d / "a/observations.csv.gz"; p.write_bytes(p.read_bytes()[:-3] + b"abc")
        with self.assertRaises(SystemExit): refresh.read_snapshot(self.d / "a")


class Guard(unittest.TestCase):
    """The deploy guard refuses the main Sahil Lab site and look-alike addresses."""
    def test_remotes(self):
        with tempfile.TemporaryDirectory() as t:
            g = lambda *a: subprocess.run(["git", "-C", t, *a], check=True, capture_output=True); g("init", "-q"); (Path(t) / "scripts").mkdir(); (Path(t) / "scripts/guard.sh").write_text((R / "scripts/guard.sh").read_text())
            import os; env = {k: v for k, v in os.environ.items() if k != "GITHUB_REPOSITORY"}
            run = lambda e=env: subprocess.run(["bash", "scripts/guard.sh"], cwd=t, capture_output=True, env=e).returncode
            self.assertNotEqual(run(), 0); g("remote", "add", "origin", "https://github.com/sahiljangra12/asankh-orbit.git"); self.assertEqual(run(), 0)
            for bad in ("https://github.com/sahiljangra12/sahiljangra12.github.io", "git@github.com:sahiljangra12/nasa-open-data.git", "https://github.com/other/asankh-orbit", "https://github.com/sahiljangra12/asankh-orbit-2", "https://example.com/sahiljangra12/asankh-orbit"):
                g("remote", "set-url", "origin", bad); self.assertNotEqual(run(), 0, bad)
            g("remote", "set-url", "origin", "https://github.com/sahiljangra12/asankh-orbit"); self.assertNotEqual(run({**env, "GITHUB_REPOSITORY": "sahiljangra12/sahiljangra12.github.io"}), 0)
            (Path(t) / "CNAME").write_text("x"); g("add", "CNAME"); self.assertNotEqual(run(), 0)


if __name__ == "__main__":
    unittest.main()
