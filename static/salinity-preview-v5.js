(function () {
	"use strict";

	const tracks = Array.from({ length: 8 }, (_, index) => `/tracks/track_${index + 40}.gpx`);
	const points = [
		{ latlng: [39.4450, -123.7996], name: "Fort Bragg" },
		{ latlng: [47.0347, -122.9035], name: "Olympia" },
		{ latlng: [48.3409, -124.6321], name: "Neah Bay" },
		{ latlng: [46.1825, -123.8193], name: "Astoria" },
		{ latlng: [43.3628, -124.2236], name: "Coos Bay" },
		{ latlng: [41.7685, -124.2284], name: "Crescent City" },
		{ latlng: [40.5603, -122.4190], name: "Ridgeview" },
	];
	const trackSelect = document.querySelector("#track-select");
	const timeSlider = document.querySelector("#time-slider");
	const timeLabel = document.querySelector("#time-label");
	const metricSelect = document.querySelector("#metric-select");
	const summary = document.querySelector("#section-summary");
	const status = document.querySelector("#section-status");
	const legend = document.querySelector("#measurement-legend");
	const monthFormatter = new Intl.DateTimeFormat("en", {
		month: "long",
		year: "numeric",
		timeZone: "UTC",
	});
	let requestNumber = 0;
	let currentData = null;
	let availablePeriods = [];

	const map = L.map("map", {
		center: [44.636, -124.0959],
		zoom: 5,
		zoomControl: false,
		preferCanvas: true,
	});

	const routes = L.gpxGroup(tracks, {
		points: points,
		points_options: {
			icon: {
				iconUrl: "/vendor/leaflet-elevation/images/elevation-poi.png",
				iconSize: [12, 12],
			},
		},
		elevation: true,
		elevation_options: {
			theme: "yellow-theme",
			detached: true,
			elevationDiv: "#elevation-div",
			followMarker: true,
			zFollow: 15,
			legend: false,
		},
		legend: true,
		distanceMarkers: true,
		position: "topleft",
	});
	const waterOverlay = L.control.elevationWaterOverlay(routes._elevation);

	function routeLatitude(route) {
		const match = /track_(4[0-7])/i.exec(route.options.name || "");
		if (match) return Number(match[1]);
		const layers = route.getLayers();
		const firstPoint = layers.length ? layers[0].getLatLngs()[0] : null;
		return firstPoint ? Math.round(firstPoint.lat) : NaN;
	}

	function selectTrackRoute(latitude) {
		let selectedRoute = null;
		routes._layers.eachLayer((route) => {
			if (routeLatitude(route) === latitude) selectedRoute = route;
		});
		if (selectedRoute && routes.getSelection() !== selectedRoute) {
			routes.setSelection(selectedRoute);
		}
	}

	function updateTimeLabel(index) {
		const period = availablePeriods[index];
		timeLabel.textContent = period
			? `${monthFormatter.format(new Date(Date.UTC(period.year, period.month - 1)))} · ${index + 1} of ${availablePeriods.length}`
			: "No available months";
	}

	function setTimeline(periods, selectedIndex) {
		availablePeriods = periods;
		timeSlider.min = "0";
		timeSlider.max = String(Math.max(0, availablePeriods.length - 1));
		timeSlider.value = String(selectedIndex);
		timeSlider.disabled = availablePeriods.length < 2;
		updateTimeLabel(selectedIndex);
	}

	function updateMeasurementView(data) {
		const temperatureMode = metricSelect.value === "temperature";
		const range = temperatureMode ? data.temperature_range : data.salinity_range;
		const measurementName = temperatureMode ? "water temperature" : "salinity";
		const observationCount = temperatureMode ? data.temperature_observation_count : data.salinity_observation_count;
		const stationCount = temperatureMode ? data.temperature_station_count : data.station_count;
		const stationLabel = stationCount === 1 ? "station" : "stations";
		const dateLabel = `${data.year}${data.month === null ? " (all available months)" : `-${String(data.month).padStart(2, "0")}`}`;
		summary.textContent = `Track ${data.track_latitude}° N · ${dateLabel} · ${observationCount.toLocaleString()} ${measurementName} samples from ${stationCount} ${stationLabel} · stations within ±${data.latitude_tolerance_degrees}° latitude`;

		if (!range) {
			legend.textContent = `No ${measurementName} measurements are available for this track and date selection.`;
			status.textContent = "The selected water-property overlay is blank; no measurements are interpolated.";
		} else if (temperatureMode) {
			legend.textContent = `Mean water temperature: ${range[0]} °C (dark blue) → ${range[1]} °C (light blue).`;
			status.textContent = "Translucent water bands share the primary elevation chart's distance and elevation axes and are clipped at its profile.";
		} else {
			legend.textContent = `Mean salinity: ${range[0]} → ${range[1]} PSU (blue to red).`;
			status.textContent = "Translucent water bands share the primary elevation chart's distance and elevation axes and are clipped at its profile.";
		}
		waterOverlay.setData(data, metricSelect.value);
	}

	async function loadSection(trackLatitude, year, month, initializeTimeline) {
		const currentRequest = ++requestNumber;
		currentData = null;
		waterOverlay.setData(null, metricSelect.value);
		if (initializeTimeline) setTimeline([], 0);
		status.textContent = "Loading water observations…";
		const params = new URLSearchParams({ track_latitude: String(trackLatitude) });
		if (year !== null) params.set("year", String(year));
		if (month !== null) params.set("month", String(month));

		try {
			const response = await fetch(`/api/salinity/section?${params}`);
			const data = await response.json();
			if (currentRequest !== requestNumber) return;
			if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
			if (!Array.isArray(data.available_periods) || data.available_periods.length === 0) {
				throw new Error("No monthly observations are available for this track.");
			}
			if (initializeTimeline) {
				const latestIndex = data.available_periods.length - 1;
				setTimeline(data.available_periods, latestIndex);
				const latestPeriod = availablePeriods[latestIndex];
				if (data.year !== latestPeriod.year || data.month !== latestPeriod.month) {
					void loadSection(trackLatitude, latestPeriod.year, latestPeriod.month, false);
					return;
				}
			} else {
				const selectedIndex = data.available_periods.findIndex(
					(period) => period.year === data.year && period.month === data.month
				);
				if (selectedIndex < 0) {
					throw new Error("The selected month is not available for this track.");
				}
				setTimeline(data.available_periods, selectedIndex);
			}
			currentData = data;
			updateMeasurementView(data);
		} catch (error) {
			if (currentRequest !== requestNumber) return;
			currentData = null;
			summary.textContent = `Track ${trackLatitude}° N`;
			status.textContent = error instanceof Error ? error.message : String(error);
			legend.textContent = "";
			waterOverlay.setData(null, metricSelect.value);
		}
	}

	trackSelect.addEventListener("change", () => {
		const latitude = Number(trackSelect.value);
		selectTrackRoute(latitude);
		loadSection(latitude, null, null, true);
	});
	timeSlider.addEventListener("input", () => {
		updateTimeLabel(Number(timeSlider.value));
	});
	timeSlider.addEventListener("change", () => {
		const period = availablePeriods[Number(timeSlider.value)];
		if (period) {
			loadSection(Number(trackSelect.value), period.year, period.month, false);
		}
	});
	metricSelect.addEventListener("change", () => {
		if (currentData) updateMeasurementView(currentData);
	});

	routes.on("route_mouseover", ({ route }) => {
		const latitude = routeLatitude(route);
		if (latitude >= 40 && latitude <= 47 && trackSelect.value !== String(latitude)) {
			trackSelect.value = String(latitude);
			loadSection(latitude, null, null, true);
		}
	});
	routes.on("loaded", () => selectTrackRoute(Number(trackSelect.value)));
	routes.on("selection_changed", () => {
		const route = routes.getSelection();
		if (!route) return;
		const latitude = routeLatitude(route);
		if (latitude >= 40 && latitude <= 47 && trackSelect.value !== String(latitude)) {
			trackSelect.value = String(latitude);
			loadSection(latitude, null, null, true);
		}
	});
	map.on("eledata_added eledata_clear", ({ type }) => {
		const placeholder = document.querySelector(".chart-placeholder");
		if (placeholder) placeholder.style.display = type === "eledata_added" ? "none" : "";
	});

	routes.addTo(map);
	map.attributionControl.addAttribution(
		'Map data: &copy; <a href="https://github.com/adoroszlai">Attila Doroszlai</a> (<a href="https://github.com/adoroszlai/joebed/blob/gh-pages/LICENSE.md">MIT License</a>)'
	);

	const baseMaps = {
		"GEBCO 2019": L.tileLayer.wms(
			"https://www.gebco.net/data_and_products/gebco_web_services/2019/mapserv?",
			{
				layers: "GEBCO_2019_Grid",
				attribution: "GEBCO Compilation Group (2020)",
			}
		),
		OpenStreetMap: L.tileLayer(
			"https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
			{
				attribution:
					'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
			}
		),
	};

	L.control.layers(baseMaps, null, { position: "topleft" }).addTo(map);
	baseMaps.OpenStreetMap.addTo(map);
	L.control.zoom({ position: "bottomright" }).addTo(map);
	loadSection(Number(trackSelect.value), null, null, true);
})();
