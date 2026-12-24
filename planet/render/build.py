"""Blender building blocks: meshes, hair, tubes, materials and placed objects, all from numpy arrays.

Every object goes into a collection named after its layer; draw.py renders the layers one by one.
"""

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from shape import TAU, lin, unit


def B(p):
    """Our coordinates -> Blender's."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link(ob, layer):
    col = bpy.data.collections.get(layer) or bpy.data.collections.new(layer)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    col.objects.link(ob)
    return ob


def mesh(name, pts, faces, layer, mat, col=None, attrs=None, smooth=True):
    """pts in our axes, faces an (n,4) or (n,3) index array."""
    faces = np.asarray(faces, np.int32)
    k = faces.shape[1]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pts))
    me.vertices.foreach_set("co", B(pts).astype(np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    if col is not None:
        a = me.attributes.new("col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
    for n, val in (attrs or {}).items():
        a = me.attributes.new(n, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(val, np.float32))
    me.update(calc_edges=True)
    me.validate()
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), layer)


def grid_faces(nu, nv, wrap_u=False):
    """Quads for a (nv, nu) grid of points stored row by row."""
    i, j = np.meshgrid(np.arange(nu if wrap_u else nu - 1), np.arange(nv - 1))
    a = j * nu + i
    b = j * nu + (i + 1) % nu
    return np.stack([a, b, b + nu, a + nu], -1).reshape(-1, 4)


def hairs(name, pts, radius, layer, mat, col):
    """Strands: pts (n, k, 3), radius (k,) or (n, k), col (n, 3)."""
    n, k, _ = pts.shape
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([k] * n)
    cu.position_data.foreach_set("vector", B(pts).astype(np.float32).ravel())
    r = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.broadcast_to(radius, (n, k)).astype(np.float32).ravel())
    a = cu.attributes.new("col", "FLOAT_COLOR", "CURVE")
    a.data.foreach_set("color", np.c_[col, np.ones(n)].astype(np.float32).ravel())
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), layer)


def strands(rng, root, direction, length, bend, k=5):
    """Curved strands growing from root along direction and bending by the vector bend."""
    t = np.linspace(0, 1, k)[None, :, None]
    return root[:, None] + direction[:, None] * length[:, None, None] * t + bend[:, None] * length[:, None, None] * t**2


def tube(name, path, radii, layer, mat, seg=12, col=None, attrs=None):
    """A round tube along path (n,3) with a radius per point and a closed, rounded end."""
    p = np.asarray(path, float)
    r = np.broadcast_to(radii, len(p)).astype(float)
    t = unit(np.gradient(p, axis=0))
    up = np.array([0.0, 0.0, 1.0]) if abs(t[0][2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    N = []
    nn = unit(np.cross(t[0], up))
    for ti in t:
        nn = unit(nn - ti * (nn @ ti))
        N.append(nn)
    N = np.array(N)
    M = np.cross(t, N)
    a = np.arange(seg) / seg * TAU
    pts = (
        p[:, None] + (N[:, None] * np.cos(a)[None, :, None] + M[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]
    )
    ends = np.concatenate([np.repeat(p[:1, None], seg, 1), pts, np.repeat(p[-1:, None], seg, 1)])
    ob = mesh(
        name,
        ends.reshape(-1, 3),
        grid_faces(seg, len(ends), True),
        layer,
        mat,
        None if col is None else col(ends.reshape(-1, 3)),
        attrs,
    )
    return ob, N, M, t


def material(
    name,
    color=None,
    rough=0.6,
    attr=None,
    emit=0.0,
    emit_color=None,
    coat=0.0,
    metal=0.0,
    bump=0.0,
    bump_scale=60.0,
    emit_attr=None,
    sss=0.0,
    sheen=0.0,
):
    """A Principled material. attr: colour from a mesh or hair attribute; emit_attr: glow from one."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.06
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Scale"].default_value = 0.05
    src = None
    if attr:
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = attr
        src = at.outputs["Color"]
        nt.links.new(src, b.inputs["Base Color"])
    elif color is not None:
        b.inputs["Base Color"].default_value = (*lin(color), 1)
    if emit or emit_attr:
        b.inputs["Emission Strength"].default_value = emit
        if emit_color:
            b.inputs["Emission Color"].default_value = (*lin(emit_color), 1)
        elif src:
            nt.links.new(src, b.inputs["Emission Color"])
        elif color:
            b.inputs["Emission Color"].default_value = (*lin(color), 1)
        if emit_attr:
            ea = nt.nodes.new("ShaderNodeAttribute")
            ea.attribute_name = emit_attr
            mu = nt.nodes.new("ShaderNodeMath")
            mu.operation = "MULTIPLY"
            mu.inputs[1].default_value = emit
            nt.links.new(ea.outputs["Fac"], mu.inputs[0])
            nt.links.new(mu.outputs[0], b.inputs["Emission Strength"])
    if bump:
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = bump_scale
        no.inputs["Detail"].default_value = 6
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
        bu = nt.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value = bump
        bu.inputs["Distance"].default_value = 0.01
        nt.links.new(no.outputs["Fac"], bu.inputs["Height"])
        nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m


def rounded_cube(name, mat, bevel=0.16):
    """A unit cube with soft edges, as mesh data to be shared by many objects."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=4, profile=0.5, affect="EDGES")
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def place(name, data, pos, normal, scale, layer, up=(0, 1, 0)):
    """Object with its local z along normal and its local y as close to `up` as possible."""
    z = unit(np.asarray(normal, float))
    x = unit(np.cross(up, z))
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = B(x) * scale[0], B(y) * scale[1], B(z) * scale[2], B(pos)
    ob = bpy.data.objects.new(name, data)
    ob.matrix_world = Matrix(M.tolist())
    return link(ob, layer)
