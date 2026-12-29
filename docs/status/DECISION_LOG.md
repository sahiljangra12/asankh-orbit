# Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-29 | Static Astro site on GitHub Pages | No server, no running cost |
| 2026-12-29 | Data lives on a separate `data` branch, replaced at each release | Keeps the repository small; the last version is kept for rollback |
| 2026-12-29 | Questions are answered by rules, not a language model | No paid inference, and no invented numbers |
| 2026-12-29 | SIPRI military spending is not published | Its terms do not allow open redistribution |
| 2026-12-29 | Fiscal ratios above 1,000% are withheld for some countries | Source values cannot be right as published |
| 2026-12-29 | Group values that rest on too few countries are withheld | The source showed false jumps in 2025, such as coal power from 34.5% to 15.1% |
| 2026-12-29 | **Cross-source test changed from Pearson to rank correlation after the first result was seen** | A few very small economies dominated the Pearson value. Because the change came after seeing the result, both numbers are published, and the CO₂ comparison still does not pass |
| 2026-12-29 | Every workflow uses `shell: bash`, which includes `pipefail` | A pipe to `tee` had hidden a failed live check (see KNOWN_LIMITATIONS.md) |
| 2026-12-29 | Page addresses are always written as https | GitHub reported the address as http, which had reached canonical links and the sitemap |
| 2026-12-29 | All rights reserved for code and design, with permission to read, verify and reproduce | Default only. The owner can choose another licence |
