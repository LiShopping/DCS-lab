"""Validate the public planning scene from Blender background mode."""
from math import degrees
from pathlib import Path

import bpy
import numpy as np

here = Path(__file__).resolve().parent
current = Path(bpy.data.filepath).resolve()
assert current.parent == here
assert current.name == 'layout.blend'
root = here.parents[1] / 'blender'
data = bpy.data
assert not data.texts and not data.movieclips and not data.sounds
assert len(data.libraries) == 15
for lib in data.libraries:
    path = Path(bpy.path.abspath(lib.filepath)).resolve()
    assert lib.filepath.startswith('//') and path.is_relative_to(root) and path.is_file()
assert not any(obj.is_missing for obj in data.objects)
assert sum(bool(i.packed_file) for i in data.images) == 1
assert all(i.packed_file or not i.filepath for i in data.images)
assert all(path.startswith('//') for path in bpy.utils.blend_paths(absolute=False, packed=True))
print('PASS public dependencies and packed screen')

objects = {o['ID']: o for o in bpy.context.view_layer.objects if o.get('ID')}
assert {'E01', 'E02A', 'TS48', 'E03', 'E04', 'E05', 'E06', 'E09',
        'E11', 'E13', 'E15', 'WRAP', 'LOW', 'YR16', 'BENCH', 'P'} <= objects.keys()
assert not {'E14', 'E16', 'CART', 'E02'}.intersection(objects)
for prefix in ('E12', 'G100'):
    assert sum(k.split('_')[0] == prefix for k in objects) == 4
assert not {'E02B', 'HS_BASE', 'E10', 'TS2'}.intersection(objects)
assert all(not o.hide_render and o.visible_get() for o in objects.values())
for key, angle in [('E06', 90), ('E13', -90), ('E02A', 90), ('E05', 180), ('YR16', 180), ('TS48', -90), ('E01', 90), ('E04', 180)]:
    assert abs((degrees(objects[key].matrix_world.to_euler().z) - angle + 180) % 360 - 180) < .01
doors = [o for o in objects['E02A'].instance_collection.all_objects if 'DOOR_' in o.name and 'PIVOT' in o.name]
assert len(doors) == 2 and all(abs(o.rotation_euler.z) < 1e-5 for o in doors)
print('PASS equipment, heading and closed cabinet')

graph = bpy.context.evaluated_depsgraph_get()
entry, extents = [], {}
for item in graph.object_instances:
    obj = item.object
    if obj.type != 'MESH' or not obj.data.vertices:
        continue
    if obj.name.startswith('双门 · 透明扇芯'):
        entry.append(tuple(item.matrix_world.translation))
    owner = item.parent if item.is_instance else obj
    while owner.parent and not owner.get('ID'):
        owner = owner.parent
    key = owner.get('ID')
    if not key:
        continue
    mat = np.asarray(item.matrix_world)
    points = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get('co', points)
    pos = points.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]
    lo, hi = extents.get(key, (np.inf, -np.inf))
    extents[key] = np.minimum(lo, pos.min(0)), np.maximum(hi, pos.max(0))
assert len(entry) == 2 and all(abs(p[1]) < .001 for p in entry)
assert set(objects) == set(extents)
edge = extents['E06'][1][0]
assert all(high[0] <= edge + .0001 for low, high in extents.values())
assert extents['E06'][1][1] < extents['LOW'][0][1]
assert extents['LOW'][1][1] < extents['BENCH'][0][1]
assert extents['BENCH'][1][1] < extents['E02A'][0][1]
assert abs(extents['BENCH'][1][0] - extents['E02A'][1][0]) < .03
for key in ('E09', 'E11'):
    assert abs(extents[key][0][2] - extents['BENCH'][1][2]) < .001
assert all(bpy.context.scene.objects[k].type == 'CAMERA' for k in ('corner','top','west','south','yellow'))
assert '16' in bpy.context.scene.name
assert extents['TS48'][1][0] < extents['P'][0][0]
assert extents['P'][0][1] <= extents['TS48'][0][1] < extents['TS48'][1][1] <= extents['P'][1][1]
assert extents['E01'][1][1] < extents['YR_BASE'][0][1]
assert extents['YR16'][1][0] < extents['E04'][0][0] < extents['E05'][0][0]
assert extents['E05'][1][0] < extents['E02A'][0][0]
assert objects['YR16'].parent == objects['YR_BASE']
assert abs(extents['YR16'][0][2] - extents['YR_BASE'][1][2]) < .001
for key in ('TS48', 'E01', 'E04', 'E05', 'YR16', 'YR_BASE'):
    for other in extents:
        if other == key:
            continue
        a, b = extents[key], extents[other]
        assert min(np.minimum(a[1], b[1]) - np.maximum(a[0], b[0])) < .0001, (key, other)
print('PASS V16 equipment placement, support, camera set and relative order')
