"""Replay independent rectangle oracle and adversarial multipolygon probes.

Run from the repository root: python -m benchmarks.multipolygon_review
Synthetic geometries check algorithmic regression; no geographic holdout.
"""

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
from time import perf_counter
from unittest.mock import patch

from builda.geometry import MAX_TOPOLOGY_COMPARISONS, validate_polygon_rings
from builda.natural import _date, natural_tile
from builda.osm_relations import assemble_relation

SEED = 28112027
ROOT = Path(__file__).resolve().parents[1]


def rectangle(box):
    x0, y0, x1, y1 = box
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def exact_rectangles_valid(outers, holes):
    """Independent exact interval oracle for axis-aligned rectangles."""
    outers = [tuple(map(Fraction, box)) for box in outers]
    holes = [tuple(map(Fraction, box)) for box in holes]
    if not outers:
        return False
    for group in (outers, holes):
        for i, a in enumerate(group):
            for b in group[:i]:
                if max(a[0], b[0]) <= min(a[2], b[2]) and max(a[1], b[1]) <= min(a[3], b[3]):
                    return False
    for h in holes:
        containers = sum(o[0] < h[0] < h[2] < o[2] and o[1] < h[1] < h[3] < o[3] for o in outers)
        if containers != 1:
            return False
    return True


def accepted(outers, holes, budget=MAX_TOPOLOGY_COMPARISONS):
    try:
        polygons, comparisons = validate_polygon_rings(outers, holes, budget)
        return True, comparisons, polygons
    except ValueError as error:
        return False, str(error), None


def rectangle_probes(seed):
    rng = random.Random(seed)
    rows = []
    for _ in range(1000):
        groups = []
        for count in (rng.randint(1, 3), rng.randint(0, 4)):
            boxes = []
            for _ in range(count):
                x, y = rng.randint(-6, 6), rng.randint(-6, 6)
                boxes.append((x, y, x + rng.randint(1, 5), y + rng.randint(1, 5)))
            groups.append(boxes)
        rows.append(groups)
    for _ in range(500):
        outer_count = rng.randint(1, 3)
        outers = [(20 * i, 0, 20 * i + 16, 16) for i in range(outer_count)]
        holes = [(20 * i + 2 + 4 * j, 2, 20 * i + 4 + 4 * j, 5)
                 for i in range(outer_count) for j in range(rng.randint(0, 3))]
        rows.append([outers, holes])
    expected_accepted = false_accepts = false_rejects = 0
    max_comparisons = 0
    for outers, holes in rows:
        expected = exact_rectangles_valid(outers, holes)
        outer_rings, hole_rings = [list(map(rectangle, group)) for group in (outers, holes)]
        for ring in outer_rings + hole_rings:
            if rng.choice((True, False)):
                ring.reverse()
        actual, comparisons, polygons = accepted(outer_rings, hole_rings)
        expected_accepted += expected
        false_accepts += actual and not expected
        false_rejects += expected and not actual
        if actual:
            max_comparisons = max(max_comparisons, comparisons)
            if sum(len(polygon) - 1 for polygon in polygons) != len(holes):
                raise AssertionError('Output lost or duplicated a hole')
    return {'cases': len(rows), 'oracle_accepted': expected_accepted,
            'false_accepts': false_accepts, 'false_rejects': false_rejects,
            'max_comparisons_observed': max_comparisons}


def budget_probes():
    outer = rectangle((0, 0, 10, 10))
    hole = rectangle((2, 2, 4, 4))
    ok, used, _ = accepted([outer], [hole])
    if not ok:
        raise AssertionError('Valid hole rejected')
    rows = []
    for budget in (0, used - 1, used, used + 1):
        actual, result, _ = accepted([outer], [hole], budget)
        rows.append({'budget': budget, 'accepted': actual, 'result': result,
                     'passed': actual == (budget >= used)
                     and (result == used if actual else 'budget exceeded' in result)})
    return {'required_comparisons': used, 'probes': rows}



def relation_fixture():
    fragments = [([[0, 0], [10, 0]], [1, 2]),
                 ([[10, 10], [10, 0]], [3, 2]),
                 ([[10, 10], [0, 10]], [3, 4]),
                 ([[0, 0], [0, 10]], [1, 4]),
                 (rectangle((2, 2, 4, 4)), [5, 6, 7, 8, 5])]
    ways = [{'type': 'way', 'id': i + 1, 'version': 1,
             'timestamp': '2026-11-28T00:00:00Z', 'nodes': nodes,
             'geometry': [{'lon': p[0], 'lat': p[1]} for p in points]}
            for i, (points, nodes) in enumerate(fragments)]
    relation = {'type': 'relation', 'id': 99, 'version': 2,
                'timestamp': '2026-11-28T00:00:00Z',
                'tags': {'type': 'multipolygon', 'landuse': 'forest'},
                'members': [{'type': 'way', 'ref': i, 'role': 'inner' if i == 5 else 'outer'}
                            for i in (3, 5, 1, 4, 2)]}
    return relation, {('way', way['id']): way for way in ways}


