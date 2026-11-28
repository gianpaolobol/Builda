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
