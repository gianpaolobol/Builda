"""Original local-coordinate glTF 2.0 binary export for validated height grids."""

import json
from math import sqrt
import struct

from .terrain import terrain_mesh


def terrain_glb(grid: object) -> bytes:
    mesh = terrain_mesh(grid)
    vertices, faces = mesh["vertices"], mesh["triangles"]
    if not faces:
        raise ValueError("Terrain needs at least one complete cell for GLB export.")
    origin = [vertices[0][0], vertices[0][1], mesh["minimum_m"]]
    # glTF is Y-up, with a right-handed local frame and metre coordinates.
    positions = [[x - origin[0], z - origin[2], origin[1] - y] for x, y, z in vertices]
    position_bytes = b"".join(struct.pack("<3f", *position) for position in positions)
    # Compute bounds and normals from the actual float32 positions in the file.
    positions = list(struct.iter_unpack("<3f", position_bytes))
    normals = [[0.0, 0.0, 0.0] for _ in positions]
    for a, b, c in faces:
        va, vb, vc = (positions[index] for index in (a, b, c))
        u = [vb[axis] - va[axis] for axis in range(3)]
        v = [vc[axis] - va[axis] for axis in range(3)]
        normal = [u[1] * v[2] - u[2] * v[1],
                  u[2] * v[0] - u[0] * v[2],
                  u[0] * v[1] - u[1] * v[0]]
        for index in (a, b, c):
            for axis in range(3):
                normals[index][axis] += normal[axis]
    for index, normal in enumerate(normals):
        length = sqrt(sum(value * value for value in normal))
        normals[index] = [value / length for value in normal] if length else [0.0, 1.0, 0.0]
    normal_bytes = b"".join(struct.pack("<3f", *normal) for normal in normals)
    index_bytes = b"".join(struct.pack("<3I", *face) for face in faces)
    binary = position_bytes + normal_bytes + index_bytes
    metadata = {
        "schema": "builda.local-terrain.v1",
        "horizontal_crs": mesh["horizontal_crs"], "vertical_datum": mesh["vertical_datum"],
        "origin_xyz_m": origin, "local_axes": ["east", "up", "south"],
        "grid_sha256": mesh["grid_sha256"], "geometry_kind": "derived",
        "source": mesh["source"],
    }
    document = {
        "asset": {"version": "2.0", "generator": "Builda", "extras": metadata},
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": mesh["tile_id"]}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1},
                                     "indices": 2, "mode": 4, "material": 0}]}],
        "materials": [{"pbrMetallicRoughness": {"baseColorFactor": [0.35, 0.45, 0.30, 1.0],
                                              "metallicFactor": 0.0, "roughnessFactor": 1.0}}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(position_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(position_bytes), "byteLength": len(normal_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(position_bytes) + len(normal_bytes),
             "byteLength": len(index_bytes), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(vertices), "type": "VEC3",
             "min": [min(position[axis] for position in positions) for axis in range(3)],
             "max": [max(position[axis] for position in positions) for axis in range(3)]},
            {"bufferView": 1, "componentType": 5126, "count": len(vertices), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5125, "count": len(faces) * 3, "type": "SCALAR"},
        ],
    }
    encoded = json.dumps(document, separators=(",", ":"), allow_nan=False).encode("utf-8")
    encoded += b" " * (-len(encoded) % 4)
    binary += b"\0" * (-len(binary) % 4)
    total = 12 + 8 + len(encoded) + 8 + len(binary)
    return (
        struct.pack("<4sII", b"glTF", 2, total)
        + struct.pack("<I4s", len(encoded), b"JSON") + encoded
        + struct.pack("<I4s", len(binary), b"BIN\0") + binary
    )
