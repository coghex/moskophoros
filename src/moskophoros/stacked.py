"""Offline model-space volumes. Jobs and buffers are private to one export."""

import argparse
import hashlib
import io
import json
import math
import platform
import sys
import tempfile
import zlib
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import __version__ as pillow_version

from moskophoros import gltf, outputs, publication, sampling, volume, yamlfile
from moskophoros.capture import blender
from moskophoros.capture.backend import BackendError
from moskophoros.usage import UsageError

SCHEMA = outputs.STACKED_SCHEMA


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _signature(obj):
    return _digest(
        json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
    )


def _keys(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected a mapping")
    for key in required:
        if key not in obj:
            raise ValueError(f"missing {key}")
    for key in obj:
        if key not in required and key not in optional:
            raise ValueError(f"unknown key {key!r}")


def _number(value):
    return type(value) in (float, int) and abs(value) <= 1e8 and math.isfinite(value)


def _vector(value, label):
    if not isinstance(value, list) or len(value) != 3 or not all(map(_number, value)):
        raise ValueError(f"{label} requires three finite coordinates")


def _name(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"expected a nonempty name, got {value!r}")


def _positive(value, label, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"{label} must be an integer from 1 to {maximum}")


def validate(cfg, kind, has_attachment):
    """Validate every option before starting Blender. Fill only documented defaults."""
    _keys(
        cfg,
        ("clip", "cell_m", "playback"),
        (
            "pivot_m",
            "ground_m",
            "atlas",
            "grid",
            "events",
            "meshes",
            "rig",
            "attachment",
            "bone_heuristic",
        ),
    )
    _name(cfg["clip"])
    _vector(cfg.setdefault("pivot_m", [0, 0, 0]), "pivot_m")
    _vector(cfg["cell_m"], "cell_m")
    if min(cfg["cell_m"]) < 1e-5:
        raise ValueError("cell_m must be at least 0.00001 on each axis")
    if "ground_m" in cfg and not _number(cfg["ground_m"]):
        raise ValueError("invalid ground_m")
    pb = cfg["playback"]
    _keys(pb, ("frames", "fps", "loop"), ("times_s",))
    count = pb["frames"]
    _positive(count, "frames", 1024)
    if type(pb["loop"]) is not bool or not _number(pb["fps"]) or pb["fps"] < 1e-6:
        raise ValueError("expected boolean loop and positive fps")
    if "times_s" in pb:
        times = pb["times_s"]
        if (
            not isinstance(times, list)
            or len(times) != count
            or not all(map(_number, times))
            or any(b <= a for a, b in zip(times, times[1:], strict=False))
        ):
            raise ValueError("times_s must give one increasing time per pose")
    grid = cfg.get("grid", {})
    if isinstance(grid, dict) and grid.get("fit") == "fixed":
        _keys(grid, ("fit", "origin", "size"))
        _vector(grid["origin"], "origin")
        _vector(grid["size"], "size")
        for v in grid["size"]:
            _positive(v, "size", 65536)
    else:
        _keys(grid, (), ("fit", "margin_cells"))
        margin = grid.get("margin_cells", 1)
        if (
            grid.get("fit", "clip") != "clip"
            or type(margin) is not int
            or not 0 <= margin <= 1024
        ):
            raise ValueError("expected clip grid with nonnegative integer margin_cells")
    atlas = cfg.get("atlas", {})
    limits = {"columns": 65536, "max_side": 65536, "max_bytes": 536870912}
    _keys(atlas, (), limits)
    for k, v in atlas.items():
        _positive(v, k, limits[k])
    if has_attachment != ("attachment" in cfg):
        raise ValueError(
            "attachment settings and --attachment must be supplied together"
        )
    if kind == ".glb":
        if any(k in cfg for k in ("meshes", "rig", "attachment")):
            raise ValueError("mesh, rig and attachment selection require .blend")
        if cfg.setdefault("bone_heuristic", "TEMPERANCE") not in (
            "TEMPERANCE",
            "BLENDER",
        ):
            raise ValueError("invalid bone_heuristic")
    elif kind == ".blend":
        meshes = cfg.get("meshes")
        if "bone_heuristic" in cfg or not isinstance(meshes, list) or not meshes:
            raise ValueError("a native scene needs meshes and no import options")
        for name in meshes:
            _name(name)
        if len(set(meshes)) != len(meshes):
            raise ValueError("duplicate mesh")
        if "rig" in cfg:
            _name(cfg["rig"])
        elif count != 1 or has_attachment or "times_s" in pb or cfg["clip"] != "static":
            raise ValueError("select a rig for animated or attached meshes")
        if has_attachment:
            _keys(cfg["attachment"], ("collection", "socket", "grip", "point"))
            for name in cfg["attachment"].values():
                _name(name)
    else:
        raise ValueError("expected .blend or .glb")
    events = cfg.get("events", [])
    if not isinstance(events, list):
        raise ValueError("events must be a list")
    seen = set()
    for event in events:
        _keys(
            event,
            ("name", "sample"),
            ("frame_property", "sample_property", "point_property"),
        )
        for key, value in event.items():
            if key != "sample":
                _name(value)
            if key.endswith("_property") and "rig" not in cfg:
                raise ValueError("event properties need an animated rig")
        if "point_property" in event and not has_attachment:
            raise ValueError("point_property needs an attachment")
        if type(event["sample"]) is not int or not 0 <= event["sample"] < count:
            raise ValueError("event sample out of range")
        address = (event["sample"], event["name"])
        if address in seen:
            raise ValueError("duplicate event")
        seen.add(address)
    return cfg


def _recipe(args):
    source = args.config or args.settings_from
    try:
        data = source.read_bytes()
        if len(data) > 8_000_000:
            raise ValueError("recipe exceeds 8 MB")
        doc = yamlfile.load(data)
        reused = None
        if args.config:
            _keys(doc, ("version", "stacked"), ("capture_mode",))
            if (
                type(doc["version"]) is not int
                or doc["version"] != 1
                or doc.get("capture_mode", "stacked") != "stacked"
            ):
                raise ValueError("expected version 1 and stacked capture")
            cfg = doc["stacked"]
        else:
            if (
                not isinstance(doc, dict)
                or doc["schema"] != SCHEMA
                or doc.pop("fingerprint") != _signature(doc)
            ):
                raise ValueError("incompatible or inconsistent stacked manifest")
            if doc["subject"] != args.model.stem:
                raise ValueError("replay subject mismatch")
            if (
                doc.get("clip") != doc["settings"]["clip"]
                or doc.get("fps") != doc["settings"]["playback"]["fps"]
                or len(doc["poses"]) != doc["settings"]["playback"]["frames"]
            ):
                raise ValueError("inconsistent replay metadata")
            cfg = doc["settings"]
            _keys(doc["sources"], ("model",), ("attachment",))
            reused = doc["sources"], [pose["geometry_sha256"] for pose in doc["poses"]]
        return validate(
            cfg, args.model.suffix.lower(), args.attachment is not None
        ), reused
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        RecursionError,
    ) as exc:
        raise UsageError(f"{source}: {exc}") from exc


