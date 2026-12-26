"""Pure volume fitting, surface selection and slice packing."""

import math
from dataclasses import dataclass

import numpy as np


class BudgetError(Exception):
    exit_code = 4


@dataclass(frozen=True)
class Pose:
    subject: str
    clip: str
    time: float
    material: np.ndarray
    normal: np.ndarray


def fit_grid(frames, settings):
    spacing = settings["cell_m"]
    spec = settings.get("grid", {})
    margin = spec.get("margin_cells", 1)
    lows = [min(f["low"][i] for f in frames) for i in range(3)]
    highs = [max(f["high"][i] for f in frames) for i in range(3)]
    if not all(math.isfinite(x) for x in lows + highs):
        raise ValueError("non-finite bounds")
    if spec.get("fit") == "fixed":
        origin = spec["origin"]
        size = spec["size"]
        if any(
            a < o or b > o + n * d
            for a, b, o, n, d in zip(lows, highs, origin, size, spacing, strict=True)
        ):
            raise BudgetError(f"geometry exceeds fixed grid {size}")
    else:
        lo = [math.floor(a / d) - margin for a, d in zip(lows, spacing, strict=True)]
        hi = [math.ceil(b / d) + margin for b, d in zip(highs, spacing, strict=True)]
        size = [b - a for a, b in zip(lo, hi, strict=True)]
        origin = [v * d for v, d in zip(lo, spacing, strict=True)]
    if (
        min(size) < 1
        or math.prod(size) > 2_000_000
        or math.prod(size) * len(frames) > 8_000_000
        or sum(f["faces"] for f in frames) > 8_000_000
    ):
        raise BudgetError(f"volume {size} × {len(frames)} exceeds the capture budget")
    return dict(origin=origin, size=size, spacing=spacing)


def layout(size, poses, atlas):
    x, y, z = size
    candidates = []
    for cols in [atlas["columns"]] if "columns" in atlas else range(1, z + 1):
        if cols > z:
            break
        rows = (z + cols - 1) // cols
        width, height = x * cols, y * rows * poses
        if max(width, height) <= atlas.get(
            "max_side", 4096
        ) and width * height * 5 <= atlas.get("max_bytes", 67108864):
            candidates.append((width * height, max(width, height), cols, rows))
    if not candidates:
        raise BudgetError(f"no atlas for {size} × {poses} fits {atlas}")
    return min(candidates)[2:]


FACE = np.dtype(
    [("material", "u1"), ("normal", "u1", 3), ("hits", "<u4"), ("area", "<f8")]
)
NEIGHBOUR = np.dtype([("face", "<u4"), ("distance", "<f4")])


def vote(neighbours, faces, exposure, pitch):
    """An exposed material wins first. Choose a real triangle of that material."""
    indices = neighbours["face"].astype(np.int32)
    distances = np.ascontiguousarray(neighbours["distance"])
    if (
        (indices < 0).any()
        or (indices >= len(faces)).any()
        or not np.isfinite(distances).all()
        or (distances < 0).any()
    ):
        raise ValueError("invalid surface neighbour")
    d2 = distances**2
    weights = np.exp(-(d2 - d2.min(axis=1, keepdims=True)) / pitch**2)
    weights *= exposure[indices]
    labels = faces["material"][indices]
    votes = np.stack(
        [(weights * (labels == m)).sum(axis=1) for m in range(int(labels.max()) + 1)],
        axis=1,
    )
    weights *= labels == votes.argmax(axis=1)[:, None]
    normals = faces["normal"][indices].astype(float) / 127.5 - 1
    mean = (normals * weights[:, :, None]).sum(axis=1)
    mean /= np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-8)
    scores = (normals * mean[:, None, :]).sum(axis=2) + 0.03 * weights / weights.max(
        axis=1, keepdims=True
    )
    winner = np.where(weights > 0, scores, -2).argmax(axis=1)
    return faces[indices[np.arange(len(indices)), winner]]


def decode(data, record, grid, material_count):
    count = math.prod(grid["size"])
    n, width, occupied = (record[k] for k in ("faces", "width", "occupied"))
    if any(type(v) is not int for v in (n, width, occupied)) or not (
        1 <= n <= 1000000 and 1 <= width <= 24 and 0 <= occupied <= count
    ):
        raise ValueError("invalid pose dimensions")
    cell = np.dtype([("index", "<u4"), ("neighbours", NEIGHBOUR, (width,))])
    if len(data) != n * FACE.itemsize + occupied * cell.itemsize:
        raise ValueError("wrong pose buffer length")
    faces = np.frombuffer(data, FACE, count=n)
    cells = np.frombuffer(data, cell, offset=n * FACE.itemsize)
    ids = faces["material"]
    if (
        ids.min() < 1
        or ids.max() > material_count
        or not np.isfinite(faces["area"]).all()
        or (faces["area"] < 0).any()
    ):
        raise ValueError("invalid triangle")
    positions = cells["index"]
    if (positions >= count).any() or len(np.unique(positions)) != occupied:
        raise ValueError("duplicate or invalid cell")
    pitch = min(grid["spacing"][:2])
    exposure = np.clip(
        faces["hits"] / (2 + faces["area"] / (pitch * 0.75) ** 2), 0.05, 12
    )
    material = np.zeros(count, dtype=np.uint8)
    normals = np.zeros((count, 4), dtype=np.uint8)
    for start in range(0, occupied, 8192):
        part = cells[start : start + 8192]
        selected = vote(part["neighbours"], faces, exposure, pitch)
        lengths = np.linalg.norm(selected["normal"] / 127.5 - 1, axis=1)
        if (abs(lengths - 1) > 0.008).any():
            raise ValueError("invalid occupied normal")
        index = part["index"]
        material[index] = selected["material"]
        normals[index, :3] = selected["normal"]
        normals[index, 3] = 255
    shape = tuple(reversed(grid["size"]))
    return material.reshape(shape), normals.reshape((*shape, 4))


def pack(poses, grid, count, columns, rows):
    x, y, z = grid["size"]
    shape = (count * rows * y, columns * x)
    material = np.zeros(shape, dtype=np.uint8)
    normals = np.zeros((*shape, 4), dtype=np.uint8)
    actual = 0
    for p, pose in enumerate(poses):
        actual += 1
        for k in range(z):
            left = (k % columns) * x
            top = (p * rows + k // columns) * y
            material[top : top + y, left : left + x] = pose.material[k]
            normals[top : top + y, left : left + x] = pose.normal[k]
    if count != actual:
        raise ValueError("pose count mismatch")
    return material, normals
