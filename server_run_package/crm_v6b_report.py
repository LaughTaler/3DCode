"""Read-only CRM70 reporting. Re-evaluate the original V6 selector for comparable groups."""
from pathlib import Path
import sys
import json
import numpy as np
import trimesh
import pyvista as pv
from crm_pair import audit, write_csv
from run_case import V6B_FAMILY

# The legacy detector is used only to label sections after the mesh has been saved.
sys.path.insert(0, str(Path(__file__).resolve().parent / "optimized_v6"))
from convex_reference import fan_sections
from fan_check import fan_stats


def sections(run, geometry, settings):
    wall = geometry["inner_vertices"]
    mesh = trimesh.Trimesh(wall, geometry["inner_faces"], process=False)
    old, _, _ = fan_sections(mesh, geometry["inner_vertex_normals"],
                             geometry["target_directions"], settings["feature_height"])
    keys = {tuple(sorted(x)) for x in old}
    rows, axes = geometry["fan_rows"], geometry["fan_axes"]
    if not len(rows):
        return []
    common = np.array([tuple(sorted(x)) in keys for x in rows])
    print(f"V6 overlap: {common.sum()}/{len(old)}. Additional sections: {(~common).sum()}")
    grid = pv.read(run / "hash/pinn_prism_mesh_3d.vtk")
    cells = grid.cells_dict[pv.CellType.WEDGE].reshape(settings["layers"], -1, 6)
    idx = np.full(len(grid.points), -1, dtype=int)
    idx[rows.ravel()] = np.arange(rows.size)
    records = []
    travel = 0.
    for k, block in enumerate(cells, 1):
        travel += settings["first_input"] * settings["growth"]**(k-1) / settings["scale"]
        ids = idx[block[:, :3]]
        use = ids >= 0
        next_ids = block[:, 3:][use]
        idx[next_ids] = ids[use]
        order = np.full(rows.size, -1, dtype=int)
        order[ids[use]] = next_ids
        if np.any(order < 0):
            raise ValueError("Missing wall column")
        pos = grid.points[order.reshape(rows.shape)]
        gaps, cv, _ = fan_stats(pos-wall[rows], axes, travel)
        spacing = np.linalg.norm(np.diff(pos, axis=1), axis=2)
        ratio = spacing.min(1) / np.maximum(spacing.max(1), 1.e-15)
        for name, mask in [("original", common), ("added", ~common)]:
            if mask.any():
                records.append(dict(layer=k, group=name, sections=int(mask.sum()),
                                    median_cv=np.median(cv[mask]), median_spacing_ratio=np.median(ratio[mask]),
                                    min_gap_deg=gaps[mask].min(), nonpositive_gaps=int((gaps[mask]<=0).sum())))
    return records


def report(run):
    meta = json.loads((run/"run.json").read_text(encoding="utf8"))
    if meta["variant"] not in V6B_FAMILY or meta["case"] != "crm70":
        raise ValueError("Expected a CRM70 V6b, V6c, V6d, V6e or V6f run")
    with np.load(run/"hash/geometry_data_3d.npz") as geo:
        summary = audit(run, geo, meta["crm70"])
        write_csv(run/"crm_summary.csv", [summary])
        print(summary)
        details = sections(run, geo, meta["crm70"])
        if details:
            write_csv(run/"crm_sections.csv", details)


if __name__ == "__main__":
    report(Path(sys.argv[1]).resolve())