def _sources(args):
    files = {"model": args.model}
    if args.attachment:
        files["attachment"] = args.attachment
    hashes = {}
    for role, path in files.items():
        try:
            hashes[role] = _digest(path.read_bytes())
        except OSError as exc:
            raise gltf.InputError(path, str(exc)) from exc
    return hashes


def _job(args, cfg):
    job = dict(
        schema="moskophoros.volume-job/1", model=str(args.model.resolve()), settings=cfg
    )
    pb = cfg["playback"]
    if args.model.suffix.lower() == ".glb":
        subject = gltf.read_glb(args.model)
        (selected,) = gltf.select_clips(
            subject, [cfg["clip"]], [] if pb["loop"] else [cfg["clip"]]
        )
        c = selected.clip
        job["glb"] = dict(
            scene=subject.scene_index,
            name=c.name,
            animation_index=c.animation_index,
            t0=c.t0,
            t1=c.t1,
            roots=[r.node_index for r in c.roots],
        )
        times = pb.get(
            "times_s", list(sampling.sample(selected, pb["fps"], pb["frames"]).times)
        )
        if (
            len(times) != pb["frames"]
            or len(set(times)) != len(times)
            or any(not c.t0 <= t <= c.t1 for t in times)
        ):
            raise gltf.InputError(
                args.model, f"{c.name} sample count or times outside clip"
            )
        job["times"] = times
        if any(
            primitive.alpha_mode != "OPAQUE"
            for primitive in subject.primitive_materials
        ):
            raise gltf.InputError(
                args.model, "stacked capture requires opaque geometry"
            )
    elif args.model.suffix.lower() == ".blend":
        if args.attachment:
            job["attachment"] = str(args.attachment.resolve())
    else:
        raise UsageError("stacked input requires .glb or .blend")
    return job


