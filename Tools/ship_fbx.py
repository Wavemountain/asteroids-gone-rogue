#!/usr/bin/env python3
"""FBX 7.4 checks for Ship_Dart and Ship_Anvil against Ship_Hero.

Unity is not required. The reader covers binary FBX 7400 (32-bit offsets):
GlobalSettings axes, root Lcl rotation/scale, mesh bounds, and tri/vert counts.
"""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

MAGIC = b"Kaydara FBX Binary  \x00\x1a\x00"
TRI_CAP = 2800
VERT_CAP = 1400
FOLDERS = ("Assets/Art/Import", "Assets/Resources/Art/Import")
SHIPS = ("Ship_Hero", "Ship_Dart", "Ship_Anvil")
AXIS_KEYS = (
    "UpAxis",
    "UpAxisSign",
    "FrontAxis",
    "FrontAxisSign",
    "CoordAxis",
    "CoordAxisSign",
    "UnitScaleFactor",
    "OriginalUnitScaleFactor",
)
HERO_MATERIALS = (
    "Mat_Ship_Hull",
    "Mat_Preview_Accent",
    "Mat_Preview_Cyan",
    "Mat_Ship_AccentHot_Hero",
)
_CONST = re.compile(r"public const float (\w+) = ([0-9.]+)f;")
_INT_CONST = re.compile(r"public const int Direction = ([0-9]+);")


def _array(data: bytes, pos: int, code: str):
    count, encoding, comp_len = struct.unpack_from("<III", data, pos)
    pos += 12
    raw = data[pos : pos + comp_len]
    pos += comp_len
    if encoding == 1:
        raw = zlib.decompress(raw)
    elif encoding != 0:
        raise ValueError(f"unknown array encoding {encoding}")
    fmt = {"f": "f", "d": "d", "i": "i", "l": "q", "b": "b"}[code]
    size = struct.calcsize("<" + fmt)
    if len(raw) < count * size:
        raise ValueError(f"short {code} array")
    values = struct.unpack_from("<" + (fmt * count), raw) if count else ()
    return values, pos


def _prop(data: bytes, pos: int):
    code = chr(data[pos])
    pos += 1
    if code == "Y":
        return struct.unpack_from("<h", data, pos)[0], pos + 2
    if code == "C":
        return bool(data[pos]), pos + 1
    if code == "I":
        return struct.unpack_from("<i", data, pos)[0], pos + 4
    if code == "F":
        return struct.unpack_from("<f", data, pos)[0], pos + 4
    if code == "D":
        return struct.unpack_from("<d", data, pos)[0], pos + 8
    if code == "L":
        return struct.unpack_from("<q", data, pos)[0], pos + 8
    if code in ("f", "d", "i", "l", "b"):
        return _array(data, pos, code)
    if code in ("S", "R"):
        length = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        blob = data[pos : pos + length]
        pos += length
        if code == "S":
            return blob.decode("utf-8", "replace"), pos
        return blob, pos
    raise ValueError(f"unknown FBX property {code!r}")


def _nodes(data: bytes, pos: int, end: int, version: int):
    found = []
    while pos < end:
        if version >= 7500:
            end_off, num_props, _prop_len = struct.unpack_from("<QQQ", data, pos)
            pos += 24
        else:
            end_off, num_props, _prop_len = struct.unpack_from("<III", data, pos)
            pos += 12
        name_len = data[pos]
        pos += 1
        if end_off == 0 and num_props == 0 and name_len == 0:
            break
        name = data[pos : pos + name_len].decode("utf-8", "replace")
        pos += name_len
        props = []
        for _ in range(num_props):
            value, pos = _prop(data, pos)
            props.append(value)
        children = []
        if pos < end_off:
            children, pos = _nodes(data, pos, end_off, version)
        if pos < end_off:
            pos = end_off
        found.append((name, props, children))
    return found, pos


def _clean(value) -> str:
    if isinstance(value, str):
        return value.split("\x00", 1)[0]
    return str(value)


def _props70(children):
    found = {}
    for name, props, kids in children:
        if name != "Properties70":
            continue
        for prop_name, prop_props, _kids in kids:
            if prop_name == "P" and prop_props:
                found[prop_props[0]] = prop_props
    return found


def _parse(path: Path):
    data = path.read_bytes()
    if not data.startswith(MAGIC):
        raise ValueError(f"{path} is not binary FBX")
    version = struct.unpack_from("<I", data, len(MAGIC))[0]
    nodes, _pos = _nodes(data, len(MAGIC) + 4, len(data), version)
    return version, nodes


def _vec3(props, key, default):
    raw = props.get(key)
    if raw is None or len(raw) < 3:
        return default
    return (float(raw[-3]), float(raw[-2]), float(raw[-1]))


