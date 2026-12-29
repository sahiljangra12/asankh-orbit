# Known limitations

**Scope not built**
- No direct connectors to OECD, IMF, FAOSTAT, ILOSTAT or Eurostat. Many of their series arrive through the World Bank.
- No city-level data.
- No DuckDB-WASM, MapLibre, web workers or visual regression suite. The site uses smaller custom code for the same tasks.

**Not verified**
- No outside expert has reviewed any study.
- No person who uses assistive technology has tested the site.
- The R, Stata, SPSS and Power Query examples have not been run. The Python, SQL and JavaScript ones have.
- For most cited papers only the abstract was read; for Preston (1975), only the metadata.
- The name search was a quick web search, not a trademark clearance.
- No scheduled run had been observed on 2026-12-29. All runs so far were started by a push or by hand.

**Performance**
- Lighthouse on a simulated phone: homepage 78, explorer 86, compare 97, content pages 99 to 100. The globe is the main reason, and the test machine drew it in software.
- Compare had a layout shift of 0.112, slightly above the 0.1 target.

**Incident, 2026-12-29:** the "smoke" job reported success on the first deployments although it had tested nothing. GitHub supplied an http address, the script refused it, and a pipe to `tee` hid the exit code. The same pattern was present in the refresh, literature and weekly workflows. Fixed in `3c8fd4d`, with a unit test. The published data was checked again afterwards and had no blocking failure.
