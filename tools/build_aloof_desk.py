"""Build & Cycles-bake 'The Aloof Desk' master 3D set (Phase 2A-Part 2).

Generates:
  - assets/sets/aloof_desk/aloof_desk.blend
  - assets/sets/aloof_desk/aloof_desk.glb
  - assets/sets/aloof_desk/aloof_desk_lightmap.png
  - assets/sets/aloof_desk/anchors.json
  - tmp/phase2a-blender-preview.png
  - tmp/phase2a-ptero-closeup.png

Run via:
  tools/sand3d/.venv/Scripts/python.exe tools/build_aloof_desk.py
"""
from __future__ import annotations

import json
import math
import os
import struct
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_DIR = REPO_ROOT / "tmp"
TMP_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("OPTIX_CACHE_PATH", str(TMP_DIR / "optix_cache"))

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
import numpy as np

OUT_DIR = REPO_ROOT / "assets" / "sets" / "aloof_desk"

BLEND_PATH = OUT_DIR / "aloof_desk.blend"
GLB_PATH = OUT_DIR / "aloof_desk.glb"
LIGHTMAP_PATH = OUT_DIR / "aloof_desk_lightmap.png"
ANCHORS_PATH = OUT_DIR / "anchors.json"
PREVIEW_PATH = TMP_DIR / "phase2a-blender-preview.png"
CLOSEUP_PATH = TMP_DIR / "phase2a-ptero-closeup.png"

# Blender (+Z up) -> Three.js / glTF (+Y up): (x, y, z) -> (x, z, -y)
BLENDER_TO_YUP = Matrix((
    (1.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, -1.0, 0.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
))
YUP_TO_BLENDER = BLENDER_TO_YUP.inverted()


def hex_to_linear_rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    """Convert an sRGB hex string (#RRGGBB) to linear RGBA for Blender shaders."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def srgb_to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), alpha)


PALETTE = {
    "pitch_charcoal": "#0B0B0C",
    "dark_walnut": "#1E1612",
    "matte_slate": "#1A1D21",
    "archive_cream": "#F2E8D5",
    "stamp_crimson": "#D93829",
    "tactical_teal": "#2B5B6C",
    "brushed_brass": "#C89D4C",
}


def make_pbr_material(
    name: str,
    hex_color: str,
    *,
    metallic: float = 0.0,
    roughness: float = 0.5,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.15,
) -> bpy.types.Material:
    """Create a strictly opaque PBR Principled BSDF material (zero transmission)."""
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = hex_to_linear_rgba(hex_color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.0
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def ensure_uv_layers(mesh: bpy.types.Mesh, *, include_lightmap_uv: bool = True) -> None:
    """Ensure UVMap (channel 0) and optionally UVMap_Lightmap (channel 1) exist on mesh."""
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    else:
        mesh.uv_layers[0].name = "UVMap"
    if include_lightmap_uv:
        if len(mesh.uv_layers) < 2:
            mesh.uv_layers.new(name="UVMap_Lightmap")
        else:
            mesh.uv_layers[1].name = "UVMap_Lightmap"


def apply_smooth_by_angle(obj: bpy.types.Object, angle_deg: float = 35.0) -> None:
    """Apply smooth shading using Blender 5.2 LTS shade_smooth + shade_smooth_by_angle."""
    obj.data.shade_smooth()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg))


def create_mesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    material: bpy.types.Material,
    *,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    smooth: bool = True,
    smooth_angle: float = 35.0,
    include_lightmap_uv: bool = True,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Finalize a bmesh into a Blender mesh object with UVMap (+ optional UVMap_Lightmap)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    ensure_uv_layers(mesh, include_lightmap_uv=include_lightmap_uv)
    mesh.materials.append(material)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(obj)
    if parent is not None:
        obj.parent = parent

    if smooth:
        apply_smooth_by_angle(obj, smooth_angle)
    else:
        mesh.shade_flat()

    bpy.context.view_layer.update()
    return obj


def create_empty(
    name: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *,
    parent: bpy.types.Object | None = None,
    display_size: float = 0.08,
) -> bpy.types.Object:
    """Create a named Empty anchor/pivot node."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = display_size
    emp.location = location
    emp.rotation_euler = rotation
    bpy.context.scene.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    bpy.context.view_layer.update()
    return emp


def bmesh_beveled_box(
    size: tuple[float, float, float],
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.002,
    segments: int = 2,
) -> bmesh.types.BMesh:
    """Create a micro-beveled box centered at `center`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        max_b = min(sx, sy, sz) * 0.25
        b = min(bevel, max_b)
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=b,
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    if center != (0.0, 0.0, 0.0):
        bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return bm


def bmesh_beveled_cylinder(
    radius: float,
    height: float,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *,
    segs: int = 32,
    bevel: float = 0.002,
    bevel_segments: int = 2,
    radius_top: float | None = None,
) -> bmesh.types.BMesh:
    """Create a vertical cylinder with micro-beveled top and bottom rims."""
    bm = bmesh.new()
    r2 = radius if radius_top is None else radius_top
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=r2,
        depth=height,
    )
    if bevel > 0.0:
        rim_edges = [
            e for e in bm.edges
            if len(e.link_faces) == 2
            and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5
        ]
        if rim_edges:
            b = min(bevel, height * 0.25, min(radius, r2) * 0.25)
            bmesh.ops.bevel(
                bm,
                geom=rim_edges,
                offset=b,
                segments=bevel_segments,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
    if center != (0.0, 0.0, 0.0):
        bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return bm


def bmesh_lathe(
    profile_rz: list[tuple[float, float]],
    segs: int = 28,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> bmesh.types.BMesh:
    """Revolve a 2D (radius, z) profile around the Z axis."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in profile_rz:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)

    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))

    if cap_bottom and profile_rz[0][0] > 1e-5:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and profile_rz[-1][0] > 1e-5:
        bm.faces.new(rings[-1])
    return bm


def bmesh_tube_along_points(
    points: list[tuple[float, float, float]],
    radius: float,
    segs: int = 14,
) -> bmesh.types.BMesh:
    """Sweep a circular cross-section along a polyline in 3D."""
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    rings: list[list[bmesh.types.BMVert]] = []
    prev_normal = Vector((1.0, 0.0, 0.0))

    for idx, p in enumerate(pts):
        if idx == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[idx + 1] - pts[idx - 1]).normalized()

        if abs(tangent.dot(prev_normal)) > 0.95:
            prev_normal = Vector((0.0, 1.0, 0.0))
        binorm = tangent.cross(prev_normal).normalized()
        norm = binorm.cross(tangent).normalized()
        prev_normal = norm

        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            offset = (norm * math.cos(ang) + binorm * math.sin(ang)) * radius
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return bm


def create_planar_uv_quad(
    name: str,
    width: float,
    height: float,
    material: bpy.types.Material,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """Create a 1-quad planar UV target mesh with exact [0,1]x[0,1] UVMap on channel 0."""
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))

    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv

    obj = create_mesh_object(
        name,
        bm,
        material,
        location=location,
        rotation=rotation,
        parent=parent,
        smooth=False,
        include_lightmap_uv=False,
    )
    return obj


