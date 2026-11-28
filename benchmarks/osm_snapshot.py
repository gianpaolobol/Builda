"""Normalize a bounded official OSM XML response to attributed closed ways.

This command is an offline transformation. Acquisition and source response
hashes belong in the companion receipt. Contributor account fields are omitted.
Only complete closed water/woodland ways are retained; relations are excluded.
"""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import xml.etree.ElementTree as ET

MAX_XML_BYTES = 16 * 1024 * 1024
MAX_WAYS = 2048
MAX_POSITIONS = 65536
TAG_FIELDS = ("natural", "landuse", "water", "leaf_type", "leaf_cycle", "name")


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timezone-aware acquisition and source dates required.")
    return value


def normalize_xml(raw, acquired_at, source_url, layer="all"):
    # Official map responses are UTF-8. Reject NUL-bearing encodings before
    # parsing so UTF-16/32 cannot bypass the declaration checks below.
    if len(raw) > MAX_XML_BYTES or b"\x00" in raw or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("OSM XML exceeds input contract.")
    if layer not in ("all", "water", "woodland"):
        raise ValueError("Unsupported natural layer.")
    if not source_url.startswith("https://api.openstreetmap.org/api/0.6/map?bbox="):
        raise ValueError("Expected the official OSM map API source URL.")
    timestamp(acquired_at)
    root = ET.fromstring(raw)
    if root.tag != "osm":
        raise ValueError("Expected an OSM XML response.")
    nodes = {}
    for node in root.findall("node"):
        identifier = int(node.attrib["id"])
        lon, lat = float(node.attrib["lon"]), float(node.attrib["lat"])
        if identifier < 1 or identifier in nodes or not (isfinite(lon) and isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError("Invalid or duplicate OSM node.")
        nodes[identifier] = {"lat": lat, "lon": lon}
    elements, skipped = [], []
    positions = 0
    for way in root.findall("way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}
        kind = ("water" if tags.get("natural") == "water" else "woodland"
                if tags.get("natural") == "wood" or tags.get("landuse") == "forest" else None)
        if kind is None or layer not in ("all", kind):
            continue
        identifier = int(way.attrib["id"])
        refs = [int(node.attrib["ref"]) for node in way.findall("nd")]
        if tags.get("area") == "no":
            skipped.append({"id": f"way/{identifier}", "reason": "explicit_non_area"})
            continue
        if len(refs) < 4 or refs[0] != refs[-1]:
            skipped.append({"id": f"way/{identifier}", "reason": "open_way"})
            continue
        if any(ref not in nodes for ref in refs):
            skipped.append({"id": f"way/{identifier}", "reason": "missing_nodes"})
            continue
        positions += len(refs)
        if positions > MAX_POSITIONS or len(elements) >= MAX_WAYS:
            raise ValueError("Normalized snapshot exceeds natural input limits.")
        version = int(way.attrib["version"])
        if identifier < 1 or version < 1:
            raise ValueError("Expected positive OSM identifiers and versions.")
        elements.append({"type": "way", "id": identifier, "version": version,
                         "timestamp": timestamp(way.attrib["timestamp"]), "nodes": refs,
                         "geometry": [nodes[ref] for ref in refs],
                         "tags": {key: tags[key] for key in TAG_FIELDS if key in tags}})
    elements.sort(key=lambda element: element["id"])
    if len({element["id"] for element in elements}) != len(elements):
        raise ValueError("Duplicate supported OSM way.")
    return ({"version": 0.6, "generator": "Builda normalization of official OSM map XML",
             "elements": elements, "acquired_at": acquired_at, "source_url": source_url},
            {"closed_ways": len(elements), "positions": positions, "skipped": skipped,
             "excluded_relations": len(root.findall("relation")),
             "coverage": "complete-closed-ways-selected-from-bounded-map-response"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_xml", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--acquired-at", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--layer", choices=("all", "water", "woodland"), default="all")
    args = parser.parse_args()
    with args.source_xml.open("rb") as stream:
        raw = stream.read(MAX_XML_BYTES + 1)
    snapshot, report = normalize_xml(raw, args.acquired_at, args.source_url, args.layer)
    payload = (json.dumps(snapshot, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as stream:
        stream.write(payload)
    print(json.dumps({**report, "source_payload_sha256": sha256(raw).hexdigest(),
                      "snapshot_sha256": sha256(payload).hexdigest(),
                      "snapshot_bytes": len(payload)}, indent=2))


if __name__ == "__main__":
    main()
