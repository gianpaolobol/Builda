"""Run a spatially separated diagnostic against Bologna's public CTC API."""

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isfinite, log
from pathlib import Path
from statistics import mean
from urllib.parse import urlencode
from urllib.request import urlopen

from builda.contracts import Case, Problem
from builda.evolution import run
from builda.program import Program

PROTOCOL = "bologna-ctc-height-diagnostic-v1"
SOURCE = "https://opendata.comune.bologna.it/api/explore/v2.1/catalog/datasets/c_a944ctc_edifici_pl/records"
SOURCE_LICENSE = "CC BY 4.0"
SOURCE_CREDIT = "Comune di Bologna – Sistema Informativo Territoriale, Carta Tecnica Comunale"
FIELDS = "codice_ogg,geo_shape,area_ogg,perimetro,altezza_gr"
LIMIT = 100
MAX_BYTES = 2_000_000
CENTRE_HEIGHT_METRES = 12
MINIMUM_GAIN = 0.20
SEED = 42
BUDGET = 256


@dataclass(frozen=True)
class Block:
    name: str
    bbox: tuple[float, float, float, float]

    @property
    def url(self) -> str:
        w, s, e, n = self.bbox
        polygon = f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"
        query = urlencode({
            "select": FIELDS, "limit": LIMIT, "order_by": "codice_ogg",
            "where": f"intersects(geo_shape, geom'{polygon}') AND altezza_gr > 0",
        })
        return f"{SOURCE}?{query}"

    def contains(self, point: list[float]) -> bool:
        w, s, e, n = self.bbox
        return w < point[0] < e and s < point[1] < n


DEVELOPMENT = (
    Block("borgo-panigale", (11.274, 44.510, 11.285, 44.519)),
    Block("barca", (11.286, 44.487, 11.298, 44.495)),
    Block("santa-viola", (11.292, 44.504, 11.305, 44.514)),
)
VALIDATION = (
    Block("porto", (11.320, 44.505, 11.331, 44.514)),
    Block("centro", (11.335, 44.492, 11.347, 44.502)),
    Block("colli", (11.326, 44.461, 11.341, 44.473)),
)
HOLDOUT = (
    Block("savena", (11.381, 44.469, 11.396, 44.480)),
    Block("san-donato", (11.377, 44.502, 11.389, 44.512)),
    Block("pilastro", (11.392, 44.510, 11.405, 44.522)),
)
BLOCKS = {"development": DEVELOPMENT + VALIDATION, "holdout": HOLDOUT}


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def read_limited(path: Path) -> bytes:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"payload exceeds size limit: {path.name}")
    return raw


def cases_from(raw: bytes, block: Block) -> dict[int, Case]:
    payload = json.loads(raw)
    rows = payload["results"]
    if type(rows) is not list or not 1 <= len(rows) <= LIMIT:
        raise ValueError(f"unexpected number of source rows for {block.name}")
    cases = {}
    for row in rows:
        geometry = row["geo_shape"]["geometry"]
        coordinates = geometry["coordinates"]
        if geometry["type"] == "Polygon":
            coordinates = [coordinates]
        elif geometry["type"] != "MultiPolygon":
            continue
        points = [point for polygon in coordinates for ring in polygon for point in ring]
        if not points or not all(block.contains(point) for point in points):
            continue
        area, perimeter, height = (row[key] for key in ("area_ogg", "perimetro", "altezza_gr"))
        if not all(type(value) in (int, float) and isfinite(value) and value > 0
                   for value in (area, perimeter, height)):
            continue
        code = row["codice_ogg"]
        if type(code) is not int or code in cases:
            raise ValueError(f"invalid or duplicate site identifier in {block.name}")
        cases[code] = Case((2 * log(area / 100), 2 * log(perimeter / 50)),
                           height - CENTRE_HEIGHT_METRES)
    if not cases:
        raise ValueError(f"no eligible geometries inside {block.name}")
    return cases