def build_room_enclosure(mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """Build dark investigative study enclosure (floor, back wall with wainscoting, side walls, ceiling)."""
    objs: list[bpy.types.Object] = []

    # Matte Pitch Charcoal floor (6.2m x 5.6m, Z=0)
    objs.append(create_mesh_object(
        "ROOM_FLOOR",
        bmesh_beveled_box((6.2, 5.6, 0.04), center=(0.0, -0.8, -0.02), bevel=0.002, segments=1),
        mats["charcoal"],
        smooth=False,
    ))

    # Back wall at Y = +1.64m
    objs.append(create_mesh_object(
        "ROOM_WALL_BACK",
        bmesh_beveled_box((6.2, 0.08, 3.4), center=(0.0, 1.66, 1.70), bevel=0.002, segments=1),
        mats["charcoal"],
        smooth=False,
    ))

    # Subtle dark walnut dado rail & vertical fluted acoustic slats flanking the briefing wall
    objs.append(create_mesh_object(
        "ROOM_DADO_RAIL",
        bmesh_beveled_box((6.1, 0.04, 0.055), center=(0.0, 1.605, 0.92), bevel=0.002, segments=2),
        mats["walnut"],
    ))
    objs.append(create_mesh_object(
        "ROOM_BASEBOARD",
        bmesh_beveled_box((6.1, 0.035, 0.14), center=(0.0, 1.608, 0.07), bevel=0.002, segments=1),
        mats["walnut"],
    ))

    # Vertical acoustic slats on left & right wings of back wall (outside 2.6m briefing wall)
    slat_xs = [x * 0.14 for x in range(-20, -10)] + [x * 0.14 for x in range(11, 21)]
    bm_slats = bmesh.new()
    for sx in slat_xs:
        sub = bmesh_beveled_box((0.042, 0.024, 2.36), center=(sx, 1.605, 2.13), bevel=0.002, segments=1)
        for v in sub.verts:
            bm_slats.verts.new(v.co)
        bm_slats.verts.ensure_lookup_table()
        offset = len(bm_slats.verts) - len(sub.verts)
        for f in sub.faces:
            bm_slats.faces.new([bm_slats.verts[v.index + offset] for v in f.verts])
        sub.free()
    objs.append(create_mesh_object("ROOM_BACK_SLATS", bm_slats, mats["walnut_dark"], smooth=False))

    # Side walls & ceiling (keep front open for camera)
    objs.append(create_mesh_object(
        "ROOM_WALL_LEFT",
        bmesh_beveled_box((0.08, 5.6, 3.4), center=(-3.06, -0.8, 1.70), bevel=0.002, segments=1),
        mats["charcoal"],
        smooth=False,
    ))
    objs.append(create_mesh_object(
        "ROOM_WALL_RIGHT",
        bmesh_beveled_box((0.08, 5.6, 3.4), center=(3.06, -0.8, 1.70), bevel=0.002, segments=1),
        mats["charcoal"],
        smooth=False,
    ))
    objs.append(create_mesh_object(
        "ROOM_CEILING",
        bmesh_beveled_box((6.2, 5.6, 0.08), center=(0.0, -0.8, 3.44), bevel=0.002, segments=1),
        mats["charcoal"],
        smooth=False,
    ))
    return objs


def build_zone_a_desk_and_lamp(
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build Zone A: 2.4m x 1.1m desk, recessed brass lighttable, MESH_LIGHTTABLE_SCREEN, and banker's lamp."""
    static_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    desk_h = 0.76
    slab_t = 0.048
    lt_cx, lt_cy = 0.0, -0.05
    lt_w, lt_d = 0.72, 0.48
    bezel_pad = 0.022
    outer_w, outer_d = lt_w + 2 * bezel_pad, lt_d + 2 * bezel_pad

    # Build seamless 2.4m x 1.1m walnut desk top with rectangular cutout for the flush lighttable
    x0, x1 = -1.20, 1.20
    y0, y1 = -0.55, 0.55
    hx0, hx1 = lt_cx - outer_w * 0.5, lt_cx + outer_w * 0.5
    hy0, hy1 = lt_cy - outer_d * 0.5, lt_cy + outer_d * 0.5
    z_bot, z_top = desk_h - slab_t, desk_h

    bm_slab = bmesh.new()
    outer_pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    inner_pts = [(hx0, hy0), (hx1, hy0), (hx1, hy1), (hx0, hy1)]

    ot = [bm_slab.verts.new((px, py, z_top)) for px, py in outer_pts]
    ob = [bm_slab.verts.new((px, py, z_bot)) for px, py in outer_pts]
    it = [bm_slab.verts.new((px, py, z_top)) for px, py in inner_pts]
    ib = [bm_slab.verts.new((px, py, z_bot)) for px, py in inner_pts]

    for i in range(4):
        ni = (i + 1) % 4
        bm_slab.faces.new((ot[i], ot[ni], it[ni], it[i]))   # top ring
        bm_slab.faces.new((ib[i], ib[ni], ob[ni], ob[i]))   # bottom ring
        bm_slab.faces.new((ob[i], ob[ni], ot[ni], ot[i]))   # outer perimeter wall
        bm_slab.faces.new((it[i], it[ni], ib[ni], ib[i]))   # inner cutout wall

    bmesh.ops.recalc_face_normals(bm_slab, faces=bm_slab.faces)
    bmesh.ops.bevel(
        bm_slab,
        geom=list(bm_slab.edges),
        offset=0.0025,
        segments=2,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )
    static_objs.append(create_mesh_object("DESK_TOP_SLAB", bm_slab, mats["walnut"]))

    # Solid under-well floor under lighttable so zero underside gaps exist
    static_objs.append(create_mesh_object(
        "DESK_LIGHTTABLE_WELL",
        bmesh_beveled_box((outer_w + 0.04, outer_d + 0.04, 0.024), center=(lt_cx, lt_cy, desk_h - slab_t + 0.012), bevel=0.002, segments=1),
        mats["slate"],
    ))

    # Mid-century recessed slate apron & twin drawer pedestals (under left & right desk wings)
    static_objs.append(create_mesh_object(
        "DESK_APRON",
        bmesh_beveled_box((2.24, 0.94, 0.095), center=(0.0, 0.0, desk_h - slab_t - 0.047), bevel=0.002, segments=2),
        mats["walnut_dark"],
    ))
    for side, sx in (("LEFT", -0.82), ("RIGHT", 0.82)):
        static_objs.append(create_mesh_object(
            f"DESK_DRAWER_BOX_{side}",
            bmesh_beveled_box((0.52, 0.88, 0.16), center=(sx, 0.0, desk_h - slab_t - 0.09), bevel=0.0025, segments=2),
            mats["walnut"],
        ))
        static_objs.append(create_mesh_object(
            f"DESK_DRAWER_PULL_{side}",
            bmesh_beveled_box((0.16, 0.022, 0.016), center=(sx, -0.452, desk_h - slab_t - 0.09), bevel=0.002, segments=2),
            mats["brass"],
        ))

    # 4 mid-century tapered walnut legs + brushed brass ferrules down to Z=0.0
    leg_positions = [(-1.04, -0.40), (1.04, -0.40), (-1.04, 0.40), (1.04, 0.40)]
    leg_h = desk_h - slab_t
    ferrule_h = 0.09
    for idx, (lx, ly) in enumerate(leg_positions):
        tilt_x = -0.06 if ly < 0 else 0.06
        tilt_y = 0.06 if lx < 0 else -0.06
        static_objs.append(create_mesh_object(
            f"DESK_LEG_{idx}",
            bmesh_beveled_cylinder(0.019, leg_h - ferrule_h, center=(0.0, 0.0, ferrule_h + (leg_h - ferrule_h) * 0.5),
                                   segs=20, bevel=0.002, radius_top=0.031),
            mats["walnut"],
            location=(lx, ly, 0.0),
            rotation=(tilt_x, tilt_y, 0.0),
        ))
        static_objs.append(create_mesh_object(
            f"DESK_LEG_FERRULE_{idx}",
            bmesh_beveled_cylinder(0.016, ferrule_h, center=(0.0, 0.0, ferrule_h * 0.5),
                                   segs=20, bevel=0.0018, radius_top=0.019),
            mats["brass"],
            location=(lx, ly, 0.0),
            rotation=(tilt_x, tilt_y, 0.0),
        ))

    # Brushed brass flush lighttable bezel (4 mitered/beveled strips framing 0.72 x 0.48)
    bz_h = 0.012
    bz_z = desk_h - 0.003
    bezel_bars = [
        ("LT_BEZEL_FRONT", (outer_w, bezel_pad, bz_h), (lt_cx, lt_cy - lt_d * 0.5 - bezel_pad * 0.5, bz_z)),
        ("LT_BEZEL_BACK", (outer_w, bezel_pad, bz_h), (lt_cx, lt_cy + lt_d * 0.5 + bezel_pad * 0.5, bz_z)),
        ("LT_BEZEL_LEFT", (bezel_pad, lt_d, bz_h), (lt_cx - lt_w * 0.5 - bezel_pad * 0.5, lt_cy, bz_z)),
        ("LT_BEZEL_RIGHT", (bezel_pad, lt_d, bz_h), (lt_cx + lt_w * 0.5 + bezel_pad * 0.5, lt_cy, bz_z)),
    ]
    for bname, bsize, bpos in bezel_bars:
        static_objs.append(create_mesh_object(
            bname,
            bmesh_beveled_box(bsize, center=bpos, bevel=0.002, segments=2),
            mats["brass"],
        ))

    # Frosted lighttable planar UV target mesh (3:2 = 0.72m x 0.48m), flush at desk_h - 0.001
    lt_screen = create_planar_uv_quad(
        "MESH_LIGHTTABLE_SCREEN",
        lt_w,
        lt_d,
        mats["lighttable_screen"],
        location=(lt_cx, lt_cy, desk_h - 0.001),
        rotation=(0.0, 0.0, 0.0),
    )
    static_objs.append(lt_screen)

    anchors.append(create_empty(
        "ANCHOR_LIGHTTABLE",
        location=(lt_cx, lt_cy, desk_h),
        rotation=(0.0, 0.0, 0.0),
    ))

    # Warm Brass Banker's Lamp (rear-left: X=-0.80, Y=+0.32, Z=0.76)
    lamp_x, lamp_y = -0.80, 0.32
    lamp_root = create_empty("BANKER_LAMP_ROOT", location=(lamp_x, lamp_y, desk_h), rotation=(0.0, 0.0, -0.45))
    # Remove from anchors export list? Keep banker lamp parent as mesh or keep clean; let's attach parts to base mesh directly!
    bpy.data.objects.remove(lamp_root, do_unlink=True)

    lamp_yaw = -0.48  # angled inward toward lighttable center
    lamp_base_profile = [
        (0.105, 0.0),
        (0.105, 0.010),
        (0.095, 0.016),
        (0.088, 0.022),
        (0.056, 0.032),
        (0.028, 0.044),
        (0.020, 0.068),
        (0.001, 0.070),
    ]
    lamp_base = create_mesh_object(
        "BANKER_LAMP_BASE",
        bmesh_lathe(lamp_base_profile, segs=32),
        mats["brass"],
        location=(lamp_x, lamp_y, desk_h),
        rotation=(0.0, 0.0, lamp_yaw),
    )
    static_objs.append(lamp_base)

    # Curved swan-neck brass stem rising up and forward toward shade
    stem_pts = [
        (0.0, 0.0, 0.062),
        (0.0, -0.012, 0.14),
        (0.0, -0.035, 0.24),
        (0.0, -0.045, 0.34),
        (0.0, -0.015, 0.42),
        (0.0, 0.055, 0.44),
        (0.0, 0.105, 0.40),
    ]
    static_objs.append(create_mesh_object(
        "BANKER_LAMP_STEM",
        bmesh_tube_along_points(stem_pts, radius=0.0105, segs=16),
        mats["brass"],
        parent=lamp_base,
    ))

    # Banker's shade (half-cylinder hood in Tactical Teal outer + Archive Cream inner + brass end caps)
    shade_pivot_loc = (0.0, 0.105, 0.375)
    shade_tilt = (0.28, 0.0, 0.0)
    shade_w = 0.25
    shade_r = 0.068

    # Outer teal glass/enamel hood (190-deg arc along X axis)
    bm_shade = bmesh.new()
    arc_steps = 14
    x_vals = [-shade_w * 0.5, shade_w * 0.5]
    outer_rings = []
    inner_rings = []
    for xv in x_vals:
        orow, irow = [], []
        for k in range(arc_steps + 1):
            theta = -0.10 + (math.pi + 0.20) * (k / arc_steps)
            ry = shade_r * math.cos(theta)
            rz = shade_r * math.sin(theta)
            orow.append(bm_shade.verts.new((xv, ry, rz)))
            irow.append(bm_shade.verts.new((xv, (shade_r - 0.006) * math.cos(theta), (shade_r - 0.006) * math.sin(theta))))
        outer_rings.append(orow)
        inner_rings.append(irow)

    for k in range(arc_steps):
        bm_shade.faces.new((outer_rings[0][k], outer_rings[0][k + 1], outer_rings[1][k + 1], outer_rings[1][k]))
        bm_shade.faces.new((inner_rings[1][k], inner_rings[1][k + 1], inner_rings[0][k + 1], inner_rings[0][k]))
    # Bottom lips
    bm_shade.faces.new((outer_rings[0][0], outer_rings[1][0], inner_rings[1][0], inner_rings[0][0]))
    bm_shade.faces.new((inner_rings[0][-1], inner_rings[1][-1], outer_rings[1][-1], outer_rings[0][-1]))
    # End caps
    for end_idx in (0, 1):
        cap_verts = outer_rings[end_idx] + list(reversed(inner_rings[end_idx]))
        if end_idx == 0:
            cap_verts = list(reversed(cap_verts))
        bm_shade.faces.new(cap_verts)

    static_objs.append(create_mesh_object(
        "BANKER_LAMP_SHADE",
        bm_shade,
        mats["teal"],
        location=shade_pivot_loc,
        rotation=shade_tilt,
        parent=lamp_base,
    ))

    # Brass end yoke caps on shade + warm glowing bulb cap underneath
    for sx_end in (-shade_w * 0.5 - 0.004, shade_w * 0.5 + 0.004):
        static_objs.append(create_mesh_object(
            f"BANKER_LAMP_CAP_{'L' if sx_end < 0 else 'R'}",
            bmesh_beveled_cylinder(0.022, 0.014, bevel=0.002, segs=18),
            mats["brass"],
            location=(sx_end, 0.105, 0.375),
            rotation=(0.0, math.pi * 0.5, 0.0),
            parent=lamp_base,
        ))
    static_objs.append(create_mesh_object(
        "BANKER_LAMP_BULB",
        bmesh_beveled_cylinder(0.022, 0.058, bevel=0.006, segs=16, radius_top=0.016),
        mats["bulb_glow"],
        location=(0.0, 0.105, 0.365),
        rotation=(0.28, math.pi * 0.5, 0.0),
        parent=lamp_base,
    ))

    return static_objs, anchors


def build_zone_b_turntable(
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build Zone B: Left-wing matte obsidian 0.42m cylindrical turntable plinth with brass rim ticks."""
    static_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    desk_h = 0.76
    tx, ty = -0.84, -0.14
    plinth_r = 0.21  # 0.42m diameter
    plinth_h = 0.032

    # Matte obsidian plinth base
    plinth = create_mesh_object(
        "TURNTABLE_PLINTH",
        bmesh_beveled_cylinder(plinth_r, plinth_h, center=(0.0, 0.0, plinth_h * 0.5),
                               segs=48, bevel=0.0025, bevel_segments=2, radius_top=plinth_r - 0.004),
        mats["charcoal"],
        location=(tx, ty, desk_h),
    )
    static_objs.append(plinth)

    # Brushed brass collar ring & recessed slate top platter
    static_objs.append(create_mesh_object(
        "TURNTABLE_BRASS_COLLAR",
        bmesh_beveled_cylinder(plinth_r + 0.003, 0.008, center=(0.0, 0.0, 0.005),
                               segs=48, bevel=0.0015, bevel_segments=1),
        mats["brass"],
        parent=plinth,
    ))
    static_objs.append(create_mesh_object(
        "TURNTABLE_PLATTER",
        bmesh_beveled_cylinder(plinth_r - 0.022, 0.004, center=(0.0, 0.0, plinth_h + 0.001),
                               segs=48, bevel=0.0015, bevel_segments=1),
        mats["slate"],
        parent=plinth,
    ))

    # 24 crisp brushed-brass rim tick marks around perimeter (merged into one lightweight mesh)
    bm_ticks = bmesh.new()
    for i in range(24):
        ang = 2.0 * math.pi * i / 24
        is_cardinal = (i % 6 == 0)
        tick_len = 0.018 if is_cardinal else 0.011
        tick_w = 0.0045 if is_cardinal else 0.0028
        sub = bmesh_beveled_box((tick_len, tick_w, 0.0025), bevel=0.0006, segments=1)
        bmesh.ops.rotate(sub, matrix=Matrix.Rotation(ang, 3, "Z"), verts=sub.verts)
        rr = plinth_r - 0.013
        bmesh.ops.translate(sub, vec=(rr * math.cos(ang), rr * math.sin(ang), plinth_h + 0.0008), verts=sub.verts)

        offset = len(bm_ticks.verts)
        for v in sub.verts:
            bm_ticks.verts.new(v.co)
        bm_ticks.verts.ensure_lookup_table()
        for f in sub.faces:
            bm_ticks.faces.new([bm_ticks.verts[v.index + offset] for v in f.verts])
        sub.free()

    static_objs.append(create_mesh_object("TURNTABLE_BRASS_TICKS", bm_ticks, mats["brass"], parent=plinth))

    anchors.append(create_empty(
        "ANCHOR_TURNTABLE",
        location=(tx, ty, desk_h + plinth_h + 0.003),
    ))
    return static_objs, anchors


def build_zone_c_briefing_wall(
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build Zone C: Archive Cream enamel & walnut-framed briefing wall (2.6m wide, ~1.25m behind desk)."""
    static_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    wall_y = 1.54  # ~1.0m behind desk back edge (0.55) / 1.54m behind desk center
    wall_z = 1.72
    board_w, board_h = 2.60, 1.44
    frame_t = 0.055
    frame_d = 0.055

    # Archive Cream backing board
    static_objs.append(create_mesh_object(
        "BRIEFING_WALL_BACKING",
        bmesh_beveled_box((board_w - frame_t * 1.4, 0.025, board_h - frame_t * 1.4),
                          center=(0.0, wall_y + 0.005, wall_z), bevel=0.002, segments=1),
        mats["cream"],
        smooth=False,
    ))

    # Walnut frame bars
    frame_bars = [
        ("WALL_FRAME_TOP", (board_w, frame_d, frame_t), (0.0, wall_y, wall_z + (board_h - frame_t) * 0.5)),
        ("WALL_FRAME_BOT", (board_w + 0.04, frame_d + 0.035, frame_t + 0.01), (0.0, wall_y - 0.012, wall_z - (board_h - frame_t) * 0.5)),
        ("WALL_FRAME_LEFT", (frame_t, frame_d, board_h - 2 * frame_t), (-(board_w - frame_t) * 0.5, wall_y, wall_z)),
        ("WALL_FRAME_RIGHT", (frame_t, frame_d, board_h - 2 * frame_t), ((board_w - frame_t) * 0.5, wall_y, wall_z)),
    ]
    for fname, fsize, fpos in frame_bars:
        static_objs.append(create_mesh_object(
            fname,
            bmesh_beveled_box(fsize, center=fpos, bevel=0.0025, segments=2),
            mats["walnut"],
        ))

    # 4 brushed brass corner bracket plates
    bm_corners = bmesh.new()
    for cx in (-1.0, 1.0):
        for cz in (-1.0, 1.0):
            px = cx * (board_w * 0.5 - 0.032)
            pz = wall_z + cz * (board_h * 0.5 - 0.032)
            sub = bmesh_beveled_box((0.068, 0.012, 0.068), center=(px, wall_y - frame_d * 0.5 - 0.004, pz), bevel=0.0018, segments=1)
            offset = len(bm_corners.verts)
            for v in sub.verts:
                bm_corners.verts.new(v.co)
            bm_corners.verts.ensure_lookup_table()
            for f in sub.faces:
                bm_corners.faces.new([bm_corners.verts[v.index + offset] for v in f.verts])
            sub.free()
    static_objs.append(create_mesh_object("WALL_BRASS_CORNERS", bm_corners, mats["brass"]))

    # Planar UV target mesh MESH_WALL_CANVAS (faces -Y toward camera)
    canvas_w = board_w - frame_t * 2.0 - 0.02
    canvas_h = board_h - frame_t * 2.0 - 0.02
    wall_canvas = create_planar_uv_quad(
        "MESH_WALL_CANVAS",
        canvas_w,
        canvas_h,
        mats["wall_canvas"],
        location=(0.0, wall_y - 0.012, wall_z),
        rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    static_objs.append(wall_canvas)

    anchors.append(create_empty(
        "ANCHOR_WALL",
        location=(0.0, wall_y - 0.013, wall_z),
        rotation=(math.pi * 0.5, 0.0, 0.0),
    ))
    return static_objs, anchors


def build_zone_d_crt_and_tray(
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build Zone D: Right-corner vintage matte-slate CRT (4:3 MESH_CRT_SCREEN) and brass specimen tray."""
    static_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    desk_h = 0.76
    crt_x, crt_y = 0.88, 0.24
    crt_yaw = -0.52  # angled inward toward center / front camera

    crt_base = create_mesh_object(
        "CRT_SWIVEL_BASE",
        bmesh_beveled_cylinder(0.14, 0.026, center=(0.0, 0.0, 0.013), segs=28, bevel=0.002, radius_top=0.12),
        mats["slate"],
        location=(crt_x, crt_y, desk_h),
        rotation=(0.0, 0.0, crt_yaw),
    )
    static_objs.append(crt_base)

    # Main monitor housing (matte slate)
    body_z = 0.185
    static_objs.append(create_mesh_object(
        "CRT_CHASSIS_FRONT",
        bmesh_beveled_box((0.38, 0.24, 0.32), center=(0.0, -0.02, body_z), bevel=0.003, segments=2),
        mats["slate"],
        parent=crt_base,
    ))
    static_objs.append(create_mesh_object(
        "CRT_CHASSIS_REAR",
        bmesh_beveled_box((0.28, 0.18, 0.24), center=(0.0, 0.16, body_z - 0.01), bevel=0.003, segments=2),
        mats["charcoal"],
        parent=crt_base,
    ))

    # Recessed front bezel frame around 4:3 screen (0.28m x 0.21m)
    scr_w, scr_h = 0.28, 0.21  # exact 4:3
    scr_z = body_z + 0.022
    scr_y = -0.141
    scr_tilt = 0.08  # slight ergonomic upward tilt

    # Bezel border strips
    bz = 0.024
    for bname, bsize, bpos in [
        ("CRT_BEZEL_T", (scr_w + 2 * bz, 0.024, bz), (0.0, scr_y, scr_z + (scr_h + bz) * 0.5)),
        ("CRT_BEZEL_B", (scr_w + 2 * bz, 0.024, bz), (0.0, scr_y, scr_z - (scr_h + bz) * 0.5)),
        ("CRT_BEZEL_L", (bz, 0.024, scr_h), (-(scr_w + bz) * 0.5, scr_y, scr_z)),
        ("CRT_BEZEL_R", (bz, 0.024, scr_h), ((scr_w + bz) * 0.5, scr_y, scr_z)),
    ]:
        static_objs.append(create_mesh_object(
            bname,
            bmesh_beveled_box(bsize, center=bpos, bevel=0.002, segments=2),
            mats["charcoal"],
            parent=crt_base,
        ))

    # Brass control strip + 2 rotary knobs below CRT screen
    static_objs.append(create_mesh_object(
        "CRT_CONTROL_PLATE",
        bmesh_beveled_box((0.32, 0.012, 0.032), center=(0.0, scr_y - 0.004, body_z - 0.125), bevel=0.0018, segments=1),
        mats["teal"],
        parent=crt_base,
    ))
    for kx in (0.075, 0.12):
        static_objs.append(create_mesh_object(
            f"CRT_DIAL_{int(kx * 1000)}",
            bmesh_beveled_cylinder(0.012, 0.018, bevel=0.0015, segs=16),
            mats["brass"],
            location=(kx, scr_y - 0.014, body_z - 0.125),
            rotation=(math.pi * 0.5, 0.0, 0.0),
            parent=crt_base,
        ))

    # Planar UV 4:3 CRT screen (faces -Y in local CRT space)
    crt_screen = create_planar_uv_quad(
        "MESH_CRT_SCREEN",
        scr_w,
        scr_h,
        mats["crt_screen"],
        location=(0.0, scr_y + 0.004, scr_z),
        rotation=(math.pi * 0.5 - scr_tilt, 0.0, 0.0),
        parent=crt_base,
    )
    static_objs.append(crt_screen)

    bpy.context.view_layer.update()
    anchors.append(create_empty(
        "ANCHOR_CRT",
        location=tuple(crt_screen.matrix_world.translation),
        rotation=tuple(crt_screen.matrix_world.to_euler("XYZ")),
    ))

    # Brass-rimmed Manila Specimen Tray front-right (X=+0.86, Y=-0.28)
    tray_x, tray_y = 0.86, -0.28
    tray_yaw = -0.22
    tray_w, tray_d = 0.30, 0.22

    tray_base = create_mesh_object(
        "SPECIMEN_TRAY_BASE",
        bmesh_beveled_box((tray_w, tray_d, 0.012), center=(0.0, 0.0, 0.006), bevel=0.002, segments=2),
        mats["walnut"],
        location=(tray_x, tray_y, desk_h),
        rotation=(0.0, 0.0, tray_yaw),
    )
    static_objs.append(tray_base)

    # Manila Archive Cream specimen card liner inside tray
    static_objs.append(create_mesh_object(
        "SPECIMEN_TRAY_MANILA",
        bmesh_beveled_box((tray_w - 0.024, tray_d - 0.024, 0.003), center=(0.0, 0.0, 0.0135), bevel=0.001, segments=1),
        mats["cream"],
        parent=tray_base,
    ))

    # Brushed brass rim rails
    rim_t, rim_h = 0.010, 0.020
    for rname, rsize, rpos in [
        ("TRAY_RIM_F", (tray_w + rim_t, rim_t, rim_h), (0.0, -tray_d * 0.5, 0.010)),
        ("TRAY_RIM_B", (tray_w + rim_t, rim_t, rim_h), (0.0, tray_d * 0.5, 0.010)),
        ("TRAY_RIM_L", (rim_t, tray_d - rim_t, rim_h), (-tray_w * 0.5, 0.0, 0.010)),
        ("TRAY_RIM_R", (rim_t, tray_d - rim_t, rim_h), (tray_w * 0.5, 0.0, 0.010)),
    ]:
        static_objs.append(create_mesh_object(
            rname,
            bmesh_beveled_box(rsize, center=rpos, bevel=0.0018, segments=2),
            mats["brass"],
            parent=tray_base,
        ))

    anchors.append(create_empty(
        "ANCHOR_SPECIMEN_TAG",
        location=(tray_x, tray_y, desk_h + 0.016),
        rotation=(0.0, 0.0, tray_yaw),
    ))

    return static_objs, anchors


def bmesh_append(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    """Copy all vertices and faces from `src` into `dst` and free `src`."""
    bmesh.ops.recalc_face_normals(src, faces=src.faces)
    offset = len(dst.verts)
    for v in src.verts:
        dst.verts.new(v.co)
    dst.verts.ensure_lookup_table()
    for f in src.faces:
        dst.faces.new([dst.verts[v.index + offset] for v in f.verts])
    src.free()


def bmesh_loft_stations(
    stations: list[tuple[Vector, Vector, Vector, float, float, float]],
    segs: int = 12,
    *,
    cap_start: bool = True,
    cap_end: bool = True,
) -> bmesh.types.BMesh:
    """Loft a watertight sculpted form across stations of (center, right_axis, up_axis, rx, rz, diamond_exp)."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for center, r_ax, u_ax, rx, rz, exp in stations:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            sx = math.copysign(abs(ca) ** exp, ca) * rx
            sz = math.copysign(abs(sa) ** exp, sa) * rz
            ring.append(bm.verts.new(center + r_ax * sx + u_ax * sz))
        rings.append(ring)

    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))

    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])
    return bm


def _catmull_point(pts: list[Vector], t: float) -> Vector:
    """Evaluate a piecewise cubic Catmull-Rom point along `pts` for t in [0, 1]."""
    n = len(pts) - 1
    u = max(0.0, min(1.0, t)) * n
    i = min(n - 1, int(u))
    lt = u - i
    p0 = pts[max(0, i - 1)]
    p1 = pts[i]
    p2 = pts[min(n, i + 1)]
    p3 = pts[min(n, i + 2)]
    lt2 = lt * lt
    lt3 = lt2 * lt
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * lt
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * lt2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * lt3
    )


