"""Paired CRM70 experiment. Both training jobs start from scratch."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent


def volumes(a, b):
    """Continuous minimum determinant and integrated signed six-node wedge volume."""
    def det(p):
        normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        return np.einsum("ij,ikj->ik", normal, b-a)
    d0, dh, d1 = det(a), det((a+b)/2), det(b)
    A = 2*(d0+d1-2*dh)
    B = d1-d0-A
    t = np.clip(-.5*B/np.where(A > 0, A, 1.), 0, 1)
    J = np.minimum(np.minimum(d0, d1), d0+t*(B+t*A)).min(1)
    return J, (d0+4*dh+d1).sum(1)/36


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def audit(run, g, settings):
    import pyvista as pv
    from scipy.spatial import cKDTree
    grid = pv.read(run/"hash/pinn_prism_mesh_3d.vtk")
    wall = g["inner_vertices"]
    n, m = len(wall), len(g["inner_faces"])
    K = settings["layers"]
    cells = grid.cells_dict[pv.CellType.WEDGE]
    if len(cells) != K*m or len(grid.points) != (K+1)*n or not np.allclose(grid.points[:n], wall):
        raise ValueError("Incomplete layers or mismatched wall")
    seam = wall[g["crease_distance"] == 0]
    root = cKDTree(seam).query(wall)[0] <= settings["feature_height"]
    xyz = grid.points.astype(np.float64)*settings["scale"] + g["center"]
    origin = np.full(len(xyz), -1, dtype=int)
    origin[:n] = np.arange(n)
    records = []
    for k, block in enumerate(cells.reshape(K, m, 6), 1):
        lo, hi = block[:, :3], block[:, 3:]
        src = origin[lo]
        origin[hi] = src
        if (src < 0).any() or not np.array_equal(origin[hi], src):
            raise ValueError("Invalid growth connectivity")
        local = root[src].all(1)
        tip = abs(xyz[src, 1].mean(1)) > 1100
        J, V = volumes(xyz[lo], xyz[hi])
        if not np.isfinite(J).all() or not np.isfinite(V).all():
            raise ValueError("Nonfinite prism metrics")
        bad, neg = J <= 0, V <= 0
        records.append(dict(layer=k, bad=int(bad.sum()), nonpositive=int(neg.sum()),
                            negative_volume=int((V < 0).sum()), zero_volume=int((V == 0).sum()),
                            root_bad=int(bad[local].sum()), root_nonpositive=int(neg[local].sum()),
                            tip_bad=int(bad[tip].sum()), tip_nonpositive=int(neg[tip].sum()),
                            min_det=J.min(), min_volume=V.min()))
    write_csv(run/"crm_layers.csv", records)
    d = {int(x["layer"]):float(x["ratio_median"]) for x in rows(run/"layer_direction.csv") if x["group"]=="all"}
    fan_path = run/"hash/fan_check.csv"
    fan = rows(fan_path)[-1] if fan_path.exists() and len(g["fan_rows"]) else {}
    result = {key:sum(row[key] for row in records) for key in records[0] if key not in ("layer","min_det","min_volume")}
    result.update(first_bad=next((x["layer"] for x in records if x["bad"]), None),
                  first_nonpositive=next((x["layer"] for x in records if x["nonpositive"]), None),
                  ratio15=d[15], ratio30=d[30], sections=len(g["fan_rows"]),
                  outer_cv=fan.get("median_cv"), outer_spacing=fan.get("median_spacing_ratio"),
                  reversed_gaps=fan.get("nonpositive_gaps"),
                  root_front_pairs=sum(int(x["strict_front_pairs"]) for x in rows(run/"concave_check.csv")))
    return result


def write_csv(path, data):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def compare(folder, training_only=False):
    runs = [folder/"v6", folder/"v8"]
    meta = [json.loads((run/"run.json").read_text()) for run in runs]
    for v,m in zip((6,8),meta):
        if m["case"] != "crm70" or m["variant"] != f"optimized_v{v}":
            raise ValueError("Expected CRM70 runs v6 and v8")
    if any(meta[0][k] != meta[1][k] for k in ("seed","steps_override","crm70")):
        raise ValueError("Input, seed or training settings differ")
    with np.load(runs[0]/"hash/geometry_data_3d.npz") as a, np.load(runs[1]/"hash/geometry_data_3d.npz") as b:
        for key in ("inner_vertices","inner_faces","outer_vertices","target_directions","feature_mask","fan_rows","concave_alpha","convex_alpha"):
            if not np.array_equal(a[key],b[key]):
                raise ValueError(f"Different common data: {key}")
        changed = int(np.count_nonzero(b["supervision_changed"]))
        same = (np.array_equal(a["reference_directions"], b["reference_directions"]) and
                np.array_equal(a["target_directions"], b["supervision_directions"]))
        print(f"V8 corrected labels: {changed}. Identical training directions: {same}")
        if same:
            print("No active geometric corrections. Treat differences as repeat-run variation.")
        result = []
        for run,g in zip(runs,(a,b)):
            last = rows(run/"hash/loss_log.csv")[-1]
            row = dict(variant=run.name, steps=last["Epoch"], last_loss=last["Total_Loss"],
                       changed_labels=changed if run==runs[1] else 0, identical_directions=same)
            if not training_only:
                row.update(audit(run,g,meta[0]["crm70"]))
            result.append(row)
            print(row, flush=True)
        write_csv(folder/("training.csv" if training_only else "comparison.csv"), result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("runs/crm70_pair"))
    parser.add_argument("--device", choices=["cuda","cpu","auto"], default="cuda")
    parser.add_argument("--stage", choices=["train","generate","all","compare"], default="all")
    parser.add_argument("--steps",type=int)
    parser.add_argument("--seed",type=int,default=42)
    args = parser.parse_args()
    folder = (ROOT.parent/args.output).resolve()
    if args.stage in ("train","all") and any((folder/v).exists() and any((folder/v).iterdir()) for v in ("v6","v8")):
        parser.error("Select a fresh output folder to avoid replacing an existing experiment.")
    if args.stage != "compare":
        for v in (6,8):
            command = [sys.executable, str(ROOT/"run_case.py"), "--case","crm70","--variant",f"optimized_v{v}",
                       "--output",str(folder/f"v{v}"),"--device",args.device,"--stage",args.stage,"--seed",str(args.seed)]
            if args.steps is not None:
                command.extend(["--steps",str(args.steps)])
            subprocess.run(command,check=True)
    compare(folder, args.stage=="train")
