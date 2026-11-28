"""Validated projected height grids and bounded, representation-neutral meshes."""

from datetime import datetime
from hashlib import sha256
import json
from math import atan, degrees, hypot, isfinite

MAX_SIDE = 257
METRIC_CRS = {"EPSG:7791", "EPSG:25832", "EPSG:25833", "EPSG:32632", "EPSG:32633"}


def number(value: object, minimum: float, maximum: float) -> float:
    if type(value) not in (int, float) or not minimum <= value <= maximum or not isfinite(value):
        raise ValueError("Expected a finite number within terrain bounds.")
    return float(value)


def short_string(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > 512:
        raise ValueError("Expected a nonempty metadata string.")
    return value


def terrain_mesh(value: object) -> dict:
    """Preserve sample elevations in a north-up metre grid.

    origin_xy is the centre of the north-west sample. Cell spacing is positive.
    slope_degrees uses row-major grid indexing, including null samples.
    Null elevations remain missing. A quad is emitted only with four valid
    corners. No projection, vertical-datum conversion or gap filling occurs.
    """
    required = {
        "schema", "tile_id", "horizontal_crs", "vertical_datum", "origin_xy",
        "spacing_xy", "elevations_m", "source",
    }
    if type(value) is not dict or set(value) != required or value["schema"] != "builda.terrain-grid.v1":
        raise ValueError("Unsupported terrain grid schema.")
    if type(value["horizontal_crs"]) is not str or value["horizontal_crs"] not in METRIC_CRS:
        raise ValueError("Unsupported metric CRS for terrain MVP.")
    tile_id = short_string(value["tile_id"])
    datum = short_string(value["vertical_datum"])
    vectors = []
    for name, minimum, maximum in (("origin_xy", -10_000_000, 10_000_000), ("spacing_xy", 0.001, 100_000)):
        vector = value[name]
        if type(vector) is not list or len(vector) != 2:
            raise ValueError("Expected two grid coordinates.")
        vectors.append([number(item, minimum, maximum) for item in vector])
    (origin_x, origin_y), (spacing_x, spacing_y) = vectors
    source = value["source"]
    if type(source) is not dict or set(source) != {"id", "version", "license", "acquired_at"}:
        raise ValueError("Expected source identity, version, license and acquisition date.")
    source = {key: short_string(item) for key, item in source.items()}
    try:
        date = datetime.fromisoformat(source["acquired_at"].replace("Z", "+00:00"))
        if date.tzinfo is None:
            raise ValueError("Acquisition timestamp needs a timezone.")
    except ValueError as error:
        raise ValueError("Expected an acquisition timestamp with timezone.") from error

    rows = value["elevations_m"]
    if type(rows) is not list or not 2 <= len(rows) <= MAX_SIDE:
        raise ValueError("Terrain grid requires between 2 and 257 rows.")
    if type(rows[0]) is not list or not 2 <= len(rows[0]) <= MAX_SIDE:
        raise ValueError("Terrain grid requires between 2 and 257 columns.")
    width = len(rows[0])
    grid = []
    for row in rows:
        if type(row) is not list or len(row) != width:
            raise ValueError("Terrain rows must have equal length.")
        grid.append([None if height is None else number(height, -12_000, 10_000) for height in row])

    columns = [list(column) for column in zip(*grid)]
    vertices = []
    indices = {}
    slopes = []
    for row_index, row in enumerate(grid):
        for column, height in enumerate(row):
            if height is None:
                slopes.append(None)
                continue
            indices[row_index, column] = len(vertices)
            vertices.append([origin_x + column * spacing_x, origin_y - row_index * spacing_y, height])
            horizontal = derivative(row, column, spacing_x)
            vertical = derivative(columns[column], row_index, spacing_y)
            slopes.append(
                degrees(atan(hypot(horizontal, vertical)))
                if horizontal is not None and vertical is not None else None
            )

    triangles = []
    for row in range(len(grid) - 1):
        for column in range(width - 1):
            corners = ((row, column), (row + 1, column), (row + 1, column + 1), (row, column + 1))
            if all(corner in indices for corner in corners):
                a, b, c, d = (indices[corner] for corner in corners)
                triangles.extend(([a, b, c], [a, c, d]))
    heights = [vertex[2] for vertex in vertices]
    canonical = {**value, "origin_xy": vectors[0], "spacing_xy": vectors[1], "elevations_m": grid}
    fingerprint = sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {
        "schema": "builda.terrain-mesh.v1", "tile_id": tile_id,
        "horizontal_crs": value["horizontal_crs"], "vertical_datum": datum,
        "units": "metre", "geometry_kind": "derived", "source": source,
        "grid_sha256": fingerprint, "vertices": vertices, "triangles": triangles,
        "slope_degrees": slopes, "slope_indexing": "row-major-grid", "grid_shape": [len(grid), width],
        "valid_samples": len(heights), "missing_samples": len(rows) * width - len(heights),
        "minimum_m": min(heights) if heights else None,
        "maximum_m": max(heights) if heights else None,
    }


def derivative(values: list[float | None], index: int, spacing: float) -> float | None:
    left, right = max(0, index - 1), min(len(values) - 1, index + 1)
    if values[left] is not None and values[right] is not None:
        return (values[right] - values[left]) / ((right - left) * spacing)
    if index > 0 and values[index - 1] is not None:
        return (values[index] - values[index - 1]) / spacing
    if index + 1 < len(values) and values[index + 1] is not None:
        return (values[index + 1] - values[index]) / spacing
    return None