def build_rig_pterodactyl(
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Object]]:
    """Build museum-grade sculpted mid-century brushed-brass Pterodactyl figurine (~2.4k tris) with PTERO_HEAD_PIVOT."""
    static_objs: list[bpy.types.Object] = []
    dynamic_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    desk_h = 0.76
    px, py = 0.49, 0.08
    # Orient RIG_PTERODACTYL at -38 deg so its torso faces forward-left across lighttable,
    # and PTERO_HEAD_PIVOT's local Z (= Three.js local Y) rotates horizontally toward the front camera.
    rig_root = create_empty("RIG_PTERODACTYL", location=(px, py, desk_h), rotation=(0.0, 0.0, -0.66))
    anchors.append(rig_root)

    # Dark walnut stepped pedestal (excluded from UVMap_Lightmap as child of RIG_PTERODACTYL)
    ped_h = 0.036
    dynamic_objs.append(create_mesh_object(
        "PTERO_PEDESTAL",
        bmesh_beveled_box((0.115, 0.090, ped_h), center=(0.0, 0.0, ped_h * 0.5), bevel=0.0025, segments=2),
        mats["walnut"],
        parent=rig_root,
        include_lightmap_uv=False,
    ))
    dynamic_objs.append(create_mesh_object(
        "PTERO_PEDESTAL_PLATE",
        bmesh_beveled_box((0.096, 0.072, 0.005), center=(0.0, 0.0, ped_h + 0.0025), bevel=0.0015, segments=1),
        mats["brass"],
        parent=rig_root,
        include_lightmap_uv=False,
    ))
    dynamic_objs.append(create_mesh_object(
        "PTERO_STAND_ROD",
        bmesh_beveled_cylinder(0.0055, 0.095, center=(0.0, 0.008, ped_h + 0.048), segs=16, bevel=0.0015),
        mats["brass"],
        parent=rig_root,
        include_lightmap_uv=False,
    ))

    # --- PTERO_BODY (~1,500-2,000 tris): Sculpted aerodynamic fuselage + neck socket + swept wings ---
    bm_body = bmesh.new()

    # 1. Streamlined fuselage loft (12 stations x 14 segs, diamond-superellipse keel & spine)
    x_ax = Vector((1.0, 0.0, 0.0))
    z_ax = Vector((0.0, 0.0, 1.0))
    torso_spec = [
        ((0.0, -0.056, 0.171), 0.003, 0.004, 1.15),
        ((0.0, -0.049, 0.168), 0.015, 0.013, 1.15),
        ((0.0, -0.038, 0.164), 0.025, 0.021, 1.18),
        ((0.0, -0.024, 0.159), 0.030, 0.027, 1.22),  # deep chest keel
        ((0.0, -0.008, 0.154), 0.028, 0.026, 1.20),
        ((0.0, 0.008, 0.148), 0.023, 0.022, 1.18),
        ((0.0, 0.025, 0.141), 0.017, 0.017, 1.15),
        ((0.0, 0.044, 0.132), 0.012, 0.013, 1.15),
        ((0.0, 0.062, 0.122), 0.008, 0.010, 1.20),
        ((0.0, 0.078, 0.112), 0.005, 0.008, 1.25),
        ((0.0, 0.092, 0.104), 0.0025, 0.005, 1.25),
    ]
    torso_stations = [
        (Vector(c), x_ax, (Vector((0.0, 0.32, 1.0))).normalized(), rx, rz, exp)
        for c, rx, rz, exp in torso_spec
    ]
    bm_torso = bmesh_loft_stations(torso_stations, segs=14)
    bmesh_append(bm_body, bm_torso)

    # Sculpted neck collar socket at (0, -0.032, 0.188)
    collar_profile = [
        (0.017, 0.172),
        (0.019, 0.177),
        (0.016, 0.184),
        (0.014, 0.189),
        (0.010, 0.190),
    ]
    bm_collar = bmesh_lathe(collar_profile, segs=18)
    bmesh.ops.translate(bm_collar, vec=(0.0, -0.032, 0.0), verts=bm_collar.verts)
    bmesh_append(bm_body, bm_collar)

    # 2. Swept-back sculpted bat/pterosaur wings (left & right mirror-symmetric)
    for sign in (-1.0, 1.0):
        spar_ctrl = [
            Vector((sign * 0.018, -0.018, 0.170)),  # shoulder
            Vector((sign * 0.048, -0.002, 0.214)),  # muscular elbow rise
            Vector((sign * 0.090, 0.008, 0.264)),   # high wrist knuckle apex
            Vector((sign * 0.138, 0.042, 0.242)),   # mid outer finger arch
            Vector((sign * 0.186, 0.095, 0.204)),   # swept outer wingtip
        ]
        # Leading-edge tapered airfoil spar (15 stations x 10 segs)
        spar_stations = []
        n_span = 14
        for i in range(n_span + 1):
            t = i / n_span
            p = _catmull_point(spar_ctrl, t)
            p_next = _catmull_point(spar_ctrl, min(1.0, t + 0.02))
            p_prev = _catmull_point(spar_ctrl, max(0.0, t - 0.02))
            tang = (p_next - p_prev).normalized()
            up_v = Vector((0.0, -0.25, 1.0)).normalized()
            chord_ax = tang.cross(up_v).normalized()
            up_n = chord_ax.cross(tang).normalized()
            rad_c = 0.0085 * (1.0 - 0.72 * t) + (0.003 if abs(t - 0.45) < 0.12 else 0.0)
            rad_t = 0.0065 * (1.0 - 0.72 * t) + (0.002 if abs(t - 0.45) < 0.12 else 0.0)
            spar_stations.append((p, chord_ax, up_n, rad_c, rad_t, 1.15))
        bmesh_append(bm_body, bmesh_loft_stations(spar_stations, segs=10))

        # Wrist forward thumb-claw spur (swept sculptural horn at wrist apex)
        claw_ctrl = [
            Vector((sign * 0.088, 0.006, 0.262)),
            Vector((sign * 0.092, -0.008, 0.273)),
            Vector((sign * 0.095, -0.024, 0.279)),
        ]
        claw_stations = []
        for i in range(6):
            t = i / 5.0
            p = _catmull_point(claw_ctrl, t)
            r = 0.0052 * (1.0 - 0.78 * t)
            claw_stations.append((p, Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)), r * 0.8, r, 1.2))
        bmesh_append(bm_body, bmesh_loft_stations(claw_stations, segs=8))

        # Sculpted cambered wing membrane with 3 scalloped trailing phalangeal ribs
        n_u = 14
        n_v = 4
        top_grid: list[list[bmesh.types.BMVert]] = []
        bot_grid: list[list[bmesh.types.BMVert]] = []
        bm_mem = bmesh.new()

        for iu in range(n_u + 1):
            u = iu / n_u
            lead = _catmull_point(spar_ctrl, u)
            # Trailing edge contour with 3 pronounced scalloped phalangeal tips
            base_trail_x = sign * (0.020 + 0.164 * (u ** 0.94))
            base_trail_y = 0.036 + 0.056 * (u ** 1.1) + 0.016 * math.sin(u * math.pi)
            base_trail_z = 0.140 + 0.064 * (u ** 0.9) - 0.014 * math.sin(u * math.pi)
            # Scalloped trailing edge cusp lobes
            scallop = 0.010 * abs(math.sin(u * math.pi * 2.5))
            trail = Vector((base_trail_x - sign * 0.004 * scallop, base_trail_y + scallop, base_trail_z - 0.006 * scallop))

            # Raised phalangeal rib relief along spanwise ribs (u near 0.28, 0.58, 0.90)
            rib_bump = max(
                math.exp(-((u - 0.28) / 0.055) ** 2),
                math.exp(-((u - 0.58) / 0.055) ** 2),
                math.exp(-((u - 0.88) / 0.06) ** 2),
            )

            t_row, b_row = [], []
            for iv in range(n_v + 1):
                v = iv / n_v
                # Cambered arch upward between leading spar and trailing edge
                camber = 0.011 * math.sin(v * math.pi) * (1.0 - 0.4 * u)
                pos = lead.lerp(trail, v) + Vector((0.0, 0.0, camber))
                half_thick = (0.0038 * (1.0 - 0.65 * v) + 0.0018 * rib_bump * math.sin(v * math.pi)) * (1.0 - 0.35 * u)
                half_thick = max(0.0009, half_thick)
                t_row.append(bm_mem.verts.new(pos + Vector((0.0, 0.0, half_thick))))
                b_row.append(bm_mem.verts.new(pos - Vector((0.0, 0.0, half_thick))))
            top_grid.append(t_row)
            bot_grid.append(b_row)

        for iu in range(n_u):
            for iv in range(n_v):
                bm_mem.faces.new((top_grid[iu][iv], top_grid[iu + 1][iv], top_grid[iu + 1][iv + 1], top_grid[iu][iv + 1]))
                bm_mem.faces.new((bot_grid[iu][iv], bot_grid[iu][iv + 1], bot_grid[iu + 1][iv + 1], bot_grid[iu + 1][iv]))
            # Leading & trailing thickness closure
            bm_mem.faces.new((top_grid[iu][0], bot_grid[iu][0], bot_grid[iu + 1][0], top_grid[iu + 1][0]))
            bm_mem.faces.new((top_grid[iu][-1], top_grid[iu + 1][-1], bot_grid[iu + 1][-1], bot_grid[iu][-1]))
        # Root & outer wingtip closure
        for iv in range(n_v):
            bm_mem.faces.new((top_grid[0][iv], top_grid[0][iv + 1], bot_grid[0][iv + 1], bot_grid[0][iv]))
            bm_mem.faces.new((top_grid[-1][iv], bot_grid[-1][iv], bot_grid[-1][iv + 1], top_grid[-1][iv + 1]))

        bmesh_append(bm_body, bm_mem)

    ptero_body = create_mesh_object(
        "PTERO_BODY",
        bm_body,
        mats["brass"],
        parent=rig_root,
        smooth=True,
        smooth_angle=32.0,
        include_lightmap_uv=False,
    )
    dynamic_objs.append(ptero_body)

    # PTERO_HEAD_PIVOT at neck joint (local Z points straight world-up -> Three.js local Y up)
    head_pivot = create_empty(
        "PTERO_HEAD_PIVOT",
        location=(0.0, -0.032, 0.188),
        rotation=(0.0, 0.0, 0.0),
        parent=rig_root,
        display_size=0.05,
    )
    anchors.append(head_pivot)

    # --- PTERO_HEAD (~700-1,000 tris): Smooth S-curved neck + sculpted orbital skull + razor beak + swept crest ---
    bm_head = bmesh.new()

    # 1. Smooth S-curved neck (10 stations x 14 segs)
    neck_ctrl = [
        Vector((0.0, 0.0, -0.012)),
        Vector((0.0, -0.005, 0.006)),
        Vector((0.0, -0.009, 0.025)),
        Vector((0.0, -0.006, 0.043)),
    ]
    neck_stations = []
    for i in range(10):
        t = i / 9.0
        p = _catmull_point(neck_ctrl, t)
        rx = 0.0135 * (1.0 - 0.18 * t)
        rz = 0.0155 * (1.0 - 0.10 * t)
        neck_stations.append((p, Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), rx, rz, 1.10))
    bmesh_append(bm_head, bmesh_loft_stations(neck_stations, segs=14))

    # 2. Sculpted skull + cheek/brow planes tapering forward into sharp aerodynamic beak
    head_spec = [
        ((0.0, 0.014, 0.046), 0.006, 0.009, 1.15),   # occipital rear
        ((0.0, 0.002, 0.045), 0.014, 0.015, 1.15),   # rear cranium
        ((0.0, -0.012, 0.044), 0.015, 0.016, 1.22),  # cheekbones / orbital plane
        ((0.0, -0.025, 0.042), 0.011, 0.013, 1.28),  # brow taper
        ((0.0, -0.044, 0.040), 0.0075, 0.0095, 1.32),
        ((0.0, -0.068, 0.039), 0.0052, 0.0072, 1.35),
        ((0.0, -0.094, 0.038), 0.0034, 0.0048, 1.35),
        ((0.0, -0.116, 0.037), 0.0018, 0.0028, 1.35),
        ((0.0, -0.130, 0.0365), 0.0005, 0.0009, 1.35),  # razor beak tip
    ]
    skull_stations = [
        (Vector(c), Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)), rx, rz, exp)
        for c, rx, rz, exp in head_spec
    ]
    bmesh_append(bm_head, bmesh_loft_stations(skull_stations, segs=14))

    # Crisp lower mandible keel ridge (underneath beak for sculpted jaw seam)
    jaw_spec = [
        ((0.0, -0.010, 0.027), 0.0095, 0.0045, 1.15),
        ((0.0, -0.032, 0.030), 0.0068, 0.0042, 1.20),
        ((0.0, -0.062, 0.032), 0.0044, 0.0032, 1.25),
        ((0.0, -0.092, 0.034), 0.0026, 0.0022, 1.25),
        ((0.0, -0.118, 0.0355), 0.0012, 0.0012, 1.25),
    ]
    jaw_stations = [
        (Vector(c), Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)), rx, rz, exp)
        for c, rx, rz, exp in jaw_spec
    ]
    bmesh_append(bm_head, bmesh_loft_stations(jaw_stations, segs=10))

    # 3. Swept-back Pteranodon cranial crest (thin airfoil blade with sharp spine)
    crest_ctrl = [
        Vector((0.0, -0.022, 0.052)),  # forehead root
        Vector((0.0, 0.006, 0.064)),   # crown arch
        Vector((0.0, 0.044, 0.082)),   # mid swept blade
        Vector((0.0, 0.084, 0.102)),   # taper
        Vector((0.0, 0.114, 0.118)),   # sharp crest apex
    ]
    crest_stations = []
    for i in range(11):
        t = i / 10.0
        p = _catmull_point(crest_ctrl, t)
        rx = 0.0072 * (1.0 - 0.88 * (t ** 0.85))
        rz = 0.0155 * (1.0 - 0.85 * (t ** 1.15))
        crest_stations.append((p, Vector((1.0, 0.0, 0.0)), Vector((0.0, -0.45, 0.90)).normalized(), max(0.0007, rx), max(0.0012, rz), 1.35))
    bmesh_append(bm_head, bmesh_loft_stations(crest_stations, segs=10))

    ptero_head = create_mesh_object(
        "PTERO_HEAD",
        bm_head,
        mats["brass"],
        parent=head_pivot,
        smooth=True,
        smooth_angle=32.0,
        include_lightmap_uv=False,
    )
    dynamic_objs.append(ptero_head)

    return static_objs, dynamic_objs, anchors


