# Operations guide for the owner

## What runs by itself

| Workflow | When (New York time) | What it does |
|---|---|---|
| Refresh data | Daily, 3:17 am | Checks all sources, validates, publishes only verified changes |
| Test and deploy | After data or code changes | Builds, runs all tests, deploys, checks the live site |
| Operations: health | Daily, 5:11 pm in winter and 6:11 pm in summer | Checks the live site and keeps the schedules switched on |
| Operations: weekly | Sunday morning | Repeats independent checks, reruns the studies, writes a report |
| Operations: archive | 2nd day of each quarter | Stores the data as a GitHub release |
| Literature log | Saturday, midday | Confirms references and records searches |

GitHub can start scheduled jobs late, sometimes by more than an hour. Jobs can be repeated safely. A missed day is caught up at the next run.

## When something fails

- **Issue "Data refresh failed":** the site still shows the last verified data. Open the linked run. If a source was down, wait for the next day.
- **A series is on hold because its unit changed:** read the reason under Methodology → Results. If the change is right, add `"indicator-id": "release"` to `registry/approved-changes.json`.
- **Bad data was published:** restore the version before it:
  ```bash
  git fetch origin data && git checkout -b restore FETCH_HEAD
  rm -r current && cp -r previous current && git add -A && git commit -m "Restore previous data"
  git push -f origin restore:data      # then run "Test and deploy"
  ```
- **Bad site version:** open the last good "Test and deploy" run and choose **Re-run all jobs**, or revert the commit.

## Pause everything

Settings → Secrets and variables → Actions → Variables: add `AUTOMATION_PAUSED` with the value `true`. The site stays online.

## Costs

Actions minutes and Pages are free for public repositories. No paid service is used. Pages has a soft limit of 100 GB traffic a month and 1 GB site size.
