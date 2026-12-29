# AsankhOrbit

**Intelligence at planetary scale.** An independent, open data observatory. A division of [Sahil Lab](https://sahillab.com).

Live site: <https://sahillab.com/asankh-orbit/> (GitHub Pages address: <https://sahiljangra12.github.io/asankh-orbit/>)

AsankhOrbit lets you explore, compare, chart and download development data on countries and economies. Every value shows its year, unit, source and licence. Missing values stay missing.

## What is inside

| Part | Where |
|---|---|
| Data pipeline: fetch, validate, compare, publish | `pipeline/` |
| Indicator registry, plausibility rules, coverage backlog | `registry/` |
| Website (Astro, TypeScript, no runtime framework) | `src/` |
| Chart, statistics, question and export engines | `src/lib/` |
| Studies with frozen data | `research/investigations/` |
| Tests | `tests/` |
| Verified data snapshots | branch [`data`](../../tree/data) |

## Run it

```bash
npm ci
mkdir snapshot && git fetch --depth 1 origin data && git archive FETCH_HEAD | tar -x -C snapshot
npm run build && npm run serve      # http://localhost:4321/asankh-orbit/
npm test                            # unit and scientific tests
python3 -m unittest discover -s tests/pipeline
make reproduce RESEARCH_ID=AO-2026-001
```

## How data moves

A daily job asks each source whether its data has changed. Changed series are downloaded, checked, compared with the last verified version and checked again by separate code. Passing data is pushed to the `data` branch, together with the version before it. Then the site is rebuilt, tested and deployed. If a check fails, the published data stays as it is.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/OPERATIONS.md](docs/OPERATIONS.md) and the public [methodology](https://sahillab.com/asankh-orbit/methodology/).

## Licences

Code: see [LICENSE](LICENSE). Data keeps the licence of its publisher: see [DATA-LICENSES.md](DATA-LICENSES.md).
