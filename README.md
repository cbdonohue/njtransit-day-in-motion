# A day in motion

An animated map of every scheduled NJ Transit train, light rail car and bus over 24 hours. It currently shows Tuesday, December 29, 2026: 18,166 trips, with a peak of 1,401 vehicles moving at 7:40 AM.

These are timetable positions, not live or recorded ones.

Once GitHub Pages is on, the map is at https://cbdonohue.github.io/njtransit-day-in-motion/. Pages serves the `docs` folder on `main`.

## Run it

The page loads its data with `fetch`, so open it through a local server:

    python3 -m http.server -d docs

Then go to http://localhost:8000.

## Show another date

1. Download the [rail](https://www.njtransit.com/rail_data.zip) and [bus](https://www.njtransit.com/bus_data.zip) schedule files. They only cover dates from about when you download them, and run several months ahead.
2. Process the date you want (Python 3, no packages needed):

       python3 scripts/day.py rail_data.zip bus_data.zip 20261229 docs/data/2026-12-29

3. In `docs/index.html`, change `DATE` and `DAY` at the top of the script, and the download date in the notes.

## Files

- `docs/index.html`: the whole page, with no build step
- `docs/data/<date>/`: one day's routes, line shapes, timing profiles, trips, destinations and stations
- `docs/data/basemap.json`: state and county outlines
- `scripts/day.py`: turns the schedule files into a day's data
- `scripts/basemap.js`: rebuilds the outlines (`cd scripts && npm install && npm run basemap`)

## Data

Schedule data comes from NJ Transit, downloaded December 30, 2026, and may be incomplete or out of date. This project is unofficial and not affiliated with NJ Transit. Outlines come from the US Census Bureau, via [us-atlas](https://github.com/topojson/us-atlas).
