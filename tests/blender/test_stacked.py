"""Whole-command stack tests with new fixtures, independent of production art."""

import json
import subprocess

import numpy as np
import pytest
from glb_writer import GlbWriter
from PIL import Image

from moskophoros import cli, stacked
from moskophoros.capture import blender

pytestmark = pytest.mark.blender


def recipe(tmp_path, **opts):
    conf = tmp_path / "recipe.yaml"
    settings = {
        "cell_m": [0.1] * 3,
        "clip": "static",
        "playback": {"frames": 1, "fps": 1, "loop": False},
        **opts,
    }
    conf.write_text(json.dumps({"version": 1, "stacked": settings}))
    return conf


def command(model, config, target, *opts):
    return cli.run(
        [
            "--capture-mode",
            "stacked",
            str(model),
            "--config",
            str(config),
            "--output-dir",
            str(target),
            *opts,
        ]
    )


def test_glb_repeat_and_replay(tmp_path):
    writer = GlbWriter()
    nodes = []
    for name in ("Copper", "Ash"):
        i = writer.material()
        writer.document["materials"][i]["name"] = name
        mesh = writer.mesh([(0, 0, 0), (0.55, 0, 0), (0, 0.46, 0)], material=i)
        nodes.append(writer.node(mesh=mesh))
    writer.scene(nodes)
    model = writer.write(tmp_path)
    dest = tmp_path / "output"
    config = recipe(tmp_path, atlas={"columns": 2})
    assert command(model, config, dest) == 0
    contents = {p.name: p.read_bytes() for p in dest.iterdir()}
    meta = json.loads(contents["manifest.json"])
    assert meta["schema"] == "moskophoros.stacked/0"
    assert meta["materials"] == ["Ash", "Copper"]
    assert meta["cell"]["size"] == [8, 2, 7]
    assert meta["columns"] == 2
    ids = np.array(Image.open(dest / "material.png"))
    normals = np.array(Image.open(dest / "normals.png"))
    assert np.array_equal(ids != 0, normals[..., 3] == 255)
    assert np.any(ids) and np.all(normals[ids == 0] == 0)
    assert np.count_nonzero(ids[-2:, 8:]) == 0
    assert (
        cli.run(
            [
                "--capture-mode",
                "stacked",
                str(model),
                "--settings-from",
                str(dest / "manifest.json"),
                "--output-dir",
                str(dest),
            ]
        )
        == 0
    )
    assert contents == {p.name: p.read_bytes() for p in dest.iterdir()}
    # A valid fingerprint alone cannot establish that the pose is the same.
    del meta["fingerprint"]
    meta["poses"][0]["geometry_sha256"] = "0" * 64
    meta["fingerprint"] = stacked._signature(meta)
    stale = tmp_path / "old.json"
    stale.write_text(json.dumps(meta))
    assert (
        cli.run(
            [
                "--capture-mode",
                "stacked",
                str(model),
                "--settings-from",
                str(stale),
                "--output-dir",
                str(dest),
            ]
        )
        == 3
    )
    assert contents == {p.name: p.read_bytes() for p in dest.iterdir()}
    config = recipe(tmp_path, atlas={"max_bytes": 1})
    assert command(model, config, dest) == 4
    assert contents == {p.name: p.read_bytes() for p in dest.iterdir()}


def make_scene(tmp_path):
    script = """
import bpy,sys
from pathlib import Path
folder=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=.4)
cube=bpy.context.object
cube.name="Base"
cube.data.materials.append(bpy.data.materials.new("Clay"))
driver=cube.driver_add("location",0).driver
driver.expression="frame * 0.1"
text=bpy.data.texts.new("inert.py")
text.write("raise Exception('must never run')")
text.use_module=True
cube.material_slots[0].link="OBJECT"
cube.material_slots[0].material=bpy.data.materials.new("Glaze")
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"simple.blend"))
cube.instance_type="VERTS"
child=bpy.data.objects.new("Copy",cube.data)
bpy.context.scene.collection.objects.link(child)
child.parent=cube
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"instances.blend"))
bpy.data.objects.remove(child,do_unlink=True)
cube.instance_type="NONE"
cube.hide_viewport=True
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"hidden.blend"))
cube.hide_viewport=False
collection=bpy.data.collections.new("Excluded")
bpy.context.scene.collection.children.link(collection)
for parent in tuple(cube.users_collection):
    parent.objects.unlink(cube)
collection.objects.link(cube)
layer=bpy.context.view_layer.layer_collection.children["Excluded"]
layer.exclude=True
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"excluded.blend"))
layer.exclude=False
cache=cube.modifiers.new("Geometry", "MESH_CACHE")
cache.filepath="//external.mdd"
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"cache.blend"))
cube.modifiers.remove(cache)
variable=driver.variables.new()
variable.name="invalid"
variable.targets[0].id=cube
variable.targets[0].data_path='["missing"]'
driver.expression="invalid + frame"
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"broken.blend"))
driver.expression="bpy.context.scene.frame_current"
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"unsupported.blend"))
"""
    subprocess.run(
        [
            str(blender.locate().path),
            "-b",
            "--factory-startup",
            "-noaudio",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python-expr",
            script,
            "--",
            str(tmp_path),
        ],
        check=True,
        cwd=tmp_path,
    )


