"""Local command line and HTTP interfaces for the Builda experiment engine."""

import argparse
import json
import logging
import os
import socket
import sqlite3
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile

from .evolution import STRATEGIES, run
from .problems import PROBLEM_NAMES, load_problem
from .program import Program
from .terrain import terrain_mesh
from .gltf import terrain_glb
from .natural import natural_tile
from .memory import inspect_experiment, list_experiments

DEFAULT_SEED = 42
DEFAULT_BUDGET = 64
DEFAULT_DATABASE = Path("builda.sqlite3")
MAX_BODY_BYTES = 4096
MAX_SEED = 2**32 - 1
MAX_BUDGET = 512
API_VERSION = 1
LOGGER = logging.getLogger(__name__)


def experiment_options(payload: object) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object.")
    if payload.keys() - {"problem", "seed", "budget", "strategy"}:
        raise ValueError("Unknown experiment option.")

    problem = payload.get("problem")
    seed = payload.get("seed", DEFAULT_SEED)
    budget = payload.get("budget", DEFAULT_BUDGET)
    strategy = payload.get("strategy", "evolution")
    if problem not in PROBLEM_NAMES:
        raise ValueError(f"Problem must be one of: {', '.join(PROBLEM_NAMES)}.")
    if type(seed) is not int or not 0 <= seed <= MAX_SEED:
        raise ValueError(f"Seed must be an integer in [0, {MAX_SEED}].")
    if type(budget) is not int or not 1 <= budget <= MAX_BUDGET:
        raise ValueError(f"Budget must be an integer in [1, {MAX_BUDGET}].")
    if strategy not in STRATEGIES:
        raise ValueError(f"Strategy must be one of: {', '.join(STRATEGIES)}.")
    return {"problem": load_problem(problem), "seed": seed, "budget": budget, "strategy": strategy}


