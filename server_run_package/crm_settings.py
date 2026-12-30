"""Freeze identical CRM settings for training and generation."""
import hashlib
import math


def configure(path, snapshot):
    import numpy as np
    import pyvista as pv
    grid = pv.read(path)
    wedge = grid.cells_dict[pv.CellType.WEDGE]
    wall = np.asarray(grid.points[np.unique(wedge[:, :3])], dtype=np.float64)
    scale = float(np.linalg.norm(np.ptp(wall, axis=0)))
    first, growth, layers = .001478, 1.2, 30
    alpha, balance = .25, 15
    if not (0 < scale < math.inf and first > 0 and growth > 0 and
            1 < balance <= layers and 0 < alpha < 1):
        raise ValueError("Invalid geometry, steps or balance settings")
    step = first / scale
    d = step * sum(growth**k for k in range(balance - 1))
    beta = -math.log1p(-alpha) / d
    # Preserve V6 feature detection independently of the new step schedule.
    feature = 5.e-5 * sum(1.15**k for k in range(25))
    with snapshot.open("a", encoding="utf8") as f:
        f.write(f"""
# CRM70: identical overrides for training and inference
MeshGeneration.FIRST_LAYER_THICKNESS = {step!r}
MeshGeneration.GROWTH_RATE = {growth!r}
MeshGeneration.NUM_LAYERS = {layers}
MeshGeneration.BINARY_VTK = True
MeshGeneration.REFERENCE_LAYERS = {layers}
MeshGeneration.FEATURE_HEIGHT = {feature!r}
PINN.HYBRID = {alpha!r}
PINN.EXP_DECAY_RATE = {beta!r}
print("CRM70: alpha={alpha}, beta={beta}, first={first}, growth={growth}, layers={layers}, balance={balance}")
""")
    return dict(scale=scale, first_input=first, growth=growth, layers=layers,
                alpha=alpha, beta=beta, balance=balance, feature_height=feature,
                input_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
