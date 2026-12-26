import copy
import json
import struct

import numpy as np
import pytest

from moskophoros import cli, stacked, volume


def test_common_fit_and_fixed_origin():
    frames = [
        dict(low=[-1, 0, 1], high=[2, 1, 2], faces=1),
        dict(low=[0, -2, 1], high=[2, 1, 4], faces=1),
    ]
    settings = {"cell_m": [0.5, 1, 2]}
    grid = volume.fit_grid(frames, settings)
    assert grid == dict(origin=[-1.5, -3, -2], spacing=[0.5, 1, 2], size=[8, 5, 4])
    settings["grid"] = {"fit": "fixed", "origin": [-1, -2, 0], "size": [6, 3, 2]}
    assert volume.fit_grid(frames, settings)["size"] == [6, 3, 2]
    frames[1]["high"][-1] = 4.1
    with pytest.raises(volume.BudgetError):
        volume.fit_grid(frames, settings)


def test_slice_addresses_and_empty_padding():
    shape = (5, 3, 2)
    data = np.arange(30, dtype=np.uint8).reshape(shape)
    a = volume.Pose("part", "turn", 0, data, np.repeat(data[..., None], 4, axis=3))
    b = volume.Pose("part", "turn", 1, data + 1, a.normal)
    ids, normals = volume.pack([a, b], {"size": [2, 3, 5]}, 2, 3, 2)
    for index, pose in enumerate([a, b]):
        for z, y, x in np.ndindex(shape):
            uv = ((index * 2 + z // 3) * 3 + y, (z % 3) * 2 + x)
            assert ids[uv] == pose.material[z, y, x]
            np.testing.assert_array_equal(normals[uv], pose.normal[z, y, x])
    assert not ids[-3:, -2:].any()
    assert volume.layout([2, 3, 5], 2, {"columns": 3}) == (3, 2)
    with pytest.raises(volume.BudgetError):
        volume.layout([2, 3, 5], 2, {"max_bytes": 299})


def test_vote_ties_and_reject_bad_records():
    faces = b"".join(
        struct.pack("<B3BId", m, *n, 5, 0.1)
        for m, n in [(2, (128, 128, 255)), (1, (255, 128, 128))]
    )
    grid = dict(size=[2, 1, 1], spacing=[0.1] * 3)
    record = dict(faces=2, width=2, occupied=1)
    data = faces + struct.pack("<IIfIf", 0, 0, 0.1, 1, 0.1)
    ids, normal = volume.decode(data, record, grid, 2)
    assert ids.tolist() == [[[1, 0]]]
    assert normal.tolist() == [[[[255, 128, 128, 255], [0, 0, 0, 0]]]]
    for bad in [
        data[:-1],
        faces + struct.pack("<IIfIf", 1, 3, 0, 0, 1),
        faces + struct.pack("<IIfIf", 1, 0, float("nan"), 0, 1),
    ]:
        with pytest.raises(ValueError):
            volume.decode(bad, record, grid, 2)


BASE = dict(clip="part", cell_m=[0.1] * 3, playback=dict(frames=2, fps=10, loop=True))


@pytest.mark.parametrize(
    "change",
    [
        {"bad": 0},
        {"cell_m": [0, 0.1, 0.2]},
        {"rig": "test"},
        {"events": [{"name": "x", "sample": 2}]},
        {"playback": dict(BASE["playback"], frames=True)},
        {"grid": {"fit": "fixed"}},
        {"bone_heuristic": "unknown"},
        {"atlas": {"columns": 0}},
    ],
)
def test_bad_recipes(change):
    with pytest.raises(ValueError):
        stacked.validate(copy.deepcopy(BASE) | change, ".glb", False)


def test_config_precedes_model_io(tmp_path, capsys):
    cfg = tmp_path / "bad.yaml"
    cfg.write_text(json.dumps(dict(version=1, stacked=BASE, view="iso")))
    assert (
        cli.run(
            [
                "--capture-mode",
                "stacked",
                "missing.glb",
                "--config",
                str(cfg),
                "--output-dir",
                str(tmp_path),
            ]
        )
        == 2
    )

    assert "--capture-mode" in capsys.readouterr().err


def test_cross_mode_output_is_rejected_both_ways(tmp_path):
    from moskophoros import outputs, publication
    from moskophoros.usage import UsageError

    plan = outputs.OutputPlan((), outputs.Output("manifest", None, "manifest.json"))
    for schema, writing_stack in [
        ("moskophoros.stacked/0", False),
        ("moskophoros.stacked/1", False),
        ("moskophoros.export/1", True),
    ]:
        (tmp_path / "manifest.json").write_text(
            json.dumps(dict(subject="sample", schema=schema))
        )
        with pytest.raises(UsageError, match="different capture mode"):
            publication.check_directory(
                tmp_path, plan, subject="sample", stacked=writing_stack
            )


def test_experimental_stack_cannot_overwrite_production(tmp_path):
    from moskophoros import outputs, publication
    from moskophoros.usage import UsageError

    plan = outputs.OutputPlan((), outputs.Output("manifest", None, "manifest.json"))
    (tmp_path / "manifest.json").write_text(
        json.dumps({"subject": "object", "schema": "moskophoros.stacked/1"})
    )
    with pytest.raises(UsageError, match="incompatible stacked schema"):
        publication.check_directory(tmp_path, plan, subject="object", stacked=True)


def test_automatic_packing_minimises_area():
    assert volume.layout([4, 3, 6], 2, {}) == (3, 2)
    with pytest.raises(volume.BudgetError):
        volume.layout([1, 1, 8], 2, {"max_side": 3})


@pytest.mark.parametrize("scenario, status", [("changed", 3), ("malformed", 5)])
def test_worker_failure_never_publishes(
    tmp_path, monkeypatch, capsys, scenario, status
):
    model = tmp_path / "subject.blend"
    model.write_bytes(b"original")
    recipe = tmp_path / "volume.yaml"
    recipe.write_text(
        json.dumps(dict(version=1, stacked=dict(**BASE, meshes=["Part"], rig="Rig")))
    )
    dest = tmp_path / "out"

    def measure(found, folder, job):
        model.write_bytes(b"changed")
        return {}

    def corrupt(found, job_path):
        job_path.with_name("result.json").write_text("{")
        return "", "", 0

    monkeypatch.setattr(stacked.blender, "locate", lambda _: object())
    if scenario == "changed":
        monkeypatch.setattr(stacked, "_phase", measure)
    else:
        monkeypatch.setattr(stacked.blender, "run_volume", corrupt)
    assert (
        cli.run(
            [
                "--capture-mode",
                "stacked",
                str(model),
                "--config",
                str(recipe),
                "--output-dir",
                str(dest),
            ]
        )
        == status
    )
    err = capsys.readouterr().err
    assert err.count("experimental stacked export") == 1
    assert (
        "changed while measuring" if scenario == "changed" else "invalid stacked result"
    ) in err
    assert not dest.exists()
