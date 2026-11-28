"""Convert complete bounded OSM ways and multipolygons into natural layers."""

from datetime import datetime
from hashlib import sha256
import json

from .geometry import (MAX_TOPOLOGY_COMPARISONS, ring_orientation,
                       validate_polygon_rings, validate_simple_ring)
from .osm_relations import assemble_relation
from .world_explorer import MAX_POSITIONS, _polygons, _string

MAX_ELEMENTS = 2048
TAG_FIELDS = ("natural", "landuse", "water", "leaf_type", "leaf_cycle", "name")


def _date(value: object) -> str:
    value = _string(value)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("Source timestamp requires timezone.")
    except ValueError as error:
        raise ValueError("Invalid source timestamp.") from error
    return value


def _layer(tags):
    if type(tags) is not dict:
        raise ValueError("Expected OSM tags.")
    if tags.get("natural") == "water":
        return "water"
    if tags.get("natural") == "wood" or tags.get("landuse") == "forest":
        return "woodland"
    return None


def _feature(element, key, layer, polygon):
    version = element.get("version")
    if type(version) is not int or version < 1:
        raise ValueError("Expected an OSM version for a supported element.")
    changed_at = _date(element.get("timestamp"))
    tags = element.get("tags", {})
    source_tags = {field: _string(tags[field]) for field in TAG_FIELDS if field in tags}
    return {
        "type": "Feature", "id": key, "geometry": polygon,
        "properties": {
            "layer": layer, "geometry_kind": "derived", "semantic_kind": "source-reported",
            "source": {"id": f"https://www.openstreetmap.org/{key}",
                       "version": str(version), "license": "ODbL-1.0"},
            "source_tags": source_tags, "source_updated_at": changed_at,
        },
    }


def _check_antimeridian(rings):
    if any(abs(a[0] - b[0]) > 180 for ring in rings for a, b in zip(ring, ring[1:])):
        raise ValueError("Antimeridian rings require splitting before import.")


