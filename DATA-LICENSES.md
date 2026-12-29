# Data and third-party licences

| Source | Used for | Licence | Credit line |
|---|---|---|---|
| World Bank, World Development Indicators | Published data | CC BY 4.0 | World Bank, World Development Indicators |
| UNDP, Human Development Report | Published data | CC BY 3.0 IGO | UNDP, Human Development Report |
| Our World in Data CO₂ dataset, from the Global Carbon Budget | Published data | CC BY 4.0 | Global Carbon Budget, processed by Our World in Data |
| Our World in Data energy dataset, rows covered by Ember | Published data | CC BY 4.0 | Ember and Energy Institute, processed by Our World in Data |
| WHO Global Health Observatory | Cross-check only, not republished | CC BY-NC-SA 3.0 IGO | World Health Organization |
| Natural Earth, through `world-atlas` | Map geometry, simplified | Public domain | Made with Natural Earth |
| Geist, Source Serif 4 | Typefaces | SIL Open Font License 1.1 | Vercel; Adobe |

The licence of each World Bank series is read from its metadata at every refresh. A series without a clear open licence is
not published. Example: military expenditure (SIPRI terms).

Changes made: values are rounded to ten significant digits. Values that break a rule in `registry/data-rules.json` are
withheld and listed publicly. Nothing else is changed.

## Images and fonts

- Photographs: listed with author, licence and source in `src/content/photos.json` and on the site under Image credits. NASA material follows NASA's media guidelines, and NASA does not endorse this site. Four photographs are CC BY and keep that licence; two are CC0.
- Country, region and study views: drawn by `scripts/images/render_views.py` from NASA's Blue Marble and Black Marble.
- D-DIN by Datto: SIL Open Font License 1.1 (`src/assets/fonts/D-DIN-OFL.txt`).