def acquire(partition: str, destination: Path) -> None:
    """Save raw responses and the manifest into a new directory."""
    destination.mkdir(parents=True, exist_ok=False)
    entries = []
    for block in BLOCKS[partition]:
        with urlopen(block.url, timeout=20) as response:
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError(f"payload exceeds size limit: {block.name}")
            metadata = {"last_modified": response.headers.get("Last-Modified"),
                        "etag": response.headers.get("ETag")}
        rows = cases_from(raw, block)
        (destination / f"{block.name}.json").write_bytes(raw)
        entries.append({
            "name": block.name, "bbox_wgs84": block.bbox, "url": block.url,
            "sha256": digest(raw), "rows": len(rows), **metadata,
            "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        })
    manifest = {"protocol": PROTOCOL, "partition": partition, "source": SOURCE,
                "license": SOURCE_LICENSE, "credit": SOURCE_CREDIT, "blocks": entries}
    write_new(destination / "manifest.json", manifest)
    print(json.dumps({"destination": str(destination), "manifest": manifest}, indent=2))


def write_new(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def load_partition(directory: Path, partition: str) -> tuple[str, dict[str, dict[int, Case]]]:
    raw_manifest = read_limited(directory / "manifest.json")
    manifest = json.loads(raw_manifest)
    if (manifest["protocol"], manifest["partition"], manifest["source"],
        manifest["license"], manifest["credit"]) != (PROTOCOL, partition, SOURCE, SOURCE_LICENSE, SOURCE_CREDIT):
        raise ValueError("snapshot manifest does not match the diagnostic protocol")
    blocks = BLOCKS[partition]
    if len(manifest["blocks"]) != len(blocks):
        raise ValueError("snapshot contains the wrong blocks")
    ids = set()
    cases = {}
    for block, entry in zip(blocks, manifest["blocks"]):
        raw = read_limited(directory / f"{block.name}.json")
        expected = (block.name, list(block.bbox), block.url, digest(raw))
        if (entry["name"], entry["bbox_wgs84"], entry["url"], entry["sha256"]) != expected:
            raise ValueError(f"snapshot integrity check failed for {block.name}")
        rows = cases_from(raw, block)
        if entry["rows"] != len(rows) or ids.intersection(rows):
            raise ValueError(f"duplicate or unexpected site count for {block.name}")
        ids.update(rows)
        cases[block.name] = rows
    return digest(raw_manifest), cases


def train(snapshot: Path, output: Path, database: Path) -> None:
    manifest_sha, cases = load_partition(snapshot, "development")
    development = tuple(case for block in DEVELOPMENT for case in cases[block.name].values())
    validation = tuple(case for block in VALIDATION for case in cases[block.name].values())
    problem = Problem(PROTOCOL, 2, Program((0, 0), 0), (development, validation, None),
                      MINIMUM_GAIN, manifest_sha)
    result = run(problem, seed=SEED, budget=BUDGET, database=database)
    frozen = {"protocol": PROTOCOL, "development_manifest_sha256": manifest_sha,
              "builda_experiment_id": result["id"], "seed": SEED, "budget": BUDGET,
              "program": result["champion"], "program_sha256": result["champion_sha256"],
              "validation_mae_m": result["champion_validation_mae"]}
    write_new(output, frozen)
    print(json.dumps(frozen, indent=2))


def scores(program: Program, cases: tuple[Case, ...]) -> dict:
    return {
        "rows": len(cases),
        "constant_mae_m": mean(abs(case.target) for case in cases),
        "area_rule_mae_m": mean(abs(max(5, min(25, 8 + 1.5 * case.features[0]))
                                   - CENTRE_HEIGHT_METRES - case.target) for case in cases),
        "builda_mae_m": mean(abs(program.predict(case.features) - case.target) for case in cases),
    }


def evaluate(development: Path, holdout: Path, frozen_path: Path) -> None:
    frozen_raw = read_limited(frozen_path)
    frozen = json.loads(frozen_raw)
    development_sha, development_cases = load_partition(development, "development")
    if frozen["protocol"] != PROTOCOL or development_sha != frozen["development_manifest_sha256"]:
        raise ValueError("frozen model does not match the development snapshot")
    program = Program.from_dict(frozen["program"])
    if program.fingerprint != frozen["program_sha256"]:
        raise ValueError("frozen model fingerprint mismatch")
    holdout_sha, holdout_cases = load_partition(holdout, "holdout")
    development_ids = {code for block in development_cases.values() for code in block}
    if any(development_ids.intersection(block) for block in holdout_cases.values()):
        raise ValueError("overlapping site IDs across training and holdout")
    all_cases = tuple(case for block in holdout_cases.values() for case in block.values())
    totals = scores(program, all_cases)
    reference_mae = min(totals["constant_mae_m"], totals["area_rule_mae_m"])
    gain = 1 - totals["builda_mae_m"] / reference_mae if reference_mae > 0 else 0.0
    report = {"protocol": PROTOCOL, "development_manifest_sha256": development_sha,
              "holdout_manifest_sha256": holdout_sha, "frozen_model_sha256": digest(frozen_raw),
              "program_sha256": program.fingerprint, "holdout": totals,
              "by_block": {name: scores(program, tuple(block.values())) for name, block in holdout_cases.items()},
              "relative_gain_against_best_reference": gain, "minimum_gain": MINIMUM_GAIN,
              "diagnostic_passed": gain >= MINIMUM_GAIN}
    print(json.dumps(report, indent=2, allow_nan=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    acquisition = commands.add_parser("acquire")
    acquisition.add_argument("partition", choices=BLOCKS)
    acquisition.add_argument("output", type=Path)
    fitting = commands.add_parser("train")
    fitting.add_argument("development", type=Path)
    fitting.add_argument("program", type=Path)
    fitting.add_argument("--database", type=Path, required=True)
    assessment = commands.add_parser("evaluate")
    assessment.add_argument("development", type=Path)
    assessment.add_argument("holdout", type=Path)
    assessment.add_argument("program", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "acquire":
            acquire(args.partition, args.output)
        elif args.command == "train":
            train(args.development, args.program, args.database)
        else:
            evaluate(args.development, args.holdout, args.program)
    except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
