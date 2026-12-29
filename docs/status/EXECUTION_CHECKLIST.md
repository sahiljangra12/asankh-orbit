# Execution checklist: release gates

| Gate | Result | Evidence |
|---|---|---|
| 1 Isolation | Pass | `scripts/guard.sh` before each push and in CI; see DEPLOYMENT_STATUS.md |
| 2 Install and build | Pass | "Test and deploy" workflow, 495 pages |
| 3 Source provenance | Pass | `catalog.json` holds source, code, licence, release and retrieval date for each indicator |
| 4 Schema and semantics | Pass | `pipeline/validate.py`; 0 indicators on hold |
| 5 Critical calculations | Pass | 18 of 20 cross-checks agree; the 2 that differ are non-blocking and published |
| 6 Charts and exports | Pass | Browser tests cover PNG, SVG and CSV |
| 7 Research claims supported | Pass by recalculation | `make reproduce`, 1,529 values, 0 differ |
| 8 Scientific review | **Not done** | No outside expert has reviewed the studies. The site says so on each one |
| 9 Critical journeys | Pass | Playwright |
| 10 No known high-severity defect | Pass | None known on the date above |
| 11 Accessibility and mobile | Pass (automated) | axe and 13 widths. No test by a person with a disability |
| 12 Security and secrets | Pass | Secret scan in CI; `npm audit` 0 on 2026-12-29 |
| 13 Destination | Pass | Pages of this repository only |
| 14 Rollback | Pass | `previous/` on the `data` branch and a data release |
| 15 Live smoke test | See DEPLOYMENT_STATUS.md | Passes reported before commit `3c8fd4d` do not count |