def build_rig_stamp(
    mats: dict[str, bpy.types.Material],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Object]]:
    """Build Stamp rig (turned walnut handle + brass collar + crimson rubber) + ink pad & rest/impact anchors."""
    static_objs: list[bpy.types.Object] = []
    dynamic_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    desk_h = 0.76
    pad_x, pad_y = 0.52, -0.32
    pad_yaw = 0.14

    # Ink pad base (Matte Slate metal tray + Stamp Crimson felt pad)
    pad_case = create_mesh_object(
        "STAMP_INK_PAD_CASE",
        bmesh_beveled_box((0.118, 0.076, 0.014), center=(0.0, 0.0, 0.007), bevel=0.002, segments=2),
        mats["slate"],
        location=(pad_x, pad_y, desk_h),
        rotation=(0.0, 0.0, pad_yaw),
    )
    static_objs.append(pad_case)
    static_objs.append(create_mesh_object(
        "STAMP_INK_PAD_FELT",
        bmesh_beveled_box((0.102, 0.060, 0.005), center=(0.0, 0.0, 0.0155), bevel=0.0015, segments=1),
        mats["crimson"],
        parent=pad_case,
    ))

    rest_z = desk_h + 0.018
    anchor_rest = create_empty(
        "ANCHOR_STAMP_REST",
        location=(pad_x, pad_y, rest_z),
        rotation=(0.0, 0.0, pad_yaw),
    )
    anchors.append(anchor_rest)

    anchor_impact = create_empty(
        "ANCHOR_STAMP_IMPACT",
        location=(0.15, -0.10, desk_h),
        rotation=(0.0, 0.0, -0.08),
    )
    anchors.append(anchor_impact)

    rig_stamp = create_empty(
        "RIG_STAMP",
        location=(pad_x, pad_y, rest_z),
        rotation=(0.0, 0.0, pad_yaw),
    )
    anchors.append(rig_stamp)

    stamp_root = create_empty(
        "STAMP_ROOT",
        location=(0.0, 0.0, 0.0),
        rotation=(0.0, 0.0, 0.0),
        parent=rig_stamp,
    )
    anchors.append(stamp_root)

    # Crimson rubber die (origin Z=0 at bottom face so rest/impact placement is flush!)
    dynamic_objs.append(create_mesh_object(
        "STAMP_RUBBER_DIE",
        bmesh_beveled_box((0.082, 0.044, 0.009), center=(0.0, 0.0, 0.0045), bevel=0.0016, segments=1),
        mats["crimson"],
        parent=stamp_root,
        include_lightmap_uv=False,
    ))
    # Brass mounting block + turned brass collar
    dynamic_objs.append(create_mesh_object(
        "STAMP_BRASS_PLATE",
        bmesh_beveled_box((0.086, 0.048, 0.007), center=(0.0, 0.0, 0.0125), bevel=0.0018, segments=2),
        mats["brass"],
        parent=stamp_root,
        include_lightmap_uv=False,
    ))
    collar_profile = [
        (0.021, 0.016),
        (0.021, 0.022),
        (0.015, 0.027),
        (0.017, 0.032),
        (0.013, 0.036),
        (0.001, 0.036),
    ]
    dynamic_objs.append(create_mesh_object(
        "STAMP_BRASS_COLLAR",
        bmesh_lathe(collar_profile, segs=24),
        mats["brass"],
        parent=stamp_root,
        include_lightmap_uv=False,
    ))
    # Turned walnut ergonomic handle + brass finial
    handle_profile = [
        (0.012, 0.035),
        (0.011, 0.052),
        (0.015, 0.072),
        (0.024, 0.098),
        (0.025, 0.114),
        (0.018, 0.128),
        (0.008, 0.134),
        (0.001, 0.135),
    ]
    dynamic_objs.append(create_mesh_object(
        "STAMP_WALNUT_HANDLE",
        bmesh_lathe(handle_profile, segs=24),
        mats["walnut"],
        parent=stamp_root,
        include_lightmap_uv=False,
    ))
    dynamic_objs.append(create_mesh_object(
        "STAMP_BRASS_FINIAL",
        bmesh_beveled_cylinder(0.008, 0.006, center=(0.0, 0.0, 0.136), segs=16, bevel=0.0015, radius_top=0.004),
        mats["brass"],
        parent=stamp_root,
        include_lightmap_uv=False,
    ))

    return static_objs, dynamic_objs, anchors


