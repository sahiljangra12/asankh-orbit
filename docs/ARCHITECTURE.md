# Architecture

**Static first.** GitHub Actions does all the work ahead of time, and GitHub Pages serves plain files. There is no server, database or key.

```
sources → pipeline/refresh.py → pipeline/crosscheck.py → branch data → scripts/publish-data.mjs → astro build → tests → Pages
          layers 1-4            layers 4-5 (SQLite)      current +     public/data/v1             475+ pages   layer 6
                                                         previous
```

- `refresh.py` fetches only when a source version changed. It validates each series on its own. A failed series keeps its last verified values and is listed in `quarantine.json`.
- `crosscheck.py` recalculates derived values, rebuilds totals, fetches random values again and compares publishers.
- The `data` branch is replaced as a whole and holds two versions, so Git history does not grow. Quarterly releases keep older ones.
- `publish-data.mjs` is written in another language than the pipeline on purpose. Tests compare its output with the snapshot value by value.
- `src/lib/chart.ts` draws every chart as an SVG string. Pages, tools and exports share it, so an export cannot differ from the screen.
- `src/lib/globe.ts` is a ray-traced WebGL sphere of about 60 lines. It replaces a 3D library. Without WebGL the flat map takes over.
- `src/lib/ask.ts` reads questions with fixed rules. An optional dynamic API could later replace `src/scripts/util.ts` (`json()`), the only place that loads data.

**Isolation.** `scripts/guard.sh` stops every job if a remote is not `sahiljangra12/asankh-orbit` or if a CNAME file exists. The workflow token is limited to this repository by GitHub.
