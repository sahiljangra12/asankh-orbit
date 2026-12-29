# Automation status

All four workflows are enabled. Each had a successful run on 2026-12-29 that was started by a push or by hand. **No run started by the schedule itself has been seen yet.**

| Workflow | Next expected (New York) | Last success |
|---|---|---|
| Refresh data | Dec 30, 3:17 am, then daily | run 52534792936 |
| Operations: health | Dec 29, 5:11 pm, then daily | run 52541333178 |
| Operations: weekly audit | Sunday Jan 3, 8:43 am | run 52537863475 |
| Operations: archive | Jan 2, 9:27 am, then quarterly | run 52538826578 |
| Literature log | Saturday Jan 2, 12:07 pm | run 52536173660 |
| Test and deploy | On each code or data change | run 52539744198 |

- Sign-in: the token GitHub creates for each run. No stored secrets.
- Recovery: a failed refresh leaves the published data in place and opens one issue.
- Pause: repository variable `AUTOMATION_PAUSED` = `true`.
- GitHub can start scheduled jobs late.
