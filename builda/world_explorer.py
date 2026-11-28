"""Offline building-tile adapter for World Explorer experiments."""

from collections.abc import Set
from math import isfinite

from .program import Program

INPUT_SCHEMA = "builda.building-tile.v1"
FEATURE_SCHEMA = "synthetic-building-heights-v1"
OUTPUT_SCHEMA = "builda.extrusion-tile.v1"
MAX_BUILDINGS = 2048
MAX_POSITIONS = 65_536


def _object(value: object, required: Set[str], optional: Set[str] = frozenset()) -> dict:
    if type(value) is not dict or not required <= value.keys() or value.keys() - required - optional:
        raise ValueError("Unexpected object fields in tile.")
    return value


def _string(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > 256:
        raise ValueError("Expected a short non-empty tile string.")
    return value


def _number(value: object, minimum: float, maximum: float) -> float:
    if type(value) not in (int, float) or not minimum <= value <= maximum or not isfinite(value):
        raise ValueError(f"Expected a finite number in [{minimum}, {maximum}].")
    return float(value)


def _source(value: object) -> dict:
    source = _object(value, {"id", "version", "license"})
    return {field: _string(source[field]) for field in ("id", "version", "license")}


def _polygons(value: object, remaining_positions: int) -> tuple[dict, int]:
    geometry = _object(value, {"type", "coordinates"})
    kind = geometry["type"]
    if kind not in ("Polygon", "MultiPolygon"):
        raise ValueError("Expected a GeoJSON Polygon or MultiPolygon.")
    raw_polygons = [geometry["coordinates"]] if kind == "Polygon" else geometry["coordinates"]
    if type(raw_polygons) is not list or not 1 <= len(raw_polygons) <= remaining_positions // 4:
        raise ValueError("Invalid polygon list.")
    polygons = []
    count = 0
    for polygon in raw_polygons:
        if type(polygon) is not list or not 1 <= len(polygon) <= (remaining_positions - count) // 4:
            raise ValueError("Invalid polygon rings.")
        rings = []
        for ring in polygon:
            if type(ring) is not list or not 4 <= len(ring) <= remaining_positions - count:
                raise ValueError("Position limit or minimum ring size exceeded.")
            points = []
            for point in ring:
                if type(point) is not list or len(point) != 2:
                    raise ValueError("Expected a longitude and latitude pair.")
                points.append([_number(point[0], -180, 180), _number(point[1], -90, 90)])
            if points[0] != points[-1] or len({tuple(point) for point in points[:-1]}) < 3:
                raise ValueError("Expected a closed non-degenerate ring.")
            rings.append(points)
            count += len(points)
        polygons.append(rings)
    return {"type": kind, "coordinates": polygons[0] if kind == "Polygon" else polygons}, count


def infer_tile(value: object, program: Program) -> dict:
    """Return WGS84 footprints with measured or experimental heights in metres.

    The envelope carries schema, feature_schema, tile_id and buildings.
    Each building carries an id, a GeoJSON footprint, its provenance kind and
    its source (id, version, license). Supply a measured_height object
    (metres, reference and source) or three synthetic features ordered as
    storey, footprint and roof proxies. Measured heights take precedence.

    The adapter checks geometry structure and bounds. External processing
    stages handle topology, projection, clipping and mesh generation.
    """
    if type(program) is not Program or len(program.weights) != 3:
        raise ValueError("Expected a three-feature Builda program.")

    tile = _object(value, {"schema", "feature_schema", "tile_id", "buildings"})
    if tile["schema"] != INPUT_SCHEMA or tile["feature_schema"] != FEATURE_SCHEMA:
        raise ValueError("Unsupported tile or feature schema.")
    tile_id = _string(tile["tile_id"])
    buildings = tile["buildings"]
    if type(buildings) is not list or len(buildings) > MAX_BUILDINGS:
        raise ValueError("Invalid building list.")

    features = []
    identifiers = set()
    positions = 0
    fingerprint = program.fingerprint
    for value in buildings:
        building = _object(
            value, {"id", "footprint", "footprint_kind", "footprint_source"},
            {"measured_height", "features"},
        )
        identifier = _string(building["id"])
        if identifier in identifiers:
            raise ValueError("Duplicate building identifier.")
        identifiers.add(identifier)
        geometry, vertices = _polygons(building["footprint"], MAX_POSITIONS - positions)
        positions += vertices
        footprint_kind = building["footprint_kind"]
        if footprint_kind not in ("measured", "derived", "inferred"):
            raise ValueError("Expected footprint provenance kind.")
        properties = {
            "footprint_kind": footprint_kind,
            "footprint_source": _source(building["footprint_source"]),
        }
        if "features" in building:
            raw = building["features"]
            if type(raw) is not list or len(raw) != 3:
                raise ValueError("Expected three synthetic building features.")
            metrics = tuple(
                _number(value, minimum, maximum)
                for value, (minimum, maximum) in zip(raw, ((-4, 4), (-4, 4), (-1, 1)))
            )
            if any(not value.is_integer() for value in metrics) or metrics[2] not in (-1, 1):
                raise ValueError("Invalid synthetic building feature.")
        else:
            metrics = None
        if "measured_height" in building:
            height = _object(building["measured_height"], {"metres", "reference", "source"})
            reference = height["reference"]
            if reference not in ("base-to-eaves", "base-to-roof"):
                raise ValueError("Expected measured height reference.")
            properties.update(
                height_m=_height(height["metres"]),
                height_kind="measured",
                height_reference=reference,
                height_source=_source(height["source"]),
            )
        else:
            if metrics is None:
                raise ValueError("Expected a measured height or synthetic building features.")
            properties.update(
                height_m=_height(program.predict(metrics)),
                height_kind="inferred",
                height_reference="synthetic",
                height_source={"program_sha256": fingerprint, "feature_schema": FEATURE_SCHEMA},
            )
        features.append(
            {"type": "Feature", "id": identifier, "geometry": geometry, "properties": properties}
        )

    return {"type": "FeatureCollection", "schema": OUTPUT_SCHEMA, "tile_id": tile_id, "features": features}


def _height(value: object) -> float:
    metres = _number(value, 0, 2000)
    if metres <= 0:
        raise ValueError("Building height must be positive.")
    return metres
