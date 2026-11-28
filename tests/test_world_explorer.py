import unittest

from builda.program import Program
from builda.world_explorer import FEATURE_SCHEMA, INPUT_SCHEMA, OUTPUT_SCHEMA, infer_tile


class WorldExplorerAdapterTests(unittest.TestCase):
    def setUp(self):
        self.program = Program((5, 3, 0), 100, 2, 0, 6)
        self.source = {"id": "fixture", "version": "1", "license": "Builda test fixture"}
        self.measured_source = {"id": "reference", "version": "2", "license": "Builda test fixture"}
        footprint = {
            "type": "Polygon",
            "coordinates": [[[11.34, 44.49], [11.341, 44.49], [11.34, 44.491], [11.34, 44.49]]],
        }
        self.building = {
            "id": "one", "footprint": footprint, "footprint_kind": "derived",
            "footprint_source": self.source, "features": [2, 1, 1],
        }
        self.measured_height = {"metres": 13, "reference": "base-to-eaves", "source": self.measured_source}
        self.tile = {
            "schema": INPUT_SCHEMA, "feature_schema": FEATURE_SCHEMA,
            "tile_id": "demo", "buildings": [self.building],
        }

    def test_inferred_height_has_program_provenance(self):
        result = infer_tile(self.tile, self.program)
        self.assertEqual(result["schema"], OUTPUT_SCHEMA)
        self.assertEqual(result["type"], "FeatureCollection")
        self.assertEqual(result["tile_id"], "demo")
        feature, = result["features"]
        self.assertEqual(feature["geometry"], self.building["footprint"])
        self.assertAlmostEqual(feature["properties"]["height_m"], 11.9)
        self.assertEqual(feature["properties"]["height_kind"], "inferred")
        self.assertEqual(feature["properties"]["height_reference"], "synthetic")
        self.assertEqual(feature["properties"]["footprint_kind"], "derived")
        self.assertEqual(feature["properties"]["height_source"]["program_sha256"], self.program.fingerprint)
        self.assertEqual(feature["properties"]["footprint_source"], self.source)

    def test_measured_height_has_priority_and_own_source(self):
        self.building["measured_height"] = self.measured_height
        properties = infer_tile(self.tile, self.program)["features"][0]["properties"]
        self.assertEqual(properties["height_m"], 13)
        self.assertEqual(properties["height_kind"], "measured")
        self.assertEqual(properties["height_reference"], "base-to-eaves")
        self.assertEqual(properties["height_source"], self.measured_source)

    def test_measured_height_supports_multipolygon_without_model_features(self):
        footprint = self.building["footprint"]
        self.building["footprint"] = {"type": "MultiPolygon", "coordinates": [footprint["coordinates"]]}
        self.building.pop("features")
        self.building["measured_height"] = self.measured_height
        feature, = infer_tile(self.tile, self.program)["features"]
        self.assertEqual(feature["geometry"]["type"], "MultiPolygon")

    def test_invalid_feature_schema_and_values_are_rejected(self):
        with self.assertRaises(ValueError):
            infer_tile({**self.tile, "feature_schema": "unregistered"}, self.program)
        self.building["features"] = [0, True, 1]
        with self.assertRaises(ValueError):
            infer_tile(self.tile, self.program)

    def test_invalid_provenance_duplicate_ids_and_rings_are_rejected(self):
        with self.assertRaises(ValueError):
            infer_tile({**self.tile, "buildings": [self.building, self.building]}, self.program)
        self.building["footprint_source"] = {"id": "fixture", "version": "1"}
        with self.assertRaises(ValueError):
            infer_tile(self.tile, self.program)
        self.building["footprint_source"] = self.source
        self.building["footprint"]["coordinates"][0][-1] = [11.339, 44.489]
        with self.assertRaises(ValueError):
            infer_tile(self.tile, self.program)


if __name__ == "__main__":
    unittest.main()
