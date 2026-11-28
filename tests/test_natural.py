from copy import deepcopy
import unittest
from unittest.mock import patch

from builda.natural import natural_tile


def snapshot():
    return {
        "osm3s": {"timestamp_osm_base": "2026-11-28T00:00:00Z"},
        "elements": [{
            "type": "way", "id": 1, "version": 2, "timestamp": "2026-11-20T00:00:00Z",
            "user": "account-field-for-redaction-test", "uid": 42,
            "tags": {"natural": "water", "name": "Synthetic pond"},
            "geometry": [{"lon": 10, "lat": 44}, {"lon": 10.1, "lat": 44},
                         {"lon": 10.1, "lat": 44.1}, {"lon": 10, "lat": 44}],
        }],
    }


class NaturalTests(unittest.TestCase):
    def test_polygon_export_preserves_geometry_metadata_and_excludes_account_fields(self):
        source = snapshot()
        tile = natural_tile(source, "test")
        self.assertEqual(tile, natural_tile(deepcopy(source), "test"))
        self.assertEqual(tile["features"][0]["properties"]["layer"], "water")
        self.assertEqual(tile["features"][0]["properties"]["source"]["version"], "2")
        self.assertEqual(tile["features"][0]["geometry"]["coordinates"][0][0], [10, 44])
        self.assertNotIn("account-field-for-redaction-test", str(tile))
        self.assertEqual(tile["license"], "ODbL-1.0")

    def test_incomplete_response_and_bad_geometry_rejected(self):
        source = snapshot()
        with self.assertRaises(ValueError):
            natural_tile({**source, "remark": "timeout"}, "test")
        source["elements"][0]["geometry"][1]["lat"] = float("nan")
        with self.assertRaises(ValueError):
            natural_tile(source, "test")

    def test_open_and_relation_elements_are_explicitly_reported(self):
        source = snapshot()
        source["elements"][0]["geometry"].pop()
        source["elements"].append({"type": "relation", "id": 2})
        tile = natural_tile(source, "test")
        self.assertEqual(tile["features"], [])
        self.assertEqual(len(tile["skipped"]), 2)

    def test_forest_and_duplicate_identifier(self):
        source = snapshot()
        source["elements"][0]["tags"] = {"landuse": "forest"}
        self.assertEqual(natural_tile(source, "test")["features"][0]["properties"]["layer"], "woodland")
        source["elements"].append(deepcopy(source["elements"][0]))
        with self.assertRaises(ValueError):
            natural_tile(source, "test")

    def test_zero_area_is_rejected(self):
        source = snapshot()
        source["elements"][0]["geometry"] = [
            {"lon": x, "lat": 44} for x in (10, 10.1, 10.2, 10)
        ]
        with self.assertRaises(ValueError):
            natural_tile(source, "test")

    def test_crossing_ring_is_rejected_by_importer(self):
        source = snapshot()
        source["elements"][0]["geometry"] = [
            {"lon": x, "lat": y}
            for x, y in ((10, 44), (13, 47), (10, 47), (12, 44), (10, 44))
        ]
        with self.assertRaisesRegex(ValueError, "crossing or touching"):
            natural_tile(source, "test")

    def test_topology_budget_is_shared_across_features(self):
        source = snapshot()
        source["elements"][0]["geometry"] = [
            {"lon": x, "lat": y}
            for x, y in ((10, 44), (11, 44), (11, 45), (10, 45), (10, 44))
        ]
        second = deepcopy(source["elements"][0])
        second["id"] = 2
        source["elements"].append(second)
        with patch("builda.natural.MAX_TOPOLOGY_COMPARISONS", 9):
            with self.assertRaisesRegex(ValueError, "budget"):
                natural_tile(source, "test")
        with patch("builda.natural.MAX_TOPOLOGY_COMPARISONS", 10):
            self.assertEqual(natural_tile(source, "test")["topology_comparisons"], 10)

    def test_api_acquisition_is_distinct_from_database_timestamp(self):
        source = snapshot()
        source.pop("osm3s")
        source["acquired_at"] = "2026-11-28T20:45:29Z"
        tile = natural_tile(source, "test")
        self.assertIsNone(tile["data_timestamp"])
        self.assertEqual(tile["acquired_at"], source["acquired_at"])
        self.assertTrue(tile["topology_verified"])
        self.assertEqual(tile["topology_scope"], "each-exterior-ring")
        source.pop("acquired_at")
        with self.assertRaises(ValueError):
            natural_tile(source, "test")


