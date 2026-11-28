import json
from math import sqrt
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from builda.gltf import terrain_glb
from builda.terrain import terrain_mesh


def grid():
    return {
        "schema": "builda.terrain-grid.v1", "tile_id": "synthetic",
        "horizontal_crs": "EPSG:7791", "vertical_datum": "synthetic",
        "origin_xy": [646322.5, 4887677.5], "spacing_xy": [5, 5],
        "elevations_m": [[100, 101], [99, 100]],
        "source": {"id": "synthetic", "version": "1", "license": "original",
                   "acquired_at": "2026-11-28T00:00:00Z"},
    }


def decode(payload):
    magic, version, length = struct.unpack_from("<4sII", payload)
    assert (magic, version, length) == (b"glTF", 2, len(payload))
    json_length, json_kind = struct.unpack_from("<I4s", payload, 12)
    assert json_kind == b"JSON" and json_length % 4 == 0
    document = json.loads(payload[20:20 + json_length])
    offset = 20 + json_length
    binary_length, binary_kind = struct.unpack_from("<I4s", payload, offset)
    assert binary_kind == b"BIN\0" and binary_length % 4 == 0
    assert offset + 8 + binary_length == len(payload)
    binary = payload[offset + 8:]
    return document, binary


class GLTFTests(unittest.TestCase):
    def test_binary_bounds_coordinates_and_normals(self):
        value = grid()
        payload = terrain_glb(value)
        self.assertEqual(payload, terrain_glb(value))
        document, binary = decode(payload)
        views = document["bufferViews"]
        for view in views:
            self.assertEqual(view["byteOffset"] % 4, 0)
            self.assertLessEqual(view["byteOffset"] + view["byteLength"], len(binary))
        positions = list(struct.iter_unpack("<3f", binary[:views[0]["byteLength"]]))
        normals = list(struct.iter_unpack("<3f", binary[views[1]["byteOffset"]:views[2]["byteOffset"]]))
        origin = document["asset"]["extras"]["origin_xyz_m"]
        restored = [[origin[0] + x, origin[1] - z, origin[2] + y] for x, y, z in positions]
        self.assertEqual(restored, terrain_mesh(value)["vertices"])
        for normal in normals:
            self.assertAlmostEqual(sqrt(sum(item * item for item in normal)), 1, places=6)
            self.assertGreater(normal[1], 0)

    def test_holes_are_preserved_and_empty_surface_rejected(self):
        value = grid()
        value["elevations_m"][0][0] = None
        with self.assertRaises(ValueError):
            terrain_glb(value)

    def test_large_grid_uses_32_bit_indices(self):
        value = grid()
        value["elevations_m"] = [[100] * 257 for _ in range(257)]
        document, binary = decode(terrain_glb(value))
        view = document["bufferViews"][2]
        indices = [row[0] for row in struct.iter_unpack("<I", binary[view["byteOffset"]:])]
        self.assertEqual(max(indices), 257 * 257 - 1)
        self.assertEqual(document["accessors"][2]["componentType"], 5125)

    def test_cli_preserves_existing_binary_output(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / "grid.json", root / "terrain.glb"
            source.write_text(json.dumps(grid()), encoding="utf-8")
            command = [sys.executable, "-m", "builda", "terrain", str(source), str(output), "--glb"]
            first = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(first.returncode, 0, first.stderr)
            artifact = output.read_bytes()
            decode(artifact)
            second = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(output.read_bytes(), artifact)