def _phase(found, folder, job):
    folder.mkdir()
    req = dict(job, directory=str(folder))
    path = folder / "job.json"
    path.write_text(json.dumps(req, allow_nan=False))
    stdout, stderr, status = blender.run_volume(found, path)
    if status == 4:
        prefix = "moskophoros: stack budget: "
        for line in stderr.splitlines():
            if line.startswith(prefix):
                raise volume.BudgetError(line[len(prefix) :])
    if status == blender.INPUT_STATUS:
        for line in stderr.splitlines():
            if line.startswith(blender.INPUT_PREFIX):
                raise gltf.InputError(req["model"], line[len(blender.INPUT_PREFIX) :])
    if status != 0:
        raise BackendError(f"stack capture exited {status}", stdout, stderr)
    try:
        result_path = folder / "result.json"
        if (
            result_path.is_symlink()
            or not result_path.is_file()
            or result_path.stat().st_size > 32_000_000
        ):
            raise ValueError("invalid result file")
        result = json.loads(result_path.read_bytes())
        if (
            result["schema"] != "moskophoros.volume-result/1"
            or result["job"] != _signature(req)
            or len(result["frames"]) != job["settings"]["playback"]["frames"]
        ):
            raise ValueError("result identity or pose count mismatch")
        times = [frame["time"] for frame in result["frames"]]
        if not all(map(_number, times)) or any(
            b <= a for a, b in zip(times, times[1:], strict=False)
        ):
            raise ValueError("invalid source times")
        if "times" in job and times != job["times"]:
            raise ValueError("unexpected sample times")
        expected = sorted(
            (e["sample"], e["name"]) for e in job["settings"].get("events", [])
        )
        if sorted((e["sample"], e["name"]) for e in result["events"]) != expected:
            raise ValueError("events differ from request")
        if "attachment" in job:
            for event in result["events"]:
                _vector(event["point_m"], "event point")
        for f in result["frames"]:
            if (
                type(f["faces"]) is not int
                or not 1 <= f["faces"] <= 1_000_000
                or not isinstance(f["geometry"], str)
                or len(f["geometry"]) != 64
            ):
                raise ValueError("invalid geometry record")
            if "grid" not in job:
                _vector(f["low"], "minimum")
                _vector(f["high"], "maximum")
                if any(a > b for a, b in zip(f["low"], f["high"], strict=True)):
                    raise ValueError("inverted measurement")
                if not isinstance(f["materials"], list) or not all(
                    isinstance(n, str) and n for n in f["materials"]
                ):
                    raise ValueError("invalid material table")
        return result
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise BackendError(f"invalid stacked result: {exc}") from exc


def _png(array):
    buf = io.BytesIO()
    Image.fromarray(array).save(buf, "PNG")
    return buf.getvalue()


def _poses(folder, records, grid, names, subject, clip):
    for i, record in enumerate(records):
        path = folder / f"{i}.bin"
        if path.is_symlink() or not path.is_file():
            raise BackendError(f"missing pose buffer {i}")
        if path.stat().st_size > 536870912:
            raise BackendError(f"excessive pose buffer {i}")
        data = path.read_bytes()
        material, normal = volume.decode(data, record, grid, len(names))
        yield volume.Pose(subject, clip, record["time"], material, normal)


def _fraction(x):
    value = Fraction(x)
    return [value.numerator, value.denominator]


