# Ocean Profile Expansion Roadmap

## Goal

Build a time-aware ocean profile view inspired by NOAA's SST contour products:
show temperature as a colored field and, when supported by the data, show
isotherms along each track's distance/depth section. Keep the existing Leaflet
Elevation chart and GEBCO-derived profile as the chart foundation. Make the
date, source, units, quality, and whether values are observed or gridded clear
to the user.

## What exists today

- The v5 preview overlays monthly salinity or temperature summaries on the
  primary Leaflet Elevation chart. The water bands share its distance and
  elevation axes and are clipped to its GPX profile.
- `input/data_everything.csv` provides dated latitude/longitude/depth,
  salinity, and temperature observations. The current view bins these
  observations by longitude and depth; it does not interpolate empty cells.
- The monthly slider visits dates that actually exist in the selected track's
  data. For example, track 40 has 29 available periods from April 1949 through
  May 1987. This is sparse historical coverage, not a continuous monthly
  record or a current SST feed.
- The NOAA reference offers regional colored, contoured, and filled-contour
  SST maps. Those are surface maps; the displayed images are not the numeric
  grid needed to create profiles.

## Do we need more data?

Yes, if the goal includes recent conditions or a complete water-column profile.
No single source is a direct replacement for the current observations:

| Candidate | What it adds | Important limitation | Suggested use |
| --- | --- | --- | --- |
| [NOAA OISST v2.1](https://www.ncei.noaa.gov/products/optimum-interpolation-sst) | Daily, global 0.25° sea-surface temperature from September 1981 to the present; includes an error field. | Surface temperature only. It is spatially interpolated to provide a complete grid, so it is not a set of direct measurements at every point. | First extension for a NOAA-like, time-varying surface-temperature profile. Sample the grid along the track; initially summarize monthly. |
| [Argo data](https://argo.ucsd.edu/data/) | Modern temperature/salinity profiles with real-time and delayed-mode quality-control data; profile files are available in NetCDF. | Cast locations and dates are irregular, and coverage near the Oregon coast must be measured before promising a continuous section. | Candidate for observed modern subsurface profiles. Preserve QC flags and show casts/coverage rather than implying dense coverage. |
| [NOAA World Ocean Database](https://www.ncei.noaa.gov/products/world-ocean-database) | Quality-controlled historical and contemporary ocean profiles, including temperature and salinity; regional/date/variable subsets can be downloaded. | Observations are uneven in space and time; formats, instrument types, and QC flags need normalization. | Candidate for expanding the historical in-situ record and comparing it with the current CSV. |
| Ocean reanalysis/model fields | Potentially continuous temperature and salinity over distance, depth, and time. | Values are modeled/assimilated estimates, not direct observations; product resolution, date coverage, and access terms must be evaluated. | Consider only if observed profiles are too sparse for a continuous-looking section. Style and label this as modeled data. |

OISST is the closest first step to the NOAA surface-contour example, but it
cannot fill the chart's depth axis. A true temperature/salinity section needs
vertical observations (Argo/WOD) or a separate gridded 3D product. Do not infer
subsurface values from SST.

## Roadmap and completion criteria

| Phase | Status | Work | Exit criteria |
| --- | --- | --- | --- |
| 1. Define the first product | **Next** | Confirm region/tracks, historical versus recent date range, monthly versus daily interaction, and whether v1 is surface SST only or includes subsurface temperature/salinity. | Agreed scope and a short list of variables and time cadence. |
| 2. Measure data coverage | Planned | Retrieve a small Oregon subset from OISST, Argo, and WOD. Count valid dates, grid cells/casts, depths, and QC states near tracks 40–47; inspect coastal gaps and overlap with the existing observations. | A coverage table and source recommendation based on real samples, not assumptions. |
| 3. Build the surface-temperature slice | Planned | Read OISST's numeric NetCDF grid (not NOAA's GIFs), sample it along the GPX route, retain the source date/error metadata, and aggregate to monthly periods for the first UI. | A selectable monthly SST layer at the surface with correct units, source/date labels, and tests against source-grid values. |
| 4. Add observed subsurface profiles | Planned | Normalize the chosen Argo/WOD subset to a shared profile schema; retain depth, source/cast ID, time, variable, units, QC flags, and location. Show measurements at their actual positions. | Profile points/bands appear only where observations exist; empty regions remain visibly empty. |
| 5. Add contours and comparisons | Planned | Add temperature contour lines only where a gridded 2D distance/depth field is available. If interpolation is selected, make its method, mask, and status explicit and visually distinct from observations. | Contours align with distance/depth axes and are validated against the sampled grid; observed and modeled layers cannot be confused. |
| 6. Validate and release | Planned | Test dates, units, quality filtering, missing data, axis alignment, and track changes; document data citations, limitations, refresh process, and local caching. | Reproducible data build, focused tests, documented provenance, and a versioned preview on the feature branch. |

## Shared data shape to target

Keep downloaded source files separate from the normalized data used by the
preview. Each normalized observation or grid sample should retain:

- source/product and version, source file or cast ID, and retrieval date;
- observation time, latitude, longitude, and track distance in kilometres;
- depth in metres, variable, value, and units;
- quality-control flag and uncertainty/error when supplied;
- data kind: `observed`, `gridded analysis`, or `model/reanalysis`.

The UI should distinguish surface-only SST from subsurface profiles, show
which periods are actually available, report valid observation/cast counts,
and keep unobserved values blank unless a clearly identified interpolation
layer is enabled. Cache data locally for the preview rather than making every
browser session download large source files.

## Decisions to make before implementation

1. Is the first deliverable a recent surface-SST profile (OISST), a full
   temperature/salinity water-column profile (Argo/WOD), or both in stages?
2. Is monthly time selection sufficient for v1, with daily OISST as a later
   option?
3. Should v1 remain observation-only, or may it include a separately labeled
   gridded/reanalysis layer where casts are sparse?

## References

- [NOAA OSPO SST contour products](https://www.ospo.noaa.gov/products/ocean/sst/contour/)
- [NOAA OISST v2.1 product details and access](https://www.ncei.noaa.gov/products/optimum-interpolation-sst)
- [NOAA World Ocean Database](https://www.ncei.noaa.gov/products/world-ocean-database)
- [Argo data sources](https://argo.ucsd.edu/data/)