def _near(a: float, b: float, tol: float = 1e-3) -> bool:
    return abs(a - b) <= tol


def load_ship(path: Path) -> dict:
    version, nodes = _parse(path)
    axes = {}
    models = {}
    geos = {}
    materials = []
    parents = {}
    for name, props, children in nodes:
        if name == "GlobalSettings":
            settings = _props70(children)
            for key in AXIS_KEYS:
                raw = settings.get(key)
                axes[key] = raw[-1] if raw else None
        elif name == "Objects":
            for child_name, child_props, child_kids in children:
                if child_name == "Model" and len(child_props) >= 2:
                    model_id = int(child_props[0])
                    label = _clean(child_props[1])
                    kind = _clean(child_props[2]) if len(child_props) > 2 else ""
                    p70 = _props70(child_kids)
                    models[model_id] = {
                        "name": label,
                        "kind": kind,
                        "rotation": _vec3(p70, "Lcl Rotation", (0.0, 0.0, 0.0)),
                        "scale": _vec3(p70, "Lcl Scaling", (1.0, 1.0, 1.0)),
                        "translation": _vec3(p70, "Lcl Translation", (0.0, 0.0, 0.0)),
                    }
                elif child_name == "Geometry" and child_props:
                    geo_id = int(child_props[0])
                    verts = None
                    polys = None
                    for geo_name, geo_props, _geo_kids in child_kids:
                        if geo_name == "Vertices" and geo_props:
                            verts = geo_props[0]
                        elif geo_name == "PolygonVertexIndex" and geo_props:
                            polys = geo_props[0]
                    geos[geo_id] = {"name": _clean(child_props[1]) if len(child_props) > 1 else "", "verts": verts, "polys": polys}
                elif child_name == "Material" and len(child_props) > 1:
                    materials.append(_clean(child_props[1]))
        elif name == "Connections":
            for _child_name, child_props, _kids in children:
                if len(child_props) >= 3 and _clean(child_props[0]) == "OO":
                    parents[int(child_props[1])] = int(child_props[2])
    return {
        "version": version,
        "axes": axes,
        "models": models,
        "geos": geos,
        "materials": materials,
        "parents": parents,
    }


def _tri_count(polys) -> int:
    if not polys:
        return 0
    tris = 0
    corners = 0
    for index in polys:
        corners += 1
        if index < 0:
            tris += max(0, corners - 2)
            corners = 0
    return tris


def _bounds(verts):
    xs = verts[0::3]
    ys = verts[1::3]
    zs = verts[2::3]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def _rx90(x: float, y: float, z: float):
    """Root -90° X, then Unity file-scale 0.01 times node scale 100.

    Authoring vertices are already in meters. The 100 and 0.01 cancel, matching
    Ship_Hero under bakeAxisConversion 0 / useFileScale 1 / globalScale 1.
    Nose (authoring -Y) lands on Unity +Z.
    """
    return (x, z, -y)


def unity_mesh(ship: dict, part: str):
    models = ship["models"]
    parents = ship["parents"]
    part_ids = [model_id for model_id, model in models.items() if model["name"] == part]
    if len(part_ids) != 1:
        return None
    part_id = part_ids[0]
    points = []
    tris = 0
    verts = 0
    for geo_id, geo in ship["geos"].items():
        if parents.get(geo_id) != part_id or not geo["verts"]:
            continue
        raw = geo["verts"]
        verts += len(raw) // 3
        tris += _tri_count(geo["polys"])
        for i in range(0, len(raw), 3):
            points.append(_rx90(raw[i], raw[i + 1], raw[i + 2]))
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    return {
        "verts": verts,
        "tris": tris,
        "min": (min(xs), min(ys), min(zs)),
        "max": (max(xs), max(ys), max(zs)),
        "centroid": (sum(xs) / len(xs), sum(ys) / len(ys), sum(zs) / len(zs)),
    }


def unity_bounds(ship: dict):
    parts = {}
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    tris = 0
    verts = 0
    for part in ("Ship_Body", "Ship_Nose", "Ship_Engine"):
        mesh = unity_mesh(ship, part)
        if mesh is None:
            return None
        parts[part] = mesh
        tris += mesh["tris"]
        verts += mesh["verts"]
        for axis in range(3):
            mins[axis] = min(mins[axis], mesh["min"][axis])
            maxs[axis] = max(maxs[axis], mesh["max"][axis])
    size = tuple(maxs[i] - mins[i] for i in range(3))
    return {"parts": parts, "min": tuple(mins), "max": tuple(maxs), "size": size, "tris": tris, "verts": verts}


def _root(ship: dict, ship_name: str):
    roots = [model for model in ship["models"].values() if model["name"] == ship_name and model["kind"] == "Null"]
    return roots[0] if len(roots) == 1 else None