def test_native_driver_and_inert_text(tmp_path, capsys):
    make_scene(tmp_path)
    cfg = recipe(tmp_path, meshes=["Base"])
    assert command(tmp_path / "simple.blend", cfg, tmp_path / "ok") == 0
    assert "inert.py" in capsys.readouterr().err
    assert json.loads((tmp_path / "ok" / "manifest.json").read_bytes())[
        "materials"
    ] == ["Glaze"]
    assert command(tmp_path / "unsupported.blend", cfg, tmp_path / "bad") == 3
    assert "location" in capsys.readouterr().err
    assert not (tmp_path / "bad").exists()
    for name, detail in (
        ("hidden", "excluded"),
        ("excluded", "excluded"),
        ("cache", "external.mdd"),
        ("instances", "realize instances"),
        ("broken", "location"),
    ):
        assert command(tmp_path / f"{name}.blend", cfg, tmp_path / "bad") == 3
        message = capsys.readouterr().err
        assert "Base" in message and detail in message
        assert not (tmp_path / "bad").exists()


def test_library_attachment_and_marker(tmp_path, capsys):
    script = """
import bpy,sys
from pathlib import Path
folder=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=8
def cube(name):
    bpy.ops.mesh.primitive_cube_add(size=.5)
    obj=bpy.context.object
    obj.name=name
    obj.data.materials.append(bpy.data.materials.new(name))
    return obj
def empty(name,parent):
    obj=bpy.data.objects.new(name,None)
    scene.collection.objects.link(obj)
    obj.parent=parent
    return obj
cube("Base")
bpy.ops.object.armature_add()
rig=bpy.context.object
rig.name="Rig"
mount=empty("Mount",rig)
mount.parent_type="BONE"
mount.parent_bone=rig.data.bones[0].name
empty("Socket",mount)
for frame,value in [(1,0),(3,.25),(5,0)]:
    rig.location.z=value
    rig.keyframe_insert("location",frame=frame)
action=rig.animation_data.action
action.name="Test"
action["beat"]=1
action["source"]=3
action["pos"]=[0.,-0.5,1.25]
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"body.blend"))
mount.delta_location.x=1
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"offset.blend"))
mount.delta_location.x=0
for frame,value in [(1,0),(3,1),(5,0)]:
    mount.location.x=value
    mount.keyframe_insert("location",frame=frame)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"moving.blend"))
rig.location.x=.03
rig.keyframe_insert("location",frame=5)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"travel.blend"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
obj=cube("Rod")
obj["grip"]=empty("grip",obj)
tip=empty("tip",obj)
tip.location.z=.5
obj["tip"]=tip
lib=bpy.data.collections.new("Accessory")
scene.collection.children.link(lib)
for item in (obj,obj["grip"],tip):
    lib.objects.link(item)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"piece.blend"))
obj["grip"].location.x=.1
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"misaligned.blend"))
obj["grip"].location.x=0
constraint=tip.constraints.new("LIMIT_LOCATION")
constraint.owner_space="LOCAL"
constraint.use_min_x=True
constraint.min_x=1.0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"constrained.blend"))
obj.data.materials[0].name="Base"
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"collision.blend"))
"""
    subprocess.run(
        [
            str(blender.locate().path),
            "-b",
            "--factory-startup",
            "-noaudio",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python-expr",
            script,
            "--",
            str(tmp_path),
        ],
        check=True,
        cwd=tmp_path,
    )
    opts = dict(
        meshes=["Base"],
        rig="Rig",
        clip="Test",
        playback=dict(frames=2, fps=4, loop=True),
        attachment=dict(
            collection="Accessory", socket="Socket", grip="grip", point="tip"
        ),
        events=[
            dict(
                name="beat",
                sample=1,
                sample_property="beat",
                frame_property="source",
                point_property="pos",
            )
        ],
    )
    out = tmp_path / "bake"

    def run(model="body.blend", tool="piece.blend"):
        return command(
            tmp_path / model,
            recipe(tmp_path, **opts),
            out,
            "--attachment",
            str(tmp_path / tool),
        )

    assert run() == 0
    before = (out / "manifest.json").read_bytes()
    export = json.loads(before)
    assert export["materials"] == ["Base", "Rod"]
    assert export["events"] == [dict(sample=1, name="beat", point_m=[0, -0.5, 1.25])]
    for model, pose in [("offset.blend", 0), ("moving.blend", 1)]:
        other = tmp_path / model.split(".")[0] / "body.blend"
        other.parent.mkdir()
        (tmp_path / model).rename(other)
        assert run(other) == 3
        assert (
            f"Socket: grip does not track socket at pose {pose}"
            in capsys.readouterr().err
        )
        assert before == (out / "manifest.json").read_bytes()
    travel = tmp_path / "travel" / "body.blend"
    travel.parent.mkdir()
    (tmp_path / "travel.blend").rename(travel)
    assert run(travel) == 3
    assert "rig travels horizontally" in capsys.readouterr().err
    assert run(tool="misaligned.blend") == 3
    assert "grip must match" in capsys.readouterr().err
    assert run(tool="collision.blend") == 3
    assert "ambiguous attachment material 'Base'" in capsys.readouterr().err
    assert run(tool="constrained.blend") == 3
    assert "tip: evaluated point differs from tool at pose 1" in capsys.readouterr().err
    assert before == (out / "manifest.json").read_bytes()
    opts["events"][0]["sample"] = 0
    assert run() == 3
    assert (out / "manifest.json").read_bytes() == before
    opts["events"][0]["sample"] = 1
    del opts["events"][0]["point_property"]
    assert run(tool="constrained.blend") == 3
    assert "tip: evaluated point differs from tool at pose 1" in capsys.readouterr().err
    assert before == (out / "manifest.json").read_bytes()


