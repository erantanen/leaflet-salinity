# leaflet-salinity


This is a continuation of the salinity/temp project there are some
- pre-processing steps previously completed
- this exercise is a narrow focus proof of concept (Coast of Oregon)
- data is to be integrated into a  (https://github.com/Raruto/leaflet-elevation)
- 

Two files are created 
- track<some number>.csv
- track<some number>.gpx

example of .csv
```angular2html
lat,lon,elev
40,-135.0,-4144
40,-134.99,-4128
40,-134.98000000000002,-4093
40,-134.97000000000003,-3928
40,-134.96000000000004,-3970
40,-134.95000000000005,-3974
40,-134.94000000000005,-3910
40,-134.93000000000006,-3895
40,-134.92000000000007,-3749
40,-134.91000000000008,-3645

```

example of .gpx
```angular2html
<?xml version="1.0" encoding="UTF-8"?>
<gpx xmlns="http://www.topografix.com/GPX/1/1" 
     xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" 
     xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd" 
     version="1.1" creator="gpx.py -- https://github.com/tkrajina/gpxpy">
  <trk>
    <trkseg>
      <trkpt lat="40" lon="-135.0">
        <ele>-4144</ele>
      </trkpt>
      <trkpt lat="40" lon="-134.99">
        <ele>-4128</ele>
      </trkpt>
      <trkpt lat="40" lon="-134.98000000000002">
        <ele>-4093</ele>
      </trkpt>
      <trkpt lat="40" lon="-134.97000000000003">
        <ele>-3928</ele>
      </trkpt>
      <trkpt lat="40" lon="-134.96000000000004">
        <ele>-3970</ele>
      </trkpt>
      <trkpt lat="40" lon="-134.95000000000005">
        <ele>-3974</ele>
      </trkpt>
      <trkpt lat="40" lon="-134.94000000000003">
        <ele>-3910</ele>
      </trkpt>
```

## Run the Leaflet preview

The preview server is an OS-agnostic Python module; no platform-specific
executable is required. From the project root:

```shell
npm ci
python -m pip install -e .
python -m uvicorn leaflet_salinity.webapp:app --app-dir src --reload
```

Open <http://127.0.0.1:8000/> to view
`leaflet-elevation_hoverable-tracks_v5.html`. Version 5 extends the primary
Leaflet Elevation chart with translucent water-property bands, using its
distance and elevation axes and clipping the bands at the displayed GPX
profile. The project-owned extension lives in
`static/leaflet-elevation-water-overlay.js`; the versioned page keeps the
Leaflet Elevation package unmodified. The extension targets the pinned
Leaflet Elevation 3.0.2 chart structure. Use the monthly timeline and
salinity/temperature toggle to compare dates with available observations.
Temperature uses a dark-to-light blue gradient, while salinity uses blue-to-red.
Version 4 remains available at
`/leaflet-elevation_hoverable-tracks_v4.html`, version 3 at
`/leaflet-elevation_hoverable-tracks_v3.html`, version 2 at
`/leaflet-elevation_hoverable-tracks_v2.html`, version 1 at
`/leaflet-elevation_hoverable-tracks_v1.html`, and the original page at
`/leaflet-elevation_hoverable-tracks.html`. `/healthz` checks that the server
is running. See [plan/roadmap.md](./plan/roadmap.md) for the future-state
profile goals, data-source comparison, and phased implementation plan.

The versioned HTML loads pinned browser libraries from `node_modules`, served
locally by Uvicorn. OpenStreetMap is the default basemap; external map tiles
require an internet connection. Hover over a GPX track or select it directly to
load nearby bottle observations from `input/data_everything.csv`. The section
reports averages by 0.5-degree longitude bins and depth band; empty cells remain
blank (no interpolation). Samples are selected within 0.25 degrees of the
track latitude, so the stations are nearby observations, not measurements
exactly on the track. The preview serves the existing `track_40.gpx` through
`track_47.gpx` files from the project root.

The Leaflet elevation package is GPL-3.0; see
[THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) for dependency licenses.