def setup_lighting_and_camera(scene: bpy.types.Scene) -> None:
    """Configure Mid-Century Dark Investigative Study lighting and vertical 9:16 camera."""
    world = bpy.data.worlds.new("AloofDeskWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.018, 0.022, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.28

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.1

    def aim_at(obj: bpy.types.Object, target: tuple[float, float, float]) -> None:
        direction = Vector(target) - obj.location
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # 1. Warm Tungsten Banker's Lamp Practical (Spot + local Bulb Point)
    spot_data = bpy.data.lights.new("Light_Banker_Spot", type="SPOT")
    spot_data.energy = 110.0
    spot_data.color = (1.0, 0.62, 0.28)
    spot_data.spot_size = math.radians(102.0)
    spot_data.spot_blend = 0.65
    spot_data.shadow_soft_size = 0.06
    spot_obj = bpy.data.objects.new("Light_Banker_Spot", spot_data)
    spot_obj.location = (-0.75, 0.22, 1.13)
    aim_at(spot_obj, (-0.18, -0.08, 0.76))
    scene.collection.objects.link(spot_obj)

    bulb_pt = bpy.data.lights.new("Light_Banker_Bulb", type="POINT")
    bulb_pt.energy = 16.0
    bulb_pt.color = (1.0, 0.66, 0.34)
    bulb_pt.shadow_soft_size = 0.04
    bulb_obj = bpy.data.objects.new("Light_Banker_Bulb", bulb_pt)
    bulb_obj.location = (-0.75, 0.22, 1.11)
    scene.collection.objects.link(bulb_obj)

    # 2. Soft Cool-Slate Overhead Key
    key_data = bpy.data.lights.new("Light_Overhead_Key", type="AREA")
    key_data.energy = 165.0
    key_data.color = (0.54, 0.68, 0.84)
    key_data.shape = "RECTANGLE"
    key_data.size = 2.0
    key_data.size_y = 1.2
    key_obj = bpy.data.objects.new("Light_Overhead_Key", key_data)
    key_obj.location = (0.15, -0.75, 2.72)
    aim_at(key_obj, (0.0, 0.45, 1.05))
    scene.collection.objects.link(key_obj)

    # 3. Subtle Rim Separation + Lighttable soft upward bounce
    rim_data = bpy.data.lights.new("Light_Rim_Separation", type="AREA")
    rim_data.energy = 68.0
    rim_data.color = (0.38, 0.62, 0.76)
    rim_data.shape = "RECTANGLE"
    rim_data.size = 1.45
    rim_data.size_y = 0.75
    rim_obj = bpy.data.objects.new("Light_Rim_Separation", rim_data)
    rim_obj.location = (1.85, 0.45, 2.25)
    aim_at(rim_obj, (0.20, -0.05, 0.85))
    scene.collection.objects.link(rim_obj)

    lt_glow = bpy.data.lights.new("Light_Lighttable_Bounce", type="AREA")
    lt_glow.energy = 14.0
    lt_glow.color = (0.98, 0.90, 0.76)
    lt_glow.shape = "RECTANGLE"
    lt_glow.size = 0.68
    lt_glow.size_y = 0.44
    lt_obj = bpy.data.objects.new("Light_Lighttable_Bounce", lt_glow)
    lt_obj.location = (0.0, -0.05, 0.77)
    lt_obj.rotation_euler = (math.pi, 0.0, 0.0)  # shine upward onto props
    scene.collection.objects.link(lt_obj)

    # Vertical 9:16 proof camera framing the entire 2.4m desk + wall + pterodactyl + lamp
    cam_data = bpy.data.cameras.new("ProofCamera")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_data.lens = 26.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("ProofCamera", cam_data)
    cam_obj.location = (0.0, -3.58, 1.76)
    aim_at(cam_obj, (0.0, 0.15, 0.98))
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    bpy.context.view_layer.update()


def configure_cycles_gpu(scene: bpy.types.Scene) -> str:
    """Select OPTIX (fallback CUDA, then CPU) on RTX 3050 for Cycles."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.refresh_devices()

    chosen = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpu_devices = [d for d in prefs.devices if d.type == backend]
            if gpu_devices:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                chosen = backend
                break
        except Exception:
            continue
    if chosen == "CPU":
        scene.cycles.device = "CPU"

    scene.cycles.use_denoising = True
    return chosen


def pack_lightmap_uvs(lightmap_objs: list[bpy.types.Object]) -> None:
    """Generate clean non-overlapping UVMap_Lightmap (channel 1) on static room surfaces only."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in lightmap_objs:
        obj.data.uv_layers.active_index = 1
        obj.data.uv_layers[1].active_render = True
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lightmap_objs[0]

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66.0),
        island_margin=0.014,
        scale_to_bounds=False,
    )
    bpy.ops.uv.pack_islands(margin=0.014)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Restore channel 0 as active render/default UVMap
    for obj in lightmap_objs:
        obj.data.uv_layers.active_index = 0
        obj.data.uv_layers[0].active_render = True
    bpy.context.view_layer.update()


