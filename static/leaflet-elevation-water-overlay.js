(function (L) {
	"use strict";

	const SVG_NAMESPACE = "http://www.w3.org/2000/svg";
	let overlayCount = 0;

	function createSvgElement(name, attributes) {
		const element = document.createElementNS(SVG_NAMESPACE, name);
		for (const [key, value] of Object.entries(attributes)) {
			element.setAttribute(key, String(value));
		}
		return element;
	}

	function colorFor(value, minimum, maximum, metric) {
		const fraction = maximum === minimum ? 0.5 : Math.max(0, Math.min(1, (value - minimum) / (maximum - minimum)));
		if (metric === "temperature") {
			return `hsl(211 85% ${28 + fraction * 52}%)`;
		}
		return `hsl(${210 - fraction * 205} 75% 48%)`;
	}

	function formatValue(value, unit) {
		return `${Number(value).toFixed(2)} ${unit}`;
	}

	L.control.elevationWaterOverlay = function (elevationControl) {
		if (!elevationControl || typeof elevationControl.on !== "function") {
			throw new TypeError("An initialized Leaflet Elevation control is required.");
		}

		const clipId = `water-profile-clip-${++overlayCount}`;
		let data = null;
		let metric = "salinity";

		function clearOverlay() {
			const chartState = elevationControl._chart;
			const chartGroup = chartState && chartState._chart && chartState._chart.g;
			if (!chartGroup) return;
			const group = Array.from(chartGroup.children).find((child) =>
				child.classList.contains("water-property-overlay")
			);
			if (group) group.replaceChildren();
		}

		function render() {
			const chartState = elevationControl._chart;
			if (!data || !chartState) {
				clearOverlay();
				return;
			}

			const chart = chartState && chartState._chart;
			const svg = chartState && chartState._container;
			const chartGroup = chart && chart.g;
			const areaPane = chart && chart.panes && chart.panes.area;
			const xScale = chartState && chartState._x;
			const yScale = chartState && chartState._y;
			const columns = data.columns;
			const cells = data.cells;
			const profile = chartState._data;

			if (
				!chart ||
				!svg ||
				!chartGroup ||
				!areaPane ||
				typeof xScale !== "function" ||
				typeof yScale !== "function" ||
				!Array.isArray(columns) ||
				!Array.isArray(cells) ||
				!Array.isArray(profile)
			) {
				throw new Error("The Leaflet Elevation chart structure is not compatible with the water overlay.");
			}

			const width = chart._width;
			const height = chart._height;
			// The package exposes chart updates, but no public SVG overlay hook.
			const profilePoints = profile
				.filter((point) => Number.isFinite(point.dist) && Number.isFinite(point.z))
				.map((point) => [xScale(point.dist), yScale(point.z)])
				.filter(([x, y]) => Number.isFinite(x) && Number.isFinite(y));
			if (profilePoints.length < 2) {
				clearOverlay();
				return;
			}
			if (!Number.isFinite(width) || !Number.isFinite(height)) {
				throw new Error("The Leaflet Elevation chart dimensions are unavailable.");
			}

			let clipPath = svg.querySelector(`#${clipId}`);
			const definitions = svg.querySelector("defs");
			if (!definitions) {
				throw new Error("The Leaflet Elevation chart does not contain SVG definitions for clipping.");
			}
			if (!clipPath) {
				clipPath = createSvgElement("clipPath", {
					id: clipId,
					clipPathUnits: "userSpaceOnUse",
				});
				definitions.appendChild(clipPath);
			}

			const polygon = clipPath.querySelector("polygon") || createSvgElement("polygon", {});
			polygon.setAttribute(
				"points",
				[
					[0, 0],
					[width, 0],
					...profilePoints.slice().reverse(),
				]
					.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`)
					.join(" ")
			);
			if (!polygon.parentNode) clipPath.appendChild(polygon);

			let overlayGroup = Array.from(chartGroup.children).find((child) =>
				child.classList.contains("water-property-overlay")
			);
			if (!overlayGroup) {
				overlayGroup = createSvgElement("g", {
					class: "water-property-overlay",
					"pointer-events": "none",
				});
				chartGroup.insertBefore(overlayGroup, areaPane.nextSibling);
			}
			overlayGroup.setAttribute("clip-path", `url(#${clipId})`);
			overlayGroup.replaceChildren();

			const valueKey = metric === "temperature" ? "mean_temperature" : "mean_salinity";
			const sampleCountKey = metric === "temperature" ? "temperature_sample_count" : "sample_count";
			const stationCountKey = metric === "temperature" ? "temperature_station_count" : "station_count";
			const range = metric === "temperature" ? data.temperature_range : data.salinity_range;
			if (!Array.isArray(range) || range.length !== 2) return;

			const sortedColumns = columns.slice().sort((a, b) => a.longitude_bin - b.longitude_bin);
			const columnBounds = new Map();
			for (let index = 0; index < sortedColumns.length; index += 1) {
				const column = sortedColumns[index];
				const center = Number(column.distance_km);
				const previous = sortedColumns[index - 1];
				const next = sortedColumns[index + 1];
				const left = previous
					? (Number(previous.distance_km) + center) / 2
					: next
						? center - (Number(next.distance_km) - center) / 2
						: center - 0.5;
				const right = next
					? (center + Number(next.distance_km)) / 2
					: previous
						? center + (center - Number(previous.distance_km)) / 2
						: center + 0.5;
				columnBounds.set(column.longitude_bin, [left, right]);
			}

			for (const cell of cells) {
				const value = cell[valueKey];
				const bounds = columnBounds.get(cell.longitude_bin);
				if (typeof value !== "number" || !Number.isFinite(value) || !bounds) continue;

				const xStart = xScale(bounds[0]);
				const xEnd = xScale(bounds[1]);
				const yStart = yScale(-cell.min_depth_m);
				const yEnd = cell.max_depth_m === null ? height : yScale(-cell.max_depth_m);
				if (![xStart, xEnd, yStart, yEnd].every(Number.isFinite)) continue;

				const rectangle = createSvgElement("rect", {
					x: Math.min(xStart, xEnd),
					y: Math.min(yStart, yEnd),
					width: Math.abs(xEnd - xStart),
					height: Math.abs(yEnd - yStart),
					fill: colorFor(value, range[0], range[1], metric),
					"fill-opacity": 0.48,
					stroke: "#263238",
					"stroke-opacity": 0.22,
					"stroke-width": 0.35,
					"data-depth-band": cell.depth_band,
					"data-value": value,
				});
				const unit = metric === "temperature" ? "°C" : "PSU";
				const stationLabel = cell[stationCountKey] === 1 ? "station" : "stations";
				const title = createSvgElement("title", {});
				title.textContent = `${cell.depth_band} m; ${formatValue(value, unit)}; ${cell[sampleCountKey]} samples at ${cell[stationCountKey]} ${stationLabel}`;
				rectangle.appendChild(title);
				overlayGroup.appendChild(rectangle);
			}
		}

		elevationControl.on("elechart_updated", render);
		elevationControl.on("eledata_clear", clearOverlay);

		return {
			setData(nextData, nextMetric) {
				data = nextData;
				metric = nextMetric === "temperature" ? "temperature" : "salinity";
				render();
			},
		};
	};
})(L);
