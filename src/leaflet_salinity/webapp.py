from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from leaflet_salinity.salinity import NoSectionObservations, get_salinity_section


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PREVIEW_HTML = PROJECT_ROOT / "leaflet-elevation_hoverable-tracks_v5.html"
VERSION_4_HTML = PROJECT_ROOT / "leaflet-elevation_hoverable-tracks_v4.html"
PREVIOUS_PREVIEW_HTML = PROJECT_ROOT / "leaflet-elevation_hoverable-tracks_v3.html"
VERSION_2_HTML = PROJECT_ROOT / "leaflet-elevation_hoverable-tracks_v2.html"
VERSION_1_HTML = PROJECT_ROOT / "leaflet-elevation_hoverable-tracks_v1.html"
ORIGINAL_HTML = PROJECT_ROOT / "leaflet-elevation_hoverable-tracks.html"

app = FastAPI(title="Leaflet Salinity Preview")

VENDOR_DIRECTORIES = {
    "leaflet": PROJECT_ROOT / "node_modules" / "leaflet" / "dist",
    "leaflet-elevation": PROJECT_ROOT / "node_modules" / "@raruto" / "leaflet-elevation",
    "leaflet-i18n": PROJECT_ROOT / "node_modules" / "leaflet-i18n",
    "togeojson": PROJECT_ROOT / "node_modules" / "@tmcw" / "togeojson" / "dist",
}

TRACK_FILENAMES = frozenset(f"track_{latitude}.gpx" for latitude in range(40, 48))


def _html_response(html_path: Path) -> FileResponse:
    if not html_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Preview HTML was not found: {html_path.name}",
        )
    return FileResponse(html_path, media_type="text/html")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return _html_response(PREVIEW_HTML)


@app.get("/leaflet-elevation_hoverable-tracks_v4.html", include_in_schema=False)
def preview_v4() -> FileResponse:
    return _html_response(VERSION_4_HTML)


@app.get("/leaflet-elevation_hoverable-tracks_v5.html", include_in_schema=False)
def preview_v5() -> FileResponse:
    return _html_response(PREVIEW_HTML)


@app.get("/leaflet-elevation_hoverable-tracks_v3.html", include_in_schema=False)
def preview_v3() -> FileResponse:
    return _html_response(PREVIOUS_PREVIEW_HTML)


@app.get("/leaflet-elevation_hoverable-tracks_v2.html", include_in_schema=False)
def preview_v2() -> FileResponse:
    return _html_response(VERSION_2_HTML)


@app.get("/leaflet-elevation_hoverable-tracks_v1.html", include_in_schema=False)
def preview_v1() -> FileResponse:
    return _html_response(VERSION_1_HTML)


@app.get("/leaflet-elevation_hoverable-tracks.html", include_in_schema=False)
def original() -> FileResponse:
    return _html_response(ORIGINAL_HTML)


@app.get("/healthz", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/salinity/section")
def salinity_section(
    track_latitude: int = Query(ge=40, le=47),
    year: int | None = Query(default=None, ge=1949, le=2016),
    month: int | None = Query(default=None, ge=1, le=12),
) -> dict[str, object]:
    try:
        return get_salinity_section(track_latitude, year, month)
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except NoSectionObservations as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get("/tracks/{filename}", include_in_schema=False)
def track(filename: str) -> FileResponse:
    if filename not in TRACK_FILENAMES:
        raise HTTPException(status_code=404, detail="Track not found")

    track_path = PROJECT_ROOT / filename
    if not track_path.is_file():
        raise HTTPException(status_code=404, detail="Track not found")
    return FileResponse(track_path, media_type="application/gpx+xml")


for package_name, asset_path in VENDOR_DIRECTORIES.items():
    if asset_path.is_dir():
        app.mount(
            f"/vendor/{package_name}",
            StaticFiles(directory=asset_path),
            name=f"vendor-{package_name}",
        )

app.mount(
    "/static",
    StaticFiles(directory=PROJECT_ROOT / "static"),
    name="static",
)