def _build(args, cfg, sources, found, root, replay):
    job = _job(args, cfg)
    measure = _phase(found, root / "measure", job)
    if _sources(args) != sources:
        raise gltf.InputError(args.model, "source changed while measuring")
    frames = measure["frames"]
    if replay is not None:
        for i, (pose, expected) in enumerate(zip(frames, replay, strict=True)):
            if pose["geometry"] != expected:
                raise gltf.InputError(
                    args.model,
                    f"{cfg['clip']}: geometry differs from replay at pose {i}",
                )
    if measure["texts"]:
        print(
            f"moskophoros: warning: embedded text blocks disabled: {measure['texts']!r}",
            file=sys.stderr,
        )
    names = sorted({name for f in frames for name in f["materials"]})
    if not 1 <= len(names) <= 255 or not all(names):
        raise gltf.InputError(args.model, "expected 1 to 255 named materials")
    grid = volume.fit_grid(frames, cfg)
    columns, rows = volume.layout(grid["size"], len(frames), cfg.get("atlas", {}))
    folder = root / "capture"
    result = _phase(found, folder, dict(job, materials=names, grid=grid))
    if _sources(args) != sources:
        raise gltf.InputError(args.model, "source changed during capture")
    if (
        measure["build"] != result["build"]
        or measure["events"] != result["events"]
        or any(
            (a["time"], a["faces"], a["geometry"])
            != (b["time"], b["faces"], b["geometry"])
            for a, b in zip(frames, result["frames"], strict=True)
        )
    ):
        raise BackendError("pose identity changed during capture")
    clip = cfg["clip"]
    subject = args.model.stem
    poses = _poses(folder, result["frames"], grid, names, subject, clip)
    material, normals = volume.pack(poses, grid, len(frames), columns, rows)
    images = {"material.png": _png(material), "normals.png": _png(normals)}
    fps = cfg["playback"]["fps"]
    desc = dict(
        schema=SCHEMA,
        subject=subject,
        variant="default",
        clip=clip,
        sources=sources,
        settings=cfg,
        generator=dict(
            algorithm=1,
            python=platform.python_version(),
            platform=platform.machine(),
            system=platform.system(),
            zlib=zlib.ZLIB_RUNTIME_VERSION,
            blender=found.version,
            build=result["build"],
            numpy=np.__version__,
            pillow=pillow_version,
        ),
        axes="right-handed metres, +Z up, rows increase along +Y",
        pivot_m=cfg["pivot_m"],
        cell=grid,
        columns=columns,
        rows_per_pose=rows,
        materials=names,
        empty=0,
        material_encoding="8-bit grayscale, index = position in materials + 1",
        normal="RGB8 signed unit vector, alpha 255 for occupied cells",
        fps=fps,
        duration_s=len(frames) / fps,
        poses=[
            dict(
                index=i,
                geometry_sha256=f["geometry"],
                source_s=f["time"],
                source_fraction=_fraction(f["time"]),
                playback_s=i / fps,
                playback_fraction=_fraction(Fraction(i) / Fraction(fps)),
            )
            for i, f in enumerate(frames)
        ],
        events=result["events"],
        artifacts=[
            dict(
                file=k,
                sha256=_digest(v),
                width=material.shape[1],
                height=material.shape[0],
            )
            for k, v in images.items()
        ],
    )
    desc["fingerprint"] = _signature(desc)
    return images, (json.dumps(desc, indent=2, allow_nan=False) + "\n").encode()


def parser():
    command = argparse.ArgumentParser(
        prog="moskophoros",
        allow_abbrev=False,
        description="Bake one clip into material and normal slice atlases and "
        "a replayable manifest. Experimental. Only open trusted Blender files.",
    )
    command.add_argument("--capture-mode", choices=["stacked"], required=True)
    command.add_argument("model", type=Path, help="self-contained .glb or .blend input")
    command.add_argument(
        "--attachment", type=Path, help="separate .blend tool library for a native rig"
    )
    command.add_argument("--blender", help="path to the Blender executable")
    group = command.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--config", type=Path, help="explicit version 1 stacked YAML recipe"
    )
    group.add_argument(
        "--settings-from",
        type=Path,
        help="replay a stacked manifest with the original inputs",
    )
    command.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="destination directory for this subject",
    )
    return command


def run(argv):
    args = parser().parse_args(argv)
    print(f"moskophoros: experimental stacked export ({SCHEMA})", file=sys.stderr)
    cfg, reused = _recipe(args)
    if args.attachment and args.attachment.suffix.lower() != ".blend":
        raise UsageError("attachment must be a .blend library")
    sources = _sources(args)
    if reused is not None and sources != reused[0]:
        raise UsageError("sources differ from the stacked manifest")
    plan = outputs.OutputPlan(
        tuple(
            outputs.Output("volume", None, path)
            for path in ("material.png", "normals.png")
        ),
        outputs.Output("manifest", None, "manifest.json"),
    )
    inputs = [
        p for p in (args.model, args.config, args.attachment, args.settings_from) if p
    ]
    target = publication.check_directory(
        args.output_dir,
        plan,
        subject=args.model.stem,
        inputs=inputs,
        reuse=args.settings_from,
        stacked=True,
    )
    found = blender.locate(args.blender)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            images, description = _build(
                args, cfg, sources, found, Path(tmp), reused[1] if reused else None
            )
        except volume.BudgetError as exc:
            print(
                f"moskophoros: error: {args.model}: {cfg['clip']}: {exc}",
                file=sys.stderr,
            )
            return 4
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise BackendError(f"invalid capture: {exc}") from exc
        publication.publish_directory(target, images.items(), description)
    return 0