def _child_names(ship: dict, ship_name: str) -> set[str]:
    root_ids = [model_id for model_id, model in ship["models"].items() if model["name"] == ship_name]
    if len(root_ids) != 1:
        return set()
    root_id = root_ids[0]
    names = set()
    for model_id, model in ship["models"].items():
        if ship["parents"].get(model_id) == root_id:
            names.add(model["name"])
    return names


def _hitbox_constants(root: Path) -> dict:
    text = (root / "Assets/Scripts/Core/ShipHitbox.cs").read_text(encoding="utf-8")
    found = {name: float(value) for name, value in _CONST.findall(text)}
    direction = _INT_CONST.search(text)
    if direction is None:
        raise ValueError("ShipHitbox.Direction missing")
    found["Direction"] = int(direction.group(1))
    return found


def derive_hitbox(mesh_length: float, mesh_width: float, mesh_height: float, constants: dict) -> dict:
    """Mirror of ShipHitbox.Derive: one capsule, mesh extents are not stats."""
    radius = constants["Radius"]
    height = constants["Height"]
    direction = constants["Direction"]
    if mesh_length <= 0 or mesh_width <= 0 or mesh_height <= 0:
        radius = constants["Radius"]
        height = constants["Height"]
        direction = constants["Direction"]
    return {"radius": radius, "height": height, "direction": direction, "center": (0.0, 0.0, 0.0)}


def within_mesh(mesh_length: float, mesh_width: float, mesh_height: float, constants: dict) -> bool:
    if mesh_length <= 0 or mesh_width <= 0 or mesh_height <= 0:
        return False
    if mesh_length < constants["Height"] * constants["LengthMinFactor"]:
        return False
    if mesh_length > constants["Height"] * constants["LengthMaxFactor"]:
        return False
    half_width = mesh_width * 0.5
    if half_width < constants["Radius"] * constants["HalfWidthMinFactor"]:
        return False
    if half_width > constants["Radius"] * constants["HalfWidthMaxFactor"]:
        return False
    if mesh_height < constants["HeightMin"]:
        return False
    if mesh_height > constants["Radius"] * constants["HeightMaxFactor"]:
        return False
    return True


def _axes_match(hero: dict, other: dict) -> bool:
    for key in AXIS_KEYS:
        if hero["axes"].get(key) != other["axes"].get(key):
            return False
    return True


def _root_matches(hero_root: dict, other_root: dict) -> bool:
    for index in range(3):
        if not _near(hero_root["rotation"][index], other_root["rotation"][index], 1e-4):
            return False
        if not _near(hero_root["scale"][index], other_root["scale"][index], 1e-3):
            return False
    return True


