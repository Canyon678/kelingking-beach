"""Read-only Stage 02 checks. Execute in the current scene via Blender Lab MCP."""
from pathlib import Path
import bpy
import numpy as np

scene = bpy.context.scene
directory = Path(bpy.path.abspath("//"))
assert scene.name.startswith("Kelingking | 02")
assert scene.camera.name == "CAM | Kelingking • locked"
assert not scene.camera.data.shift_x and not scene.camera.data.shift_y
assert scene.view_layers[0].material_override is None
assert scene.render.filepath.replace("\\", "/").startswith("//../Previews/Stage02/")
assert scene.frame_current == 1 and not scene.animation_data
assert len(scene.view_layers) == 6
assert [v.use for v in scene.view_layers] == [True, False, False, False, False, False]
assert scene.view_layers[0].use_pass_cryptomatte_object
assert all(v.use_pass_z for v in list(scene.view_layers)[:5])

# Preserve every original composition check, including the two fixed rock hits.
check = directory / "Stage01_Verify.py"
baseline = {}
exec(compile(check.read_text(encoding="utf-8-sig"), str(check), "exec"), baseline)
result = baseline["result"]


def floats(me, key):
    field = me.attributes[key]
    assert field.domain == "POINT" and field.data_type == "FLOAT"
    values = np.empty(len(me.vertices), dtype=np.float32)
    field.data.foreach_get("value", values)
    assert np.isfinite(values).all(), (me.name, key)
    return values


def bounded(me, key):
    field = floats(me, key)
    assert -.00001 <= field.min() < field.max() <= 1.00001, (me.name, key)
    return field


counts = {}
total_vertices = total_faces = anchors = crowns = ledges = 0
for ob in scene.objects:
    if ob.type != "MESH":
        continue
    me = ob.data
    group = ob.name.split()[0]
    counts[group] = counts.get(group, 0) + 1
    xyz = np.empty((len(me.vertices), 3), dtype=np.float32)
    me.vertices.foreach_get("co", xyz.ravel())
    assert np.isfinite(xyz).all() and len(me.polygons), ob.name
    total_vertices += len(me.vertices)
    total_faces += len(me.polygons)
    if group in {"Cape", "East", "Stack", "Ridge", "Far"}:
        assert "Karst" in me.color_attributes
        assert np.ptp(floats(me, "Limestone dip")) > 10
        for field in ("Seams", "Scrub cover", "Intertidal"):
            bounded(me, field)
    if group == "Ledge":
        assert ob["on_surface"] in scene.objects
        ledges += ob["outcrops"]
    if group in {"Thicket", "Twigs", "Shoots", "Scrub", "Heather"}:
        wind = bounded(me, "Wind flex")
        if group in {"Scrub", "Heather"}:
            assert ob["on_surface"] in scene.objects and wind.min() == 0
            crowns += ob.get("crowns", 0)
        if group in {"Twigs", "Shoots"}:
            assert ob["attached_to"] in scene.objects
            assert floats(me, "Parent twig").max() < 128
        if group == "Thicket":
            assert set(np.unique(floats(me, "Habit")).astype(int)) == set(range(5))
            pin = ob.vertex_groups["Root • pin"].index
            roots = [v.index for v in me.vertices
                     if any(g.group == pin and g.weight > .999 for g in v.groups)]
            assert roots and np.max(wind[roots]) < .0001 and wind.max() > .9
            anchors += len(roots)
    if group == "Ocean":
        for field in ("Lagoon", "Foam potential", "Break zone"):
            bounded(me, field)
        for field in ("Swash distance", "Rock distance"):
            distances = floats(me, field)
            assert 0 <= distances.min() < 1 and distances.max() > 80
        assert np.allclose(xyz[:, 2], floats(me, "Rest water level"))
    if group == "Beach":
        bounded(me, "Shore wash")
    if group == "Tide":
        assert ob.hide_render and ob.hide_viewport

assert counts["Thicket"] == counts["Twigs"] == counts["Shoots"] == 4
assert counts["Scrub"] == 6 and counts["Heather"] == 3
assert counts["Tide"] == 10 and counts["Ledge"] == 4
assert anchors > 0 and crowns > 0 and ledges > 0
for key in ("Thicket", "Twigs", "Shoots"):
    dx, dy = result["max_xy_px"][key]
    assert dx < 40 and dy < 16
for key in ("reference", "source_secondary"):
    assert Path(bpy.path.abspath(scene[key])).is_file(), scene[key]
result["stage02"] = dict(vertices=total_vertices, faces=total_faces, pins=anchors,
                         crowns=crowns, ledges=ledges, groups=counts)
