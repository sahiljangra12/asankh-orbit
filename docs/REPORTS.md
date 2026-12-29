# Accessibility, performance, security and cost

Measured on 2026-12-29.

## Accessibility
Automated axe checks for WCAG 2 A and AA pass in dark and light themes. Layouts were tested at 13 widths from 320 to 3,440 px. Lighthouse accessibility was 100 on each page measured. Maps and charts have table views, and motion stops when the device asks for reduced motion. Automated tools find only part of all problems; no person who uses assistive technology has tested the site.

## Performance
Lighthouse, simulated phone, on a machine that draws the globe in software: content pages 99 to 100, compare 97, explorer 86, homepage 78. Compare has a layout shift of 0.112, above the 0.1 target; homepage and explorer have 0.

## Security
- No server, no accounts, no cookies, no tracking, no secrets in the site.
- Actions are pinned to commit SHAs. Pull requests get read-only permissions and cannot deploy.
- The pipeline contacts only allow-listed hosts and never runs downloaded code.
- CI scans for keys. `npm audit` reported 0 problems.
- This was a self-check, not an outside security audit.

## Cost
- Current recurring cost: $0. Nothing was bought.
- GitHub Actions is free for public repositories. Expected use is roughly 150 to 300 minutes a month.
- Site size is 176 MB in 1,414 files. GitHub Pages limits a site to 1 GB and has a soft limit of 100 GB of traffic a month.
- Main risk: heavy use of the bulk downloads could reach the traffic limit. Making the repository private would end free Pages and free minutes on a free plan.
