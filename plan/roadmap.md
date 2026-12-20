# Ocean Profile Data Investigation — Gated Plan

This plan gates the **data investigation** before any large download or new
data integration. The existing v5 profile remains the baseline while sources
are evaluated.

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

## Investigation gates

Each gate ends with a recorded **GO**, **NO-GO**, or **ADAPT** decision. Do not
start the next investigation step until its entry conditions are met and its
exit evidence is reviewed. A failed gate should narrow the question or change
the candidate source, not be papered over with unmarked interpolation or
fabricated coverage.

| Gate | Status | Investigation | Exit evidence |
| --- | --- | --- | --- |
| G0 — Set the investigation charter | **Open — next** | Agree on the question: surface SST, subsurface temperature/salinity, or both; target tracks/region; historical overlap and recent date window; monthly versus daily comparison; and what counts as adequate coverage. | A bounded study area/date window and measurable coverage criteria, decided before inspecting coverage results. |
| G1 — Desk-review candidate sources | **In progress — source facts collected** | Compare official product documentation for variables, surface/depth coverage, spatial/temporal resolution, QC/error fields, formats, access, citation, and update cadence. Candidates: OISST for surface; Argo/WOD for measured profiles. | A source-compatibility matrix that identifies what each source can and cannot answer. |
| G2 — Run a bounded coverage check | Blocked by G0 | Query or download only a small Oregon subset. Count OISST ocean cells/dates along tracks 40–47; count Argo/WOD casts by track distance, date, depth, and QC. Check the 1981–1987 overlap with existing data and a recent period. | Coverage counts and maps/profiles compared against G0 criteria, including gaps and uncertainty; no full archive download. |
| G3 — Verify data quality and fit | Not started | Inspect sample files for coordinates, time conventions, units, depth sign, duplicate records, quality flags, uncertainty, coastal/grid behavior, and whether averaging changes the intended signal. Compare overlapping observations where possible. | A documented sample-validation report with known limitations and reproducible source-to-profile examples. |
| G4 — Recommend and decide | Not reached | Recommend a source per variable/layer, temporal cadence, and whether observations alone are sufficient. If not, assess a separately labeled model/reanalysis alternative. | Written GO/NO-GO/ADAPT decision and approved implementation scope. No integration work begins without GO. |

### Investigation rules

- **G0:** Set thresholds before looking at coverage results. Surface SST and
  subsurface casts need separate criteria.
- **G1:** Evaluate each source for the role it can actually fill. OISST can
  answer a surface-temperature question even if Argo/WOD is too sparse for a
  continuous section.
- **G2:** Use small, local subsets first. Stop if source values, QC, units, or
  coordinates cannot be interpreted reliably; document the issue and choose
  another source or narrower scope.
- **G3:** Keep the investigation read-only with respect to the current CSV/GPX.
  Do not replace source files or build production ingestion during discovery.
- **G4:** Keep observations, gridded analyses, and model/reanalysis results
  distinct. Do not approve a continuous-looking profile unless the data and
  methods support it.

### Investigation decision log

| Gate | Decision | Evidence / follow-up |
| --- | --- | --- |
| G0 | Pending | Confirm investigation question, bounds, and coverage thresholds. |
| G1 | In progress | Official NOAA OISST, WOD, and Argo product pages reviewed; regional coverage not yet checked. |
| G2–G4 | Not reached | Begin only after the preceding gate receives GO or an approved ADAPT. |

## After the investigation

Only after G4 approves a source and scope:

1. Build a small, reproducible data pilot and normalized schema.
2. Integrate approved surface SST at the surface and/or measured subsurface
   profiles at their actual depths. Keep raw data and provenance.
3. Extend the existing elevation-chart overlay. Add isotherms only for a valid
   gridded distance/depth field; keep missing observations blank by default.
4. Validate source values, QC handling, time navigation, axes, performance, and
   documentation before releasing a new version.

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

## References

- [NOAA OSPO SST contour products](https://www.ospo.noaa.gov/products/ocean/sst/contour/)
- [NOAA OISST v2.1 product details and access](https://www.ncei.noaa.gov/products/optimum-interpolation-sst)
- [NOAA World Ocean Database](https://www.ncei.noaa.gov/products/world-ocean-database)
- [Argo data sources](https://argo.ucsd.edu/data/)