def natural_tile(snapshot: object, tile_id: str) -> dict:
    if type(snapshot) is not dict or type(snapshot.get("elements")) is not list:
        raise ValueError("Expected an OSM snapshot with elements.")
    if snapshot.get("remark"):
        raise ValueError("Overpass reported an incomplete or failed response.")
    elements = snapshot["elements"]
    if len(elements) > MAX_ELEMENTS:
        raise ValueError("Natural snapshot exceeds element limit.")
    metadata = snapshot.get("osm3s", {})
    if type(metadata) is not dict:
        raise ValueError("Expected OSM snapshot metadata.")
    snapshot_date = metadata.get("timestamp_osm_base")
    snapshot_date = _date(snapshot_date) if snapshot_date is not None else None
    acquired_at = snapshot.get("acquired_at")
    acquired_at = _date(acquired_at) if acquired_at is not None else None
    if snapshot_date is None and acquired_at is None:
        raise ValueError("Expected database timestamp or acquisition timestamp.")
    tile_id = _string(tile_id)
    lookup, raw_positions, member_count = {}, 0, 0
    for element in elements:
        if type(element) is not dict:
            raise ValueError("Invalid OSM element.")
        kind, identifier = element.get("type"), element.get("id")
        if type(identifier) is not int or identifier < 1 or kind not in ("node", "way", "relation"):
            raise ValueError("Expected a typed OSM identifier.")
        key = (kind, identifier)
        if key in lookup:
            raise ValueError("Duplicate OSM element.")
        lookup[key] = element
        if type(element.get("geometry")) is list:
            raw_positions += len(element["geometry"])
        members = element.get("members", [])
        if type(members) is list:
            member_count += len(members)
            for member in members:
                if type(member) is dict and type(member.get("geometry")) is list:
                    raw_positions += len(member["geometry"])
        if raw_positions > MAX_POSITIONS or member_count > MAX_ELEMENTS:
            raise ValueError("Natural snapshot exceeds input geometry or member limit.")
    positions, topology_comparisons = 0, 0
    relations, consumed = {}, {}
    # Resolve relations before emitting standalone ways, independent of order.
    for element in elements:
        if element["type"] != "relation":
            continue
        tags = element.get("tags", {})
        layer = _layer(tags)
        if layer is None or tags.get("type") != "multipolygon" or tags.get("area") == "no":
            continue
        outers, inners, way_ids, source_members, mode = assemble_relation(
            element, lookup, MAX_POSITIONS - positions, MAX_ELEMENTS, _date
        )
        _check_antimeridian(outers + inners)
        # Structural validation before topology; holes are assigned afterwards.
        ring_geometry, count = _polygons(
            {"type": "Polygon", "coordinates": outers + inners}, MAX_POSITIONS - positions
        )
        valid_rings = ring_geometry["coordinates"]
        polygons, spent = validate_polygon_rings(
            valid_rings[:len(outers)], valid_rings[len(outers):],
            MAX_TOPOLOGY_COMPARISONS - topology_comparisons
        )
        topology_comparisons += spent
        for polygon in polygons:
            for index, ring in enumerate(polygon):
                if ring_orientation(ring) != (1 if index == 0 else -1):
                    ring.reverse()
        geometry = {"type": "Polygon", "coordinates": polygons[0]} if len(polygons) == 1 else {
            "type": "MultiPolygon", "coordinates": polygons
        }
        key = f"relation/{element['id']}"
        feature = _feature(element, key, layer, geometry)
        feature["properties"].update(source_members=source_members, assembly_mode=mode)
        relations[element["id"]] = feature
        for way_id in way_ids:
            consumed.setdefault(way_id, set()).add(layer)
        positions += count
    features, skipped = [], []
    for element in elements:
        kind, identifier = element["type"], element["id"]
        key = f"{kind}/{identifier}"
        if kind == "relation" and identifier in relations:
            features.append(relations[identifier])
            continue
        if kind != "way":
            skipped.append({"id": key, "reason": "unsupported_element_type"})
            continue
        tags = element.get("tags", {})
        layer = _layer(tags)
        if identifier in consumed and (layer is None or consumed[identifier] == {layer}):
            skipped.append({"id": key, "reason": "consumed_multipolygon_member"})
            continue
        if layer is None:
            skipped.append({"id": key, "reason": "unsupported_tags"})
            continue
        if tags.get("area") == "no":
            skipped.append({"id": key, "reason": "explicit_non_area"})
            continue
        geometry = element.get("geometry")
        if type(geometry) is not list or len(geometry) < 4:
            skipped.append({"id": key, "reason": "missing_or_open_geometry"})
            continue
        if len(geometry) > MAX_POSITIONS - positions:
            raise ValueError("Natural layer exceeds position limit.")
        ring = []
        for point in geometry:
            if type(point) is not dict or not {"lon", "lat"} <= point.keys():
                raise ValueError("Expected longitude and latitude in OSM geometry.")
            ring.append([point["lon"], point["lat"]])
        if ring[0] != ring[-1]:
            skipped.append({"id": key, "reason": "open_way"})
            continue
        polygon, count = _polygons({"type": "Polygon", "coordinates": [ring]}, MAX_POSITIONS - positions)
        ring = polygon["coordinates"][0]
        _check_antimeridian([ring])
        topology_comparisons += validate_simple_ring(
            ring, MAX_TOPOLOGY_COMPARISONS - topology_comparisons
        )
        signed_area = ring_orientation(ring)
        if signed_area == 0:
            raise ValueError("Natural polygon has zero signed area.")
        if signed_area < 0:
            ring.reverse()
        features.append(_feature(element, key, layer, polygon))
        positions += count
    fingerprint = sha256(json.dumps(features, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {
        "type": "FeatureCollection", "schema": "builda.natural-tile.v1",
        "tile_id": tile_id, "features": features, "skipped": skipped,
        "coverage": "closed-way-and-complete-multipolygon-subset" if relations else "closed-way-subset",
        "validation": "simple-planar-polygons-with-disjoint-holes" if relations else "simple-planar-exterior-rings",
        "topology_verified": True,
        "topology_scope": "each-feature-polygon" if relations else "each-exterior-ring",
        "topology_comparisons": topology_comparisons,
        "data_timestamp": snapshot_date, "acquired_at": acquired_at,
        "attribution": "© OpenStreetMap contributors",
        "license": "ODbL-1.0", "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "content_sha256": fingerprint,
    }
