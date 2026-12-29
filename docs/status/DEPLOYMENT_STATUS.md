# Deployment status

DEPLOYED and LIVE VERIFIED on 2026-12-29.

- Site: https://sahillab.com/asankh-orbit/ (GitHub redirects https://sahiljangra12.github.io/asankh-orbit/ to it)
- Code: `main` at `d5526cc`, data version 2026.12.29.1335
- Run: https://github.com/sahiljangra12/asankh-orbit/actions/runs/52539744198 (test, deploy and smoke succeeded; 22 of 22 live checks)
- No CNAME file, no custom domain setting, no Netlify

Smoke jobs before commit `3c8fd4d` reported success without testing anything. They are not evidence.

## Isolation

HEAD of 39 other public repositories was recorded before work began and compared at 14:30 UTC. 34 were identical, including `sahiljangra12.github.io`, so its content and any CNAME file are unchanged. Five had moved, each through its own activity:

| Repository | Commits by | What |
|---|---|---|
| Baltimore-air | baltimore-air-bot | Scheduled data update |
| charm-city-pulse | charm-city-pulse-bot | Scheduled alert update |
| open-data-company | github-actions[bot] | Dataset refresh and daily brief |
| stats-you-can-see | owner account | Academy lessons |
| datawise-films | owner account | Five films |

This work made no DNS or Netlify call. No before-and-after copy of DNS or Netlify settings was taken, so that part rests on what was done, not on a comparison.

## Roll back

See `docs/OPERATIONS.md`. First archived data release: `data-2026.12.29.1335`.
