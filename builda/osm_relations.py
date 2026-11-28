"""Reconstruct complete OSM multipolygons without fetching or inferring links."""

from .world_explorer import _number


def path_coordinates(value):
    if type(value) is not list or len(value) < 2:
        raise ValueError("Multipolygon member requires a complete way geometry.")
    result = []
    for point in value:
        if type(point) is not dict or not {"lon", "lat"} <= point.keys():
            raise ValueError("Expected longitude and latitude in OSM geometry.")
        result.append([_number(point["lon"], -180, 180), _number(point["lat"], -90, 90)])
    return result


def assemble_relation(relation, lookup, max_positions, max_members, date_validator):
    """Return outers, inners, consumed ids, provenance and joining mode.

    Way versions/timestamps come from snapshot elements or complete inline
    members. Joining uses node identities if all members supply them, otherwise
    exact coordinates if no member supplies identities; mixed inputs fail.
    """
    members = relation.get("members")
    if type(members) is not list or not 1 <= len(members) <= max_members:
        raise ValueError("Multipolygon requires a bounded member list.")
    paths, sources, consumed = [], [], set()
    node_positions, modes = {}, set()
    positions = 0
    for member in members:
        if type(member) is not dict:
            raise ValueError("Invalid multipolygon member.")
        ref, kind, role = member.get("ref"), member.get("type"), member.get("role")
        if type(ref) is not int or ref < 1 or kind != "way" or role not in ("outer", "inner"):
            raise ValueError("Only way members with explicit outer/inner roles are supported.")
        if ref in consumed:
            raise ValueError("Duplicate multipolygon way member.")
        consumed.add(ref)
        source = lookup.get(("way", ref))
        if source is None:
            source = member
        version = source.get("version")
        if type(version) is not int or version < 1:
            raise ValueError("Multipolygon way members require source versions.")
        changed_at = date_validator(source.get("timestamp"))
        raw_geometry = source.get("geometry")
        if type(raw_geometry) is not list or len(raw_geometry) > max_positions - positions:
            raise ValueError("Multipolygon member position limit exceeded or geometry missing.")
        if source is not member:
            for field in ("version", "timestamp", "nodes"):
                if field in member and member[field] != source.get(field):
                    raise ValueError("Inline and snapshot member provenance disagree.")
        if source is not member and "geometry" in member:
            if type(member["geometry"]) is not list or len(member["geometry"]) > max_positions - positions:
                raise ValueError("Multipolygon inline position limit exceeded.")
            if path_coordinates(member["geometry"]) != path_coordinates(raw_geometry):
                raise ValueError("Inline and snapshot member geometries disagree.")
        points = path_coordinates(raw_geometry)
        positions += len(points)
        if positions > max_positions:
            raise ValueError("Multipolygon member position limit exceeded.")
        nodes = source.get("nodes")
        if nodes is not None:
            if (type(nodes) is not list or len(nodes) != len(points)
                    or any(type(node) is not int or node < 1 for node in nodes)):
                raise ValueError("Invalid multipolygon member node identities.")
            if (nodes[0] == nodes[-1]) != (points[0] == points[-1]):
                raise ValueError("Member node and coordinate closure disagree.")
            for node, point in zip(nodes, points):
                if node in node_positions and node_positions[node] != point:
                    raise ValueError("One OSM node has conflicting coordinates.")
                node_positions[node] = point
            start, end = nodes[0], nodes[-1]
            modes.add("osm-node-id")
        else:
            start, end = tuple(points[0]), tuple(points[-1])
            modes.add("exact-coordinate")
        paths.append((role, ref, start, end, points))
        sources.append({"id": f"https://www.openstreetmap.org/way/{ref}",
                        "version": str(version), "source_updated_at": changed_at,
                        "role": role})
    if len(modes) != 1:
        raise ValueError("Mixed node-identity and coordinate-only memberships are unsupported.")
    rings = {"outer": [], "inner": []}
    for role in rings:
        open_paths, endpoints = {}, {}
        for path_role, ref, start, end, points in sorted(paths, key=lambda value: value[1]):
            if path_role != role:
                continue
            if start == end:
                rings[role].append(points)
                continue
            open_paths[ref] = (start, end, points)
            endpoints.setdefault(start, []).append(ref)
            endpoints.setdefault(end, []).append(ref)
        if any(len(refs) != 2 for refs in endpoints.values()):
            raise ValueError("Multipolygon boundary is incomplete or has ambiguous endpoints.")
        remaining = set(open_paths)
        while remaining:
            first = min(remaining)
            start, end, points = open_paths[first]
            ring = list(points)
            remaining.remove(first)
            while end != start:
                choices = [ref for ref in endpoints[end] if ref in remaining]
                if len(choices) != 1:
                    raise ValueError("Multipolygon boundary cannot be joined unambiguously.")
                ref = choices[0]
                left, right, points = open_paths[ref]
                if left == end:
                    end, extension = right, points
                else:
                    end, extension = left, list(reversed(points))
                ring.extend(extension[1:])
                remaining.remove(ref)
            if ring[0] != ring[-1]:
                raise ValueError("Joined node identities have inconsistent coordinates.")
            rings[role].append(ring)
    return rings["outer"], rings["inner"], consumed, sources, modes.pop()
