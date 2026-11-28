import unittest

from benchmarks.osm_snapshot import normalize_xml

SOURCE = 'https://api.openstreetmap.org/api/0.6/map?bbox=10,44,10.01,44.01'
DATE = '2026-11-28T21:59:43Z'
XML = '''<osm version="0.6">
<node id="1" lon="10" lat="44" user="redacted" uid="99"/>
<node id="2" lon="10.01" lat="44"/>
<node id="3" lon="10" lat="44.01"/>
<way id="7" version="2" timestamp="2017-09-13T11:49:24Z" user="redacted" uid="99">
<nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="1"/>
<tag k="landuse" v="forest"/><tag k="name" v="Fixture"/><tag k="email" v="excluded"/>
</way><relation id="8"/></osm>'''


class OSMSnapshotTests(unittest.TestCase):
    def test_metadata_geometry_and_privacy(self):
        snapshot, report = normalize_xml(XML.encode(), DATE, SOURCE, 'woodland')
        way = snapshot['elements'][0]
        self.assertEqual(way['nodes'], [1, 2, 3, 1])
        self.assertEqual(way['geometry'][1], {'lon': 10.01, 'lat': 44.0})
        self.assertEqual(way['timestamp'], '2017-09-13T11:49:24Z')
        self.assertEqual(snapshot['acquired_at'], DATE)
        self.assertEqual(report['excluded_relations'], 1)
        self.assertEqual(report['positions'], 4)
        self.assertEqual(way['tags'], {'landuse': 'forest', 'name': 'Fixture'})
        self.assertNotIn('redacted', str(snapshot))
        self.assertNotIn('uid', str(snapshot))
        self.assertNotIn('excluded', str(snapshot))

    def test_incomplete_and_explicit_non_area_ways_are_reported(self):
        cases = [
            (XML.replace('<nd ref="3"/>', '<nd ref="4"/>'), 'missing_nodes'),
            (XML.replace('<nd ref="3"/><nd ref="1"/>', '<nd ref="3"/><nd ref="2"/>'), 'open_way'),
            (XML.replace('<tag k="landuse"', '<tag k="area" v="no"/><tag k="landuse"'), 'explicit_non_area'),
        ]
        for text, reason in cases:
            with self.subTest(reason=reason):
                snapshot, report = normalize_xml(text.encode(), DATE, SOURCE)
                self.assertEqual(snapshot['elements'], [])
                self.assertEqual(report['skipped'][0]['reason'], reason)

    def test_entity_declarations_rejected_in_ascii_and_utf16(self):
        text = '<!DOCTYPE osm [<!ENTITY word "forest">]>' + XML
        for raw in (text.encode(), text.encode('utf-16'), text.encode('utf-32')):
            with self.subTest(encoding=raw[:4]), self.assertRaises(ValueError):
                normalize_xml(raw, DATE, SOURCE)

    def test_duplicate_and_nonpositive_nodes_rejected(self):
        for text in (XML.replace('<node id="2"', '<node id="1"'), XML.replace('id="1" lon', 'id="0" lon')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                normalize_xml(text.encode(), DATE, SOURCE)