def relation_probes():
    cases = []
    relation, lookup = relation_fixture()
    cases.append(('complete_node_chain', deepcopy(relation), deepcopy(lookup), True, 100, 100))
    coordinate_lookup = deepcopy(lookup)
    for way in coordinate_lookup.values():
        way.pop('nodes')
    cases.append(('coordinate_fallback', deepcopy(relation), coordinate_lookup, True, 100, 100))
    inline = deepcopy(relation)
    for member in inline['members']:
        way = deepcopy(lookup[('way', member['ref'])])
        member.update({k: v for k, v in way.items() if k not in ('type', 'id')})
    cases.append(('complete_inline', inline, {}, True, 100, 100))
    bad, ways = deepcopy(relation), deepcopy(lookup)
    bad['members'].append(deepcopy(bad['members'][0]))
    cases.append(('duplicate_member', bad, ways, False, 100, 100))
    bad = deepcopy(relation)
    bad['members'][0]['type'] = 'relation'
    cases.append(('nested_relation', bad, deepcopy(lookup), False, 100, 100))
    bad = deepcopy(relation)
    bad['members'][0]['role'] = ''
    cases.append(('unspecified_role', bad, deepcopy(lookup), False, 100, 100))
    ways = deepcopy(lookup)
    ways.pop(('way', 1))
    cases.append(('missing_member_source', deepcopy(relation), ways, False, 100, 100))
    ways = deepcopy(lookup)
    ways[('way', 1)].pop('version')
    cases.append(('unversioned_source', deepcopy(relation), ways, False, 100, 100))
    ways = deepcopy(lookup)
    ways[('way', 1)].pop('timestamp')
    cases.append(('undated_source', deepcopy(relation), ways, False, 100, 100))
    ways = deepcopy(lookup)
    ways[('way', 1)].pop('nodes')
    cases.append(('mixed_identity_modes', deepcopy(relation), ways, False, 100, 100))
    ways = deepcopy(lookup)
    ways[('way', 2)]['geometry'][1]['lon'] = 11
    cases.append(('conflicting_node_position', deepcopy(relation), ways, False, 100, 100))
    bad = deepcopy(relation)
    bad['members'] = [m for m in bad['members'] if m['ref'] != 4]
    cases.append(('broken_open_chain', bad, deepcopy(lookup), False, 100, 100))
    ways = deepcopy(lookup)
    ways[('way', 1)]['nodes'][0] = 9
    cases.append(('unmatched_node_identity', deepcopy(relation), ways, False, 100, 100))
    cases.append(('source_positions_ceiling', deepcopy(relation), deepcopy(lookup), False, 12, 100))
    cases.append(('membership_ceiling', deepcopy(relation), deepcopy(lookup), False, 100, 4))
    rows = []
    for name, candidate, sources, expected, positions, members in cases:
        try:
            outers, inners, consumed, provenance, mode = assemble_relation(candidate, sources, positions, members, _date)
            polygons, comparisons = validate_polygon_rings(outers, inners, 1000)
            actual = True
            result = {'polygons': len(polygons), 'holes': sum(len(p) - 1 for p in polygons),
                      'consumed': sorted(consumed), 'joining': mode, 'comparisons': comparisons}
            correct_output = (result['polygons'] == result['holes'] == 1
                              and result['consumed'] == [1, 2, 3, 4, 5]
                              and len(provenance) == 5
                              and all(p['version'] == '1' and p['source_updated_at'] == '2026-11-28T00:00:00Z' for p in provenance)
                              and set(map(tuple, polygons[0][0])) == set(map(tuple, rectangle((0, 0, 10, 10))))
                              and set(map(tuple, polygons[0][1])) == set(map(tuple, rectangle((2, 2, 4, 4)))))
        except ValueError as error:
            actual, result, correct_output = False, str(error), True
        rows.append({'case': name, 'accepted': actual, 'expected': expected,
                     'result': result, 'passed': actual == expected and correct_output})
    return rows