def check(root: Path) -> list[str]:
    errors = []
    try:
        constants = _hitbox_constants(root)
    except (OSError, ValueError) as exc:
        return [f"ShipHitbox constants: {exc}"]
    if constants.get("Radius") != 0.55 or constants.get("Height") != 3.0 or constants.get("Direction") != 2:
        errors.append(f"ShipHitbox must stay Arrow's capsule 0.55 / 3 / Z, got {constants}")

    parsed = {}
    for name in SHIPS:
        art = root / "Assets/Art/Import" / f"{name}.fbx"
        resources = root / "Assets/Resources/Art/Import" / f"{name}.fbx"
        if not art.is_file() or not resources.is_file():
            errors.append(f"{name}.fbx missing from Art or Resources import")
            continue
        if art.read_bytes() != resources.read_bytes():
            errors.append(f"{name}.fbx differs between Art and Resources")
        try:
            parsed[name] = load_ship(art)
        except (OSError, ValueError, struct.error, zlib.error) as exc:
            errors.append(f"{name}.fbx parse failed: {exc}")
    if "Ship_Hero" not in parsed:
        return errors

    hero = parsed["Ship_Hero"]
    hero_root = _root(hero, "Ship_Hero")
    hero_bounds = unity_bounds(hero)
    if hero_root is None or hero_bounds is None:
        errors.append("Ship_Hero is missing its root null or Body/Nose/Engine meshes")
        return errors
    if hero.get("version") != 7400:
        errors.append(f"Ship_Hero FBX version {hero.get('version')} is not 7400")
    if hero_bounds["tris"] > TRI_CAP or hero_bounds["verts"] > VERT_CAP:
        errors.append(f"Ship_Hero over cap tris={hero_bounds['tris']} verts={hero_bounds['verts']}")

    hero_hitbox = derive_hitbox(hero_bounds["size"][2], hero_bounds["size"][0], hero_bounds["size"][1], constants)
    for name in ("Ship_Dart", "Ship_Anvil"):
        ship = parsed.get(name)
        if ship is None:
            continue
        if ship.get("version") != 7400:
            errors.append(f"{name} FBX version {ship.get('version')} is not 7400")
        if not _axes_match(hero, ship):
            errors.append(f"{name} GlobalSettings {ship['axes']} != Ship_Hero {hero['axes']}")
        root_node = _root(ship, name)
        if root_node is None:
            errors.append(f"{name} root null missing")
        elif not _root_matches(hero_root, root_node):
            errors.append(
                f"{name} root rotation/scale {root_node['rotation']} {root_node['scale']} "
                f"!= Ship_Hero {hero_root['rotation']} {hero_root['scale']}"
            )
        children = _child_names(ship, name)
        for required in ("Ship_Body", "Ship_Nose", "Ship_Engine", "Muzzle"):
            if required not in children:
                errors.append(f"{name} is missing child {required}")
        materials = set(ship["materials"])
        for material in HERO_MATERIALS:
            if material not in materials:
                errors.append(f"{name} is missing material {material}")
        if len(materials) > 4:
            errors.append(f"{name} has {len(materials)} materials, cap is 4")
        bounds = unity_bounds(ship)
        if bounds is None:
            errors.append(f"{name} mesh bounds missing")
            continue
        if bounds["tris"] > TRI_CAP or bounds["verts"] > VERT_CAP:
            errors.append(f"{name} over cap tris={bounds['tris']} verts={bounds['verts']}")
        length = bounds["size"][2]
        width = bounds["size"][0]
        tall = bounds["size"][1]
        hitbox = derive_hitbox(length, width, tall, constants)
        if hitbox != hero_hitbox:
            errors.append(f"{name} hitbox {hitbox} != Arrow {hero_hitbox}")
        if not within_mesh(length, width, tall, constants):
            errors.append(f"{name} mesh {length:.3f} x {width:.3f} x {tall:.3f} is outside the Arrow capsule")
        nose_z = bounds["parts"]["Ship_Nose"]["centroid"][2]
        engine_z = bounds["parts"]["Ship_Engine"]["centroid"][2]
        if nose_z <= 0.4 or engine_z >= -0.4:
            errors.append(f"{name} nose/engine not on +Z/-Z after the Hero transform ({nose_z:.3f}, {engine_z:.3f})")
        hero_width = hero_bounds["size"][0]
        if name == "Ship_Dart" and width >= hero_width:
            errors.append(f"Ship_Dart width {width:.3f} is not narrower than Ship_Hero {hero_width:.3f}")
        if name == "Ship_Anvil" and width <= hero_width:
            errors.append(f"Ship_Anvil width {width:.3f} is not wider than Ship_Hero {hero_width:.3f}")
        hero_length = hero_bounds["size"][2]
        if abs(length - hero_length) > 0.12:
            errors.append(f"{name} length {length:.3f} is not the Hero span {hero_length:.3f}")
        muzzle = next((model for model in ship["models"].values() if model["name"] == "Muzzle"), None)
        if muzzle is None or not _near(muzzle["translation"][1], -1.65, 1e-3):
            errors.append(f"{name} Muzzle is not at authoring (0, -1.65, 0)")

    for name in SHIPS:
        for folder in FOLDERS:
            meta = root / folder / f"{name}.fbx.meta"
            if not meta.is_file():
                errors.append(f"missing {meta.relative_to(root)}")
                continue
            text = meta.read_text(encoding="utf-8")
            for flag in (
                "globalScale: 1",
                "useFileScale: 1",
                "bakeAxisConversion: 0",
                "preserveHierarchy: 1",
                "addColliders: 0",
                "materialImportMode: 2",
                "animationType: 0",
                "isReadable: 0",
            ):
                if flag not in text:
                    errors.append(f"{name}.fbx.meta in {folder} missing {flag}")
    return errors


def describe(root: Path) -> str:
    lines = []
    for name in SHIPS:
        path = root / "Assets/Art/Import" / f"{name}.fbx"
        ship = load_ship(path)
        bounds = unity_bounds(ship)
        root_node = _root(ship, name)
        axes = ship["axes"]
        lines.append(
            f"{name}: Up={axes.get('UpAxis')}/{axes.get('UpAxisSign')} "
            f"Front={axes.get('FrontAxis')}/{axes.get('FrontAxisSign')} "
            f"Coord={axes.get('CoordAxis')}/{axes.get('CoordAxisSign')} "
            f"Unit={axes.get('UnitScaleFactor')} "
            f"rootRot={tuple(round(v, 5) for v in root_node['rotation'])} "
            f"rootScale={tuple(round(v, 3) for v in root_node['scale'])} "
            f"tris={bounds['tris']} verts={bounds['verts']} "
            f"size={tuple(round(v, 3) for v in bounds['size'])}"
        )
    return "\n".join(lines)