def unique_keys(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("Duplicate JSON object key.")
        result[name] = value
    return result


def export_program(path: Path, result: dict) -> None:
    if result["accepted"] is not True:
        raise ValueError("The champion did not meet the acceptance threshold.")

    export_json(path, {"schema": "builda.program.v1", "program": result["champion"]})


def export_json(path: Path, artifact: dict) -> None:
    content = (json.dumps(artifact, indent=2, allow_nan=False) + "\n").encode("utf-8")
    export_bytes(path, content)


def export_bytes(path: Path, content: bytes) -> None:
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="wb", dir=path.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.link(temporary_path, path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def predict_from_artifact(path: Path, features: list[float]) -> dict:
    with path.open("rb") as stream:
        payload = stream.read(MAX_BODY_BYTES + 1)
    if len(payload) > MAX_BODY_BYTES:
        raise ValueError("Program artifact is too large.")
    artifact = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_keys)
    if type(artifact) is not dict or set(artifact) != {"schema", "program"} or (
        artifact["schema"] != "builda.program.v1"
    ):
        raise ValueError("Unsupported program artifact.")
    program = Program.from_dict(artifact["program"])
    return {"schema": "builda.prediction.v1", "program_sha256": program.fingerprint,
            "prediction": program.predict(tuple(features))}


class ExperimentServer(HTTPServer):
    def __init__(self, port: int, database: Path):
        super().__init__(("127.0.0.1", port), ExperimentHandler)
        self.database = database

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address


class ExperimentHandler(BaseHTTPRequestHandler):
    server: ExperimentServer
    server_version = "Builda/1"

    def version_string(self) -> str:
        return self.server_version

    def log_message(self, format, *args) -> None:
        return

    def reply(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps({"schema_version": API_VERSION, **payload}, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def local_request(self) -> bool:
        port = self.server.server_port
        allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        hosts = self.headers.get_all("Host", [])
        if len(hosts) == 1 and hosts[0] in allowed_hosts and "Origin" not in self.headers:
            return True
        self.reply(HTTPStatus.FORBIDDEN, {"error": "Local clients only."})
        return False

    def do_GET(self) -> None:
        if not self.local_request():
            return
        if self.path == "/v1/health":
            self.reply(HTTPStatus.OK, {"status": "ok", "problems": PROBLEM_NAMES})
            return
        self.reply(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint."})

    def do_POST(self) -> None:
        if not self.local_request():
            return
        if self.path != "/v1/experiments":
            self.reply(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint."})
            return
        if "Transfer-Encoding" in self.headers:
            self.reply(HTTPStatus.BAD_REQUEST, {"error": "Transfer-Encoding is unsupported."})
            return
        if self.headers.get_content_type() != "application/json":
            self.reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Expected application/json."})
            return

        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            self.reply(HTTPStatus.LENGTH_REQUIRED, {"error": "A valid Content-Length is required."})
            return
        length_text = lengths[0].lstrip("0") or "0"
        if len(length_text) > len(str(MAX_BODY_BYTES)) or int(length_text) > MAX_BODY_BYTES:
            self.reply(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Request body is too large."})
            return
        length = int(length_text)

        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("Incomplete request body.")
            payload = json.loads(body.decode("utf-8"), object_pairs_hook=unique_keys)
            options = experiment_options(payload)
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
            self.reply(HTTPStatus.BAD_REQUEST, {"error": "Invalid UTF-8 JSON."})
            return
        except ValueError as error:
            self.reply(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            return
        except socket.timeout:
            self.reply(HTTPStatus.REQUEST_TIMEOUT, {"error": "Request timed out."})
            return

        try:
            result = run(database=self.server.database, **options)
        except Exception:
            LOGGER.exception("Experiment failed.")
            self.reply(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Experiment failed."})
            return
        self.reply(HTTPStatus.OK, {"experiment": result})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="builda")
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="Run an offline experiment.")
    run_parser.add_argument("problem", choices=PROBLEM_NAMES)
    run_parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    run_parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    run_parser.add_argument("--strategy", choices=STRATEGIES, default="evolution")
    run_parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    run_parser.add_argument("--export", type=Path, metavar="NEW_JSON")
    prediction = commands.add_parser("predict", help="Run an exported program on one feature vector.")
    prediction.add_argument("program", type=Path)
    prediction.add_argument("features", type=float, nargs="+")
    terrain_parser = commands.add_parser("terrain", help="Convert a projected metre grid to a terrain mesh.")
    terrain_parser.add_argument("grid", type=Path)
    terrain_parser.add_argument("output", type=Path)
    terrain_parser.add_argument("--glb", action="store_true", help="Export local-coordinate glTF binary.")
    natural_parser = commands.add_parser("natural", help="Export attributed closed OSM woodland and water ways.")
    natural_parser.add_argument("snapshot", type=Path)
    natural_parser.add_argument("output", type=Path)
    natural_parser.add_argument("--tile-id", required=True)
    history_parser = commands.add_parser("history", help="List completed and unfinished local experiments.")
    history_parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    history_parser.add_argument("--limit", type=int, default=20)
    inspection_parser = commands.add_parser("inspect", help="Read one experiment and its saved attempts.")
    inspection_parser.add_argument("identifier")
    inspection_parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    serve_parser = commands.add_parser("serve", help="Start the loopback-only HTTP API.")
    serve_parser.add_argument("--port", type=int, default=8766)
    serve_parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args(argv)

    if args.command == "natural":
        try:
            with args.snapshot.open("rb") as stream:
                payload = stream.read(8 * 1024 * 1024 + 1)
            if len(payload) > 8 * 1024 * 1024:
                raise ValueError("Natural snapshot exceeds 8 MiB.")
            snapshot = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_keys)
            output = natural_tile(snapshot, args.tile_id)
            export_json(args.output, output)
            print(json.dumps({
                "schema": output["schema"], "features": len(output["features"]),
                "skipped": len(output["skipped"]), "content_sha256": output["content_sha256"],
            }))
        except (OSError, ValueError, TypeError, RecursionError) as error:
            parser.exit(1, f"builda: {error}\n")
        return 0

    if args.command in ("history", "inspect"):
        try:
            output = (
                list_experiments(args.database, args.limit) if args.command == "history"
                else inspect_experiment(args.database, args.identifier)
            )
            print(json.dumps(output, allow_nan=False, indent=2))
        except (OSError, ValueError, sqlite3.Error) as error:
            parser.exit(1, f"builda: {error}\n")
        return 0

    if args.command == "terrain":
        try:
            with args.grid.open("rb") as stream:
                payload = stream.read(8 * 1024 * 1024 + 1)
            if len(payload) > 8 * 1024 * 1024:
                raise ValueError("Terrain grid exceeds 8 MiB.")
            data = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_keys)
            output = terrain_mesh(data)
            if args.glb:
                export_bytes(args.output, terrain_glb(data))
            else:
                export_json(args.output, output)
            print(json.dumps({key: output[key] for key in (
                "schema", "grid_sha256", "valid_samples", "missing_samples", "minimum_m", "maximum_m"
            )}, allow_nan=False))
        except (OSError, ValueError, TypeError, RecursionError) as error:
            parser.exit(1, f"builda: {error}\n")
        return 0

    if args.command == "predict":
        try:
            output = predict_from_artifact(args.program, args.features)
            print(json.dumps(output, allow_nan=False))
        except (OSError, ValueError, RecursionError) as error:
            parser.exit(1, f"builda: {error}\n")
        return 0

    if args.command == "serve":
        if not 0 <= args.port <= 65535:
            parser.error("Port must be in [0, 65535].")
        try:
            with ExperimentServer(args.port, args.database) as server:
                print(f"Builda listening at http://127.0.0.1:{server.server_port}", flush=True)
                server.serve_forever()
        except KeyboardInterrupt:
            pass
        except OSError as error:
            parser.exit(1, f"builda: {error}\n")
        return 0

    try:
        options = experiment_options(
            {"problem": args.problem, "seed": args.seed, "budget": args.budget, "strategy": args.strategy}
        )
    except ValueError as error:
        parser.error(str(error))
    try:
        result = run(database=args.database, **options)
        print(json.dumps({"schema_version": API_VERSION, "experiment": result}, indent=2, allow_nan=False))
        if args.export is not None:
            export_program(args.export, result)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"builda: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