def importer_probes():
    relation, lookup = relation_fixture()
    snapshot = {'acquired_at': '2026-11-28T00:00:00Z',
                'elements': [deepcopy(way) for way in lookup.values()] + [deepcopy(relation)]}
    tile = natural_tile(snapshot, 'review')
    feature = tile['features'][0]
    rows = [{'case': 'complete_relation_no_duplicate_members',
             'passed': len(tile['features']) == 1 and len(tile['skipped']) == 5
             and all(s['reason'] == 'consumed_multipolygon_member' for s in tile['skipped'])
             and feature['id'] == 'relation/99' and len(feature['geometry']['coordinates']) == 2
             and feature['properties']['source']['version'] == '2'}]
    semantic_source = deepcopy(snapshot)
    semantic_source['elements'][4]['tags'] = {'natural': 'water'}
    semantic_tile = natural_tile(semantic_source, 'review-woodland-water')
    rows.append({'case': 'water_in_woodland_hole_is_preserved',
                 'features': [(f['id'], f['properties']['layer']) for f in semantic_tile['features']],
                 'passed': [(f['id'], f['properties']['layer']) for f in semantic_tile['features']]
                 == [('way/5', 'water'), ('relation/99', 'woodland')]})
    for field, value in (('version', 999), ('timestamp', '2025-01-01T00:00:00Z'), ('nodes', [99, 98])):
        candidate = deepcopy(snapshot)
        candidate['elements'][-1]['members'][0][field] = value
        try:
            natural_tile(candidate, 'review')
            accepted_input, reason = True, None
        except ValueError as error:
            accepted_input, reason = False, str(error)
        rows.append({'case': 'conflicting_inline_' + field, 'accepted': accepted_input,
                     'reason': reason, 'passed': not accepted_input and 'provenance disagree' in reason})
    # One source set reused by two relations is charged twice on expanded output.
    candidate = deepcopy(snapshot)
    relation2 = deepcopy(relation)
    relation2['id'] = 100
    candidate['elements'].append(relation2)
    with patch('builda.natural.MAX_POSITIONS', 15):
        try:
            natural_tile(candidate, 'review')
            accepted_input, reason = True, None
        except ValueError as error:
            accepted_input, reason = False, str(error)
    rows.append({'case': 'expanded_reference_position_limit', 'accepted': accepted_input,
                 'reason': reason, 'passed': not accepted_input and 'position limit' in reason})
    required = tile['topology_comparisons']
    for budget in (required - 1, required):
        with patch('builda.natural.MAX_TOPOLOGY_COMPARISONS', budget):
            try:
                output = natural_tile(snapshot, 'review')
                accepted_input, result = True, output['topology_comparisons']
            except ValueError as error:
                accepted_input, result = False, str(error)
        rows.append({'case': 'shared_relation_topology_budget', 'budget': budget,
                     'accepted': accepted_input, 'result': result,
                     'passed': accepted_input == (budget >= required)
                     and (result == required if accepted_input else 'budget exceeded' in result)})
    return rows


def woodland_probe():
    path = ROOT / 'benchmarks/data/osm/woodland-source-v1.json'
    receipt_path = ROOT / 'benchmarks/data/osm/woodland-receipt-v1.json'
    receipt = json.loads(receipt_path.read_text())
    source = json.loads(path.read_text())
    tile = natural_tile(source, 'woodland-review')
    positions = sum(len(feature['geometry']['coordinates'][0]) for feature in tile['features'])
    def edges(points):
        return sorted(tuple(sorted((tuple(a), tuple(b)))) for a, b in zip(points, points[1:]))
    original = {element['id']: edges([[point['lon'], point['lat']] for point in element['geometry']])
                for element in source['elements']}
    same_geometry = all(edges(feature['geometry']['coordinates'][0]) == original[int(feature['id'].split('/')[1])]
                        for feature in tile['features'])
    source_hash = sha256(path.read_bytes()).hexdigest()
    return {'snapshot_sha256': source_hash, 'matches_source_receipt': source_hash == receipt['snapshot_sha256'],
            'features': len(tile['features']), 'positions': positions,
            'topology_comparisons': tile['topology_comparisons'],
            'content_sha256': tile['content_sha256'], 'source_coordinates_preserved': same_geometry,
            'source_edit_dates': sorted({element['timestamp'] for element in source['elements']}),
            'species_or_current_cover_verified': False,
            'passed': source_hash == receipt['snapshot_sha256'] and same_geometry
            and len(tile['features']) == 6 and positions == 158
            and all(feature['properties']['layer'] == 'woodland' for feature in tile['features'])}

def main():
    started = perf_counter()
    source_paths = ['builda/geometry.py', 'builda/osm_relations.py', 'builda/natural.py']
    report = {'schema': 'builda.multipolygon-review.v1', 'seed': SEED,
              'python': platform.python_version(), 'platform': platform.platform(),
              'source_hashes': {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in source_paths},
              'rectangles': rectangle_probes(SEED), 'budgets': budget_probes(),
              'relations': relation_probes(), 'importer': importer_probes(), 'woodland': woodland_probe(),
              'scope': 'Independent exact rectangle oracle for per-feature planar polygons and holes.',
              'timing_gate': False}
    report['passed'] = (report['rectangles']['false_accepts'] == report['rectangles']['false_rejects'] == 0
                        and all(row['passed'] for row in report['budgets']['probes'] + report['relations'] + report['importer'])
                        and report['woodland']['passed'])
    report['elapsed_seconds'] = perf_counter() - started
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
