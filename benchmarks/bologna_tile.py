"""Export a public Bologna CTC snapshot as a World Explorer reference tile."""

import argparse
import json
from math import isfinite
from pathlib import Path

from benchmarks.bologna import SOURCE, SOURCE_LICENSE, digest, read_limited, write_new
from builda.program import Program
from builda.world_explorer import FEATURE_SCHEMA, INPUT_SCHEMA, MAX_BUILDINGS, infer_tile


def export_tile(snapshot: Path, tile_id: str) -> dict:
    raw = read_limited(snapshot)
    rows = json.loads(raw)["results"]
    if type(rows) is not list or not 1 <= len(rows) <= MAX_BUILDINGS:
        raise ValueError("Expected a bounded, nonempty CTC snapshot.")
    source = {"id": SOURCE, "version": digest(raw), "license": SOURCE_LICENSE}
    buildings = []
    for row in rows:
        identifier = row["codice_ogg"]
        if type(identifier) is not int:
            raise ValueError("Invalid CTC identifier.")
        base, eaves, height = (row[field] for field in ("quota_pied", "quota_gron", "altezza_gr"))
        if not all(type(value) in (int, float) and isfinite(value) for value in (base, eaves, height)):
            raise ValueError(f"Invalid CTC measurements for {identifier}.")
        if height <= 0 or abs((eaves - base) - height) > 0.02:
            raise ValueError(f"Inconsistent base and eaves measurements for {identifier}.")
        buildings.append({
            "id": str(identifier),
            "footprint": row["geo_shape"]["geometry"],
            "footprint_kind": "measured",
            "footprint_source": source,
            "measured_height": {"metres": height, "reference": "base-to-eaves", "source": source},
        })

    # The shared adapter takes the stored height for every supplied CTC volume.
    return infer_tile({
        "schema": INPUT_SCHEMA, "feature_schema": FEATURE_SCHEMA,
        "tile_id": tile_id, "buildings": buildings,
    }, Program((0, 0, 0), 0))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tile-id", required=True)
    args = parser.parse_args()
    try:
        write_new(args.output, export_tile(args.snapshot, args.tile_id))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
