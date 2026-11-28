import json
import subprocess
import sys
import unittest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from builda.__main__ import MAX_BODY_BYTES, ExperimentServer, predict_from_artifact
from builda.program import Program


class CommandLineTests(unittest.TestCase):
    def test_accepted_program_is_exported_once(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            artifact = folder / "program.json"
            command = [
                sys.executable,
                "-m",
                "builda",
                "run",
                "calibration",
                "--database",
                str(folder / "experiments.sqlite3"),
                "--export",
                str(artifact),
            ]
            first = subprocess.run(command, capture_output=True, text=True, check=True, timeout=10)
            experiment = json.loads(first.stdout)["experiment"]
            self.assertTrue(experiment["accepted"])
            program = artifact.read_bytes()
            self.assertEqual(
                json.loads(program),
                {"schema": "builda.program.v1", "program": experiment["champion"]},
            )

            prediction = predict_from_artifact(artifact, [2.5, 1.0])
            expected = Program.from_dict(experiment["champion"])
            self.assertEqual(prediction["program_sha256"], expected.fingerprint)
            self.assertEqual(prediction["prediction"], expected.predict((2.5, 1.0)))

            second = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(second.returncode, 1)
            self.assertEqual(artifact.read_bytes(), program)

    def test_unqualified_program_cannot_be_exported(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            artifact = folder / "program.json"
            command = [
                sys.executable,
                "-m",
                "builda",
                "run",
                "calibration",
                "--strategy",
                "baseline",
                "--database",
                str(folder / "experiments.sqlite3"),
                "--export",
                str(artifact),
            ]
            result = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout)["experiment"]["accepted"])
            self.assertFalse(artifact.exists())


class HttpTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.server = self.enterContext(ExperimentServer(0, Path(folder) / "experiments.sqlite3"))
        worker = Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_server_reports_health_and_runs_an_experiment(self):
        status, data = self.request("GET", "/v1/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["schema_version"], 1)
        self.assertIn("terrain", data["problems"])

        status, data = self.request(
            "POST",
            "/v1/experiments",
            body='{"problem":"terrain","strategy":"baseline","budget":1}',
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["experiment"]["strategy"], "baseline")

    def test_invalid_requests_are_rejected_before_experiment_runs(self):
        json_header = {"Content-Type": "application/json"}
        cases = (
            (403, '{"problem":"terrain"}', {**json_header, "Origin": "http://localhost"}),
            (403, '{"problem":"terrain"}', {**json_header, "Host": "other.invalid"}),
            (415, '{"problem":"terrain"}', {}),
            (413, " " * (MAX_BODY_BYTES + 1), json_header),
            (400, '{"problem":"terrain","seed":true}', json_header),
            (400, '{"problem":"terrain","budget":513}', json_header),
            (400, '{"problem":"terrain","seed":2,"seed":3}', json_header),
            (400, '{"problem":"terrain","database":"elsewhere.db"}', json_header),
        )
        for expected, body, headers in cases:
            with self.subTest(status=expected, headers=headers, length=len(body)):
                status, _ = self.request("POST", "/v1/experiments", body=body, headers=headers)
                self.assertEqual(status, expected)
        self.assertFalse(self.server.database.exists())
