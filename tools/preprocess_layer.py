"""Portable entry point for the preserved single-layer preprocessing algorithms."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {
    "normal": "vtk/preprocess.py",
    "normalized": "finalvtk/preprocess_normalized.py",
    "meshlib": "finalvtk/meshlib_offset_projection_wedge.py",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Thickness is in original input units for normal/meshlib and in normalized units for normalized. These are new preprocessing runs, not recovered historical settings.")
    parser.add_argument("--method", choices=tuple(SCRIPTS), default="normalized")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True, help="A new or empty directory")
    parser.add_argument("--thickness", type=float, required=True)
    parser.add_argument("--smooth-iters", type=int, default=3)
    args = parser.parse_args()
    source = args.input.resolve()
    output = args.output_dir.resolve()
    if not source.is_file():
        parser.error(f"Input is missing: {source}. Restore assets first.")
    if args.thickness <= 0 or args.smooth_iters < 0:
        parser.error("Thickness must be positive and smooth-iters nonnegative.")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error(f"Output must be new or empty: {output}")
    output.mkdir(parents=True, exist_ok=True)
    script = ROOT / SCRIPTS[args.method]
    spec = importlib.util.spec_from_file_location("migrated_preprocess", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cfg = dict(module.CONFIG)
    wedge = output / "training_input_layer.vtk"
    cfg["thickness"] = args.thickness
    if args.method == "meshlib":
        cfg.update(input_surface=str(source), output_wedge_vtk=str(wedge), pre_normal_smooth_iters=args.smooth_iters)
        # All optional debug outputs stay with this new run.
        for key in ("offset_surface_output", "offset_surface_vtk_output", "collision_log_csv", "collision_points_vtk_output"):
            if cfg.get(key):
                cfg[key] = str(output / Path(cfg[key]).name)
        module.run(cfg)
    else:
        cfg.update(input_file=str(source), output_file=str(wedge), smooth_iters=args.smooth_iters)
        surface = module.load_vtk_surface(str(source))
        if args.method == "normalized":
            center, scale = module.normalize_polydata_by_bbox(surface)
            cfg["normalization_output"] = str(output / "normalization_scale.json")
            module.save_normalization_metadata(cfg["normalization_output"], center, scale)
        normals, triangles = module.compute_area_weighted_normals(surface)
        if args.smooth_iters:
            normals = module.smooth_vertex_normals(normals, triangles, iterations=args.smooth_iters)
        grid = module.extrude_boundary_layer(surface, normals, args.thickness)
        module.save_vtk_unstructured(grid, str(wedge))
    if not wedge.is_file() or not wedge.stat().st_size:
        raise RuntimeError("Preprocessor did not produce the expected WEDGE file.")
    (output / "preprocess_config.json").write_text(json.dumps({"method": args.method, "source_script": SCRIPTS[args.method], "config": cfg, "note": "New run; settings are not evidence of historical preprocessing parameters."}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Created: {wedge}")


if __name__ == "__main__":
    main()
