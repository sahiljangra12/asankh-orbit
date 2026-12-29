# Images

Every image shows the subject of its page. `src/content/photos.json` names each photograph, its author, licence and caption; the site lists them at `/images/`.

- `build_photos.py WORKDIR` crops the originals. Put NASA files in `WORKDIR/full/<id>.jpg` (from images.nasa.gov) and Wikimedia files in `WORKDIR/w19/<src>.jpg`.
- `render_views.py WORKDIR OUTDIR` draws the country, region and study views from NASA's Blue Marble (July 2004, 500 m tiles) and Black Marble 2016. It needs `src/day.npy` with half-size levels `day2`, `day4`, `day8`, `src/BlackMarble_2016_3km.jpg`, `borders.json` (Natural Earth 1:10m rings by ISO code), `codes.json` and `groups.json`. It uses numpy and opencv-python-headless.

These are one-time tools. The daily data refresh does not run them. Two study views highlight countries from data version 2026.12.29.1335, so redraw them if a study is revised.