def bake_cycles_lightmap(
    scene: bpy.types.Scene,
    lightmap_objs: list[bpy.types.Object],
    dynamic_objs: list[bpy.types.Object],
    materials: list[bpy.types.Material],
) -> float:
    """Bake 2048x2048 Cycles lighting-only DIFFUSE (128 samples) and denoise via Blender 5.2 Compositor to PNG."""
    t0 = time.perf_counter()

    # Delete any old .jpg lightmap if present
    for old_jpg in OUT_DIR.glob("*lightmap*.jpg"):
        old_jpg.unlink()

    # Hide animated rigs so movable props don't burn static shadows onto the desk or ink pad
    prev_hide = {o.name: o.hide_render for o in dynamic_objs}
    for o in dynamic_objs:
        o.hide_render = True

    # Temporarily clamp high-metallic values during irradiance bake so 16px margins never bleed black
    saved_metallic: dict[str, float] = {}
    for mat in materials:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            saved_metallic[mat.name] = bsdf.inputs["Metallic"].default_value
            if saved_metallic[mat.name] > 0.25:
                bsdf.inputs["Metallic"].default_value = 0.12

    size = 2048
    img_diff = bpy.data.images.new("aloof_desk_bake_diff", width=size, height=size, alpha=False, float_buffer=True)

    # Add temporary Image Texture bake target nodes to every material used on static lightmap objects
    bake_nodes: list[tuple[bpy.types.Material, bpy.types.Node]] = []
    for mat in materials:
        tex_node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex_node.name = "__LIGHTMAP_BAKE_TARGET__"
        tex_node.image = img_diff
        mat.node_tree.nodes.active = tex_node
        bake_nodes.append((mat, tex_node))

    # Activate UVMap_Lightmap (channel 1) on static room surfaces only
    bpy.ops.object.select_all(action="DESELECT")
    for obj in lightmap_objs:
        obj.data.uv_layers.active_index = 1
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lightmap_objs[0]

    scene.render.bake.margin = 16
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = False

    # Lighting-only DIFFUSE bake (Direct + Indirect, NO Color, 128 samples)
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True, margin=16)

    # Denoise via Blender 5.2 Compositor API under Standard View Transform -> lossless PNG
    prev_vt = scene.view_settings.view_transform
    prev_look = scene.view_settings.look
    prev_exp = scene.view_settings.exposure
    prev_comp_dev = scene.render.compositor_device

    tree = bpy.data.node_groups.new("BakeDenoise", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    img_node = tree.nodes.new("CompositorNodeImage")
    img_node.image = img_diff
    denoise_node = tree.nodes.new("CompositorNodeDenoise")
    out_node = tree.nodes.new("NodeGroupOutput")
    tree.links.new(img_node.outputs["Image"], denoise_node.inputs["Image"])
    tree.links.new(denoise_node.outputs["Image"], out_node.inputs["Image"])

    scene.render.compositor_device = "CPU"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.render.filepath = str(LIGHTMAP_PATH)
    bpy.ops.render.render(write_still=True)

    # Restore compositor, color management, temporary bake nodes, UV index, metallic & hidden states
    scene.compositing_node_group = None
    bpy.data.node_groups.remove(tree)
    scene.render.compositor_device = prev_comp_dev
    scene.view_settings.view_transform = prev_vt
    scene.view_settings.look = prev_look
    scene.view_settings.exposure = prev_exp

    for mat, tex_node in bake_nodes:
        mat.node_tree.nodes.remove(tex_node)
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf and mat.name in saved_metallic:
            bsdf.inputs["Metallic"].default_value = saved_metallic[mat.name]

    bpy.data.images.remove(img_diff)

    for obj in lightmap_objs:
        obj.data.uv_layers.active_index = 0
        obj.data.uv_layers[0].active_render = True
    for o in dynamic_objs:
        o.hide_render = prev_hide[o.name]

    bpy.context.view_layer.update()
    return time.perf_counter() - t0


def count_scene_triangles(scene: bpy.types.Scene) -> int:
    """Count total evaluated triangles across all mesh objects in the scene."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        eval_obj.to_mesh_clear()
    return total


def export_anchors_json(anchors: list[bpy.types.Object]) -> dict[str, Any]:
    """Export all Empty anchor transforms converted to Three.js +Y Up coordinates."""
    bpy.context.view_layer.update()
    data: dict[str, Any] = {}
    for emp in anchors:
        m_yup = BLENDER_TO_YUP @ emp.matrix_world @ YUP_TO_BLENDER
        loc, quat, scale = m_yup.decompose()
        eul = quat.to_euler("XYZ")
        data[emp.name] = {
            "position": [round(float(loc.x), 6), round(float(loc.y), 6), round(float(loc.z), 6)],
            "rotation": [round(float(eul.x), 6), round(float(eul.y), 6), round(float(eul.z), 6)],
            "quaternion": [round(float(quat.x), 6), round(float(quat.y), 6), round(float(quat.z), 6), round(float(quat.w), 6)],
            "scale": [round(float(scale.x), 6), round(float(scale.y), 6), round(float(scale.z), 6)],
            "parent": emp.parent.name if emp.parent else None,
        }
    ANCHORS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def verify_glb(glb_path: Path) -> dict[str, Any]:
    """Inspect exported GLB binary JSON chunk for node hierarchy and UV attributes."""
    raw = glb_path.read_bytes()
    jlen = struct.unpack("<I", raw[12:16])[0]
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    node_names = [n.get("name") for n in gltf.get("nodes", []) if n.get("name")]
    texcoord_counts = {}
    for m in gltf.get("meshes", []):
        attrs = m["primitives"][0]["attributes"]
        texcoord_counts[m.get("name", "?")] = [k for k in attrs if k.startswith("TEXCOORD")]
    return {
        "extensions_used": gltf.get("extensionsUsed", []),
        "node_count": len(node_names),
        "has_ptero_head_pivot": "PTERO_HEAD_PIVOT" in node_names,
        "has_stamp_root": "STAMP_ROOT" in node_names,
        "screen_uv_channels": {
            k: v for k, v in texcoord_counts.items()
            if k in ("MESH_LIGHTTABLE_SCREEN", "MESH_WALL_CANVAS", "MESH_CRT_SCREEN")
        },
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    mats = {
        "charcoal": make_pbr_material("Mat_PitchCharcoal", PALETTE["pitch_charcoal"], roughness=0.72),
        "walnut": make_pbr_material("Mat_DarkWalnut", PALETTE["dark_walnut"], roughness=0.42, coat_weight=0.15),
        "walnut_dark": make_pbr_material("Mat_DarkWalnutDeep", PALETTE["dark_walnut"], roughness=0.58),
        "slate": make_pbr_material("Mat_MatteSlate", PALETTE["matte_slate"], roughness=0.56),
        "cream": make_pbr_material("Mat_ArchiveCream", PALETTE["archive_cream"], roughness=0.68),
        "crimson": make_pbr_material("Mat_StampCrimson", PALETTE["stamp_crimson"], roughness=0.62),
        "teal": make_pbr_material("Mat_TacticalTeal", PALETTE["tactical_teal"], roughness=0.28, coat_weight=0.35),
        "brass": make_pbr_material("Mat_BrushedBrass", PALETTE["brushed_brass"], metallic=0.92, roughness=0.28),
        "bulb_glow": make_pbr_material("Mat_BankerBulbGlow", PALETTE["archive_cream"], roughness=0.25,
                                       emission_hex="#FFD7A3", emission_strength=6.5),
        "lighttable_screen": make_pbr_material("Mat_LighttableScreen", PALETTE["archive_cream"], roughness=0.32,
                                               emission_hex=PALETTE["archive_cream"], emission_strength=0.45),
        "wall_canvas": make_pbr_material("Mat_WallCanvas", PALETTE["archive_cream"], roughness=0.72),
        "crt_screen": make_pbr_material("Mat_CRTScreen", PALETTE["matte_slate"], roughness=0.22,
                                        emission_hex=PALETTE["tactical_teal"], emission_strength=0.25),
    }

    static_objs: list[bpy.types.Object] = []
    dynamic_objs: list[bpy.types.Object] = []
    anchors: list[bpy.types.Object] = []

    static_objs.extend(build_room_enclosure(mats))

    z_a_objs, z_a_anchors = build_zone_a_desk_and_lamp(mats)
    static_objs.extend(z_a_objs)
    anchors.extend(z_a_anchors)

    z_b_objs, z_b_anchors = build_zone_b_turntable(mats)
    static_objs.extend(z_b_objs)
    anchors.extend(z_b_anchors)

    z_c_objs, z_c_anchors = build_zone_c_briefing_wall(mats)
    static_objs.extend(z_c_objs)
    anchors.extend(z_c_anchors)

    z_d_objs, z_d_anchors = build_zone_d_crt_and_tray(mats)
    static_objs.extend(z_d_objs)
    anchors.extend(z_d_anchors)

    p_stat, p_dyn, p_anch = build_rig_pterodactyl(mats)
    static_objs.extend(p_stat)
    dynamic_objs.extend(p_dyn)
    anchors.extend(p_anch)

    s_stat, s_dyn, s_anch = build_rig_stamp(mats)
    static_objs.extend(s_stat)
    dynamic_objs.extend(s_dyn)
    anchors.extend(s_anch)

    setup_lighting_and_camera(scene)
    gpu_backend = configure_cycles_gpu(scene)

    tri_count = count_scene_triangles(scene)
    if tri_count >= 35000:
        raise RuntimeError(f"Triangle budget exceeded: {tri_count} >= 35000")

    lightmap_objs = [o for o in static_objs if "UVMap_Lightmap" in o.data.uv_layers]
    pack_lightmap_uvs(lightmap_objs)
    bake_time_s = bake_cycles_lightmap(scene, lightmap_objs, dynamic_objs, list(mats.values()))

    # Save .blend before glTF export
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Export .glb (+Y up, apply modifiers, meshopt compression disabled)
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_meshopt_compression_enable=False,
    )

    anchors_data = export_anchors_json(anchors)
    glb_check = verify_glb(GLB_PATH)

    # Render vertical 1080x1920 full-desk proof preview (Cycles 32 samples denoised)
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.filepath = str(PREVIEW_PATH)
    bpy.ops.render.render(write_still=True)

    # Render vertical 1080x1920 tight close-up of Brass Pterodactyl + Stamp + CRT corner
    cam_close_data = bpy.data.cameras.new("CloseupCamera")
    cam_close_data.sensor_fit = "VERTICAL"
    cam_close_data.sensor_height = 36.0
    cam_close_data.lens = 40.0
    cam_close_data.clip_start = 0.05
    cam_close_data.clip_end = 50.0
    cam_close = bpy.data.objects.new("CloseupCamera", cam_close_data)
    cam_close.location = (0.04, -1.14, 1.24)
    cam_dir = Vector((0.63, -0.05, 0.89)) - cam_close.location
    cam_close.rotation_euler = cam_dir.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_close)
    scene.camera = cam_close
    bpy.context.view_layer.update()

    scene.cycles.samples = 48
    scene.render.filepath = str(CLOSEUP_PATH)
    bpy.ops.render.render(write_still=True)

    optix_db = REPO_ROOT / "optix7cache.db"
    if optix_db.is_file():
        optix_db.unlink()

    glb_size_mb = GLB_PATH.stat().st_size / (1024.0 * 1024.0)
    report = {
        "gpu_backend": gpu_backend,
        "total_triangles": tri_count,
        "lightmap_mesh_count": len(lightmap_objs),
        "bake_time_s": round(bake_time_s, 2),
        "glb_size_mb": round(glb_size_mb, 3),
        "lightmap_exists": LIGHTMAP_PATH.is_file(),
        "blend_exists": BLEND_PATH.is_file(),
        "preview_exists": PREVIEW_PATH.is_file(),
        "closeup_exists": CLOSEUP_PATH.is_file(),
        "anchors_keys": list(anchors_data.keys()),
        "glb_check": glb_check,
    }
    print("PHASE2A_REPORT:", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