def multipolygon_snapshot(fragmented=False, nodes=False):
    outer = [[10, 44], [14, 44], [14, 48], [10, 48], [10, 44]]
    hole = [[11, 45], [12, 45], [12, 46], [11, 46], [11, 45]]
    paths = [outer[:3], [outer[0], outer[3], outer[2]], hole] if fragmented else [outer, hole]
    source = {"acquired_at": "2026-11-28T00:00:00Z", "elements": []}
    members = []
    ids = {tuple(point): i + 1 for i, point in enumerate(outer[:-1] + hole[:-1])}
    for index, points in enumerate(paths):
        way = {"type": "way", "id": index + 1, "version": 3,
               "timestamp": "2026-11-20T00:00:00Z", "tags": {"natural": "water"},
               "geometry": [{"lon": x, "lat": y} for x, y in points]}
        if nodes:
            way["nodes"] = [ids[tuple(point)] for point in points]
        source["elements"].append(way)
        members.append({"type": "way", "ref": index + 1,
                        "role": "inner" if index == len(paths) - 1 else "outer"})
    source["elements"].append({"type": "relation", "id": 100, "version": 2,
                               "timestamp": "2026-11-21T00:00:00Z",
                               "tags": {"type": "multipolygon", "natural": "water"},
                               "members": members})
    return source


