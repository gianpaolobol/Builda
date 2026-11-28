from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from math import atan, degrees, sqrt
import unittest

from builda.terrain import terrain_mesh


def sample():
    return {
        "schema": "builda.terrain-grid.v1", "tile_id": "plane",
        "horizontal_crs": "EPSG:7791", "vertical_datum": "synthetic",
        "origin_xy": [0, 2], "spacing_xy": [1, 1],
        "elevations_m": [[2, 3, 4], [1, 2, 3], [0, 1, 2]],
        "source": {"id": "synthetic-plane", "version": "1", "license": "original",
                   "acquired_at": "2026-11-28T00:00:00Z"},
    }


class TerrainTests(unittest.TestCase):
    def test_plane_heights_slope_and_upward_faces(self):
        mesh = terrain_mesh(sample())
        self.assertEqual(mesh["valid_samples"], 9)
        self.assertEqual(len(mesh["triangles"]), 8)
        for x, y, z in mesh["vertices"]:
            self.assertEqual(z, x + y)
        for slope in mesh["slope_degrees"]:
            self.assertAlmostEqual(slope, degrees(atan(sqrt(2))))
        for a, b, c in mesh["triangles"]:
            va, vb, vc = (mesh["vertices"][i] for i in (a, b, c))
            cross_z = (vb[0] - va[0]) * (vc[1] - va[1]) - (vb[1] - va[1]) * (vc[0] - va[0])
            self.assertGreater(cross_z, 0)

    def test_missing_samples_do_not_form_surface(self):
        grid = sample()
        grid["elevations_m"][1][1] = None
        result = terrain_mesh(grid)
        self.assertEqual(result["missing_samples"], 1)
        self.assertEqual(result["triangles"], [])
        self.assertIsNone(result["slope_degrees"][4])
        grid["elevations_m"] = [[None] * 3 for _ in range(3)]
        self.assertIsNone(terrain_mesh(grid)["minimum_m"])

    def test_shared_boundary_is_identical(self):
        first = sample()
        second = sample()
        second["origin_xy"] = [2, 2]
        second["elevations_m"] = [[4, 5, 6], [3, 4, 5], [2, 3, 4]]
        west, east = terrain_mesh(first), terrain_mesh(second)
        self.assertEqual(west["vertices"][2::3], east["vertices"][::3])

    def test_metadata_bounds_and_replay(self):
        grid = sample()
        self.assertEqual(terrain_mesh(grid), terrain_mesh(deepcopy(grid)))
        for key, value in (("horizontal_crs", "EPSG:4326"), ("spacing_xy", [0, 1]),
                           ("elevations_m", [[1, 2], [1]])):
            changed = {**grid, key: value}
            with self.assertRaises(ValueError):
                terrain_mesh(changed)
        bad = deepcopy(grid)
        bad["elevations_m"][0][0] = float("nan")
        with self.assertRaises(ValueError):
            terrain_mesh(bad)

    def test_cli_export_preserves_file_on_repeated_request(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            grid = root / "grid.json"
            mesh = root / "mesh.json"
            grid.write_text(json.dumps(sample()), encoding="utf-8")
            command = [sys.executable, "-m", "builda", "terrain", str(grid), str(mesh)]
            first = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(first.returncode, 0, first.stderr)
            artifact = mesh.read_bytes()
            self.assertEqual(json.loads(first.stdout)["valid_samples"], 9)
            second = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(mesh.read_bytes(), artifact)