@pytest.mark.parametrize("sign", [1, -1])
def test_opaque_solid_and_thin_surface_on_ground(tmp_path, sign):
    """Probe logical cells directly, without using the packer's indexing helper."""
    writer = GlbWriter()
    mat = writer.material()
    writer.document["materials"][mat]["name"] = "Ceramic"
    corners = [(x, y, z) for x in (0.2, 0.8) for y in (0, 0.6) for z in (-0.3, 0.3)]
    sides = [
        (0, 1, 3, 2),
        (4, 6, 7, 5),
        (0, 4, 5, 1),
        (2, 3, 7, 6),
        (0, 2, 6, 4),
        (1, 5, 7, 3),
    ]
    points = [corners[i] for a, b, c, d in sides for i in (a, b, c, a, c, d)]
    # A horizontal open triangle at ground height beside the solid.
    points += [(-0.8, 0, -0.3), (-0.8, 0, 0.3), (-0.2, 0, -0.3)]
    writer.scene(
        [writer.node(mesh=writer.mesh(points, material=mat), scale=[sign, 1, 1])]
    )
    target = tmp_path / "out"
    cfg = recipe(
        tmp_path,
        grid=dict(fit="fixed", origin=[-1, -0.5, -0.2], size=[20, 10, 10]),
        ground_m=0,
        atlas=dict(columns=5),
    )
    assert command(writer.write(tmp_path), cfg, target) == 0
    ids = Image.open(target / "material.png")

    def pixel(x, y, z):
        return (20 * (z % 5) + (x if sign == 1 else 19 - x), 10 * (z // 5) + y)

    def occupied(x, y, z):
        return ids.getpixel(pixel(x, y, z)) == 1

    normals = Image.open(target / "normals.png")
    assert normals.getpixel(pixel(17, 5, 5))[0] == (255 if sign == 1 else 0)

    assert occupied(15, 5, 5)
    assert not occupied(10, 5, 5)
    assert not occupied(15, 5, 1)
    assert occupied(3, 6, 2)
    assert not occupied(3, 6, 1)


def test_worker_sampling_budget(tmp_path, capsys):
    writer = GlbWriter()
    mat = writer.material()
    writer.document["materials"][mat]["name"] = "Sheet"
    points = [(0, 0, 0), (79.6, 0, 0), (0, 0, 79.6)]
    writer.scene([writer.node(mesh=writer.mesh(points, material=mat))])
    assert command(writer.write(tmp_path), recipe(tmp_path), tmp_path / "out") == 4
    assert "exterior sampling budget" in capsys.readouterr().err


def test_ambiguous_material_names(tmp_path, capsys):
    writer = GlbWriter()
    nodes = []
    for x in [0, 1]:
        i = writer.material()
        writer.document["materials"][i]["name"] = "Cloth"
        mesh = writer.mesh([(0, 0, 0), (0.5, 0, 0), (0, 0.5, 0)], material=i)
        nodes.append(writer.node(mesh=mesh, translation=[x, 0, 0]))
    writer.scene(nodes)
    assert command(writer.write(tmp_path), recipe(tmp_path), tmp_path / "out") == 3
    assert "ambiguous material name 'Cloth'" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("inner_bottom", "inner_top", "filled"),
    [
        (0.5, 1.0, 10),  # touching
        (0.1, 0.5, 5),  # flush tops
        (0.0, 0.4, 5),  # flush bottoms
        (0.499995, 1.0, 10),  # 5 micrometres of overlap
        (0.500005, 1.0, 10),  # 5 micrometres of separation
    ],
)
def test_stacked_solids_leave_a_gap_empty(tmp_path, inner_bottom, inner_top, filled):
    """Exercise the centre column on shared face diagonals as well as off-edge rays."""
    writer = GlbWriter()
    mat = writer.material()
    writer.document["materials"][mat]["name"] = "Clay"
    sides = [
        (0, 1, 3, 2),
        (4, 6, 7, 5),
        (0, 4, 5, 1),
        (2, 3, 7, 6),
        (0, 2, 6, 4),
        (1, 5, 7, 3),
    ]
    points = []
    for bottom, top in [(0, 0.5), (inner_bottom, inner_top), (1.5, 2.0)]:
        corners = [
            (x, y, z) for x in (0, 0.5) for y in (bottom, top) for z in (-0.5, 0)
        ]
        points.extend(corners[i] for a, b, c, d in sides for i in (a, b, c, a, c, d))
    writer.scene([writer.node(mesh=writer.mesh(points, material=mat))])
    fixed = dict(fit="fixed", origin=[0, 0, 0], size=[5, 5, 20])
    conf = recipe(tmp_path, grid=fixed, atlas=dict(columns=1))
    out = tmp_path / "out"
    assert command(writer.write(tmp_path), conf, out) == 0
    ids = np.array(Image.open(out / "material.png")).reshape(20, 5, 5)
    assert np.all(ids[:filled]) and np.all(ids[15:])
    assert not np.any(ids[filled + 1 : 14])


def test_glb_rejects_horizontal_root_travel(tmp_path, capsys):
    writer = GlbWriter()
    node = writer.node("traveller", mesh=True)
    writer.scene([node])
    writer.animation("move", [(node, "translation", [0, 1], [(0, 0, 0), (0.03, 0, 0)])])
    cfg = recipe(tmp_path, clip="move", playback=dict(frames=2, fps=2, loop=True))
    assert command(writer.write(tmp_path), cfg, tmp_path / "out") == 3
    assert "travels horizontally" in capsys.readouterr().err


@pytest.mark.parametrize("axis", ["x", "y"])
def test_box_split_on_sample_centre_has_no_holes(tmp_path, axis):
    """A T-junction on the top must not drop the centre column's exit."""
    writer = GlbWriter()
    mat = writer.material()
    writer.document["materials"][mat]["name"] = "Stone"
    # Work in model space. Convert Z-up to glTF when emitting vertices.
    points = []

    def quad(a, b, c, d):
        points.extend((x, z, -y) for x, y, z in (a, b, c, a, c, d))

    base = [(0, 0, 0), (0.5, 0, 0), (0.5, 0.5, 0), (0, 0.5, 0)]
    quad(*reversed(base))
    for a, b in zip(base, base[1:] + base[:1], strict=True):
        quad(a, b, (*b[:2], 1), (*a[:2], 1))
    for low, high in [(0, 0.25), (0.25, 0.5)]:
        x0, x1 = (low, high) if axis == "x" else (0, 0.5)
        y0, y1 = (low, high) if axis == "y" else (0, 0.5)
        quad((x0, y0, 1), (x1, y0, 1), (x1, y1, 1), (x0, y1, 1))
    writer.scene([writer.node(mesh=writer.mesh(points, material=mat))])
    out = tmp_path / "out"
    cfg = recipe(tmp_path, atlas={"columns": 1})
    assert command(writer.write(tmp_path), cfg, out) == 0
    ids = np.array(Image.open(out / "material.png")).reshape(12, 7, 7)
    assert np.all(ids[1:11, 1:6, 1:6])