class MultipolygonTests(unittest.TestCase):
    def test_closed_members_preserve_hole_and_provenance_without_duplicate_ways(self):
        tile = natural_tile(multipolygon_snapshot(), "hole")
        self.assertEqual(len(tile["features"]), 1)
        feature = tile["features"][0]
        self.assertEqual(feature["id"], "relation/100")
        self.assertEqual(feature["properties"]["assembly_mode"], "exact-coordinate")
        self.assertEqual(feature["properties"]["source"]["version"], "2")
        self.assertEqual(len(feature["properties"]["source_members"]), 2)
        self.assertEqual(feature["geometry"]["type"], "Polygon")
        self.assertEqual(len(feature["geometry"]["coordinates"]), 2)
        from builda.geometry import ring_orientation
        self.assertEqual([ring_orientation(r) for r in feature["geometry"]["coordinates"]], [1, -1])
        self.assertTrue(all(row["reason"] == "consumed_multipolygon_member" for row in tile["skipped"]))
        self.assertEqual(tile["topology_scope"], "each-feature-polygon")

    def test_fragmented_reversed_paths_join_using_node_ids_and_coordinates(self):
        for with_nodes in (False, True):
            source = multipolygon_snapshot(True, with_nodes)
            tile = natural_tile(source, "fragmented")
            self.assertEqual(len(tile["features"][0]["geometry"]["coordinates"]), 2)
            self.assertEqual(tile["features"][0]["properties"]["assembly_mode"],
                             "osm-node-id" if with_nodes else "exact-coordinate")
            self.assertEqual(tile, natural_tile(deepcopy(source), "fragmented"))

    def test_inline_members_require_complete_versioned_provenance(self):
        source = multipolygon_snapshot()
        relation = source["elements"][-1]
        for way, member in zip(source["elements"], relation["members"]):
            member.update({key: way[key] for key in ("version", "timestamp", "geometry")})
        source["elements"] = [relation]
        self.assertEqual(len(natural_tile(source, "inline")["features"]), 1)
        del relation["members"][0]["version"]
        with self.assertRaisesRegex(ValueError, "source versions"):
            natural_tile(source, "inline")

    def test_missing_nested_ambiguous_and_conflicting_members_rejected(self):
        variants = []
        source = multipolygon_snapshot(True)
        source["elements"].pop(0)
        variants.append(source)
        source = multipolygon_snapshot()
        source["elements"][-1]["members"][0]["type"] = "relation"
        variants.append(source)
        source = multipolygon_snapshot(True)
        source["elements"][1]["geometry"][-1]["lon"] += 0.1
        variants.append(source)
        source = multipolygon_snapshot()
        source["elements"][-1]["members"].append(deepcopy(source["elements"][-1]["members"][0]))
        variants.append(source)
        source = multipolygon_snapshot(True, True)
        del source["elements"][0]["nodes"]
        variants.append(source)
        source = multipolygon_snapshot()
        source["elements"][-1]["members"][0]["version"] = 999
        variants.append(source)
        for source in variants:
            with self.subTest(source=source), self.assertRaises(ValueError):
                natural_tile(source, "invalid")

    def test_outside_crossing_touching_and_nested_holes_rejected(self):
        holes = (
            [[15, 45], [16, 45], [16, 46], [15, 46], [15, 45]],
            [[13, 45], [15, 45], [15, 46], [13, 46], [13, 45]],
            [[10, 45], [12, 45], [12, 46], [10, 46], [10, 45]],
        )
        for points in holes:
            source = multipolygon_snapshot()
            source["elements"][1]["geometry"] = [{"lon": x, "lat": y} for x, y in points]
            with self.subTest(points=points), self.assertRaises(ValueError):
                natural_tile(source, "invalid-hole")
        source = multipolygon_snapshot()
        smaller = deepcopy(source["elements"][1])
        smaller["id"] = 3
        smaller["geometry"] = [{"lon": x, "lat": y} for x, y in
                               ((11.2, 45.2), (11.8, 45.2), (11.8, 45.8), (11.2, 45.8), (11.2, 45.2))]
        source["elements"].insert(2, smaller)
        source["elements"][-1]["members"].append({"type": "way", "ref": 3, "role": "inner"})
        with self.assertRaisesRegex(ValueError, "nest"):
            natural_tile(source, "nested-hole")

    def test_disjoint_outers_form_multipolygon_and_nested_outers_reject(self):
        source = multipolygon_snapshot()
        source["elements"][-1]["members"][1]["role"] = "outer"
        with self.assertRaisesRegex(ValueError, "nest"):
            natural_tile(source, "nested")
        for point in source["elements"][1]["geometry"]:
            point["lon"] += 10
        tile = natural_tile(source, "disjoint")
        self.assertEqual(tile["features"][0]["geometry"]["type"], "MultiPolygon")
        self.assertEqual(len(tile["features"][0]["geometry"]["coordinates"]), 2)

    def test_relation_topology_spends_shared_tile_budget(self):
        source = multipolygon_snapshot()
        required = natural_tile(source, "budget")["topology_comparisons"]
        with patch("builda.natural.MAX_TOPOLOGY_COMPARISONS", required - 1):
            with self.assertRaisesRegex(ValueError, "budget"):
                natural_tile(source, "budget")
        with patch("builda.natural.MAX_TOPOLOGY_COMPARISONS", required):
            self.assertEqual(natural_tile(source, "budget")["topology_comparisons"], required)

    def test_member_with_different_semantic_layer_remains_an_independent_feature(self):
        source = multipolygon_snapshot()
        source["elements"][-1]["tags"] = {"type": "multipolygon", "natural": "wood"}
        source["elements"][0]["tags"] = {"natural": "wood"}
        tile = natural_tile(source, "woodland-lake")
        self.assertEqual([(f["id"], f["properties"]["layer"]) for f in tile["features"]],
                         [("way/2", "water"), ("relation/100", "woodland")])
        self.assertEqual([row["id"] for row in tile["skipped"]], ["way/1"])

    def test_member_consumed_by_multiple_layers_keeps_its_own_semantics(self):
        source = multipolygon_snapshot()
        woodland = deepcopy(source["elements"][-1])
        woodland["id"] = 101
        woodland["tags"] = {"type": "multipolygon", "natural": "wood"}
        source["elements"].append(woodland)
        tile = natural_tile(source, "mixed-membership")
        self.assertEqual({f["id"] for f in tile["features"]},
                         {"way/1", "way/2", "relation/100", "relation/101"})
        self.assertEqual(tile["skipped"], [])
