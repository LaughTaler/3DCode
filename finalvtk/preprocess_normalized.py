import json
import os
import sys

import numpy as np
import vtk
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy


# =============================================================================
# User configuration
# =============================================================================
CONFIG = {
    # Input VTK surface mesh. Volume/unstructured inputs are accepted; the script
    # extracts their surface first.
    "input_file": "E:/ProjectCode/codePY/mesh_model_train/3d/finalvtk/Plane001_update_cf_rmbox.pls.vtk",

    # Output normalized WEDGE boundary-layer mesh.
    "output_file": "pl001_n.vtk",

    # Output normalization metadata. It stores center and scale so coordinates
    # can be restored by: original = normalized * scale + center.
    "normalization_output": "normalization_scale.json",

    # Boundary-layer thickness in normalized coordinates.
    # If you want a physical thickness T in original coordinates, set this to
    # T / printed_scale.
    # "thickness": 0.011,
    "thickness": 0.003,

    # Normal smoothing iterations. 0 disables smoothing.
    "smooth_iters": 3,
}
# =============================================================================


def load_vtk_surface(filepath):
    if not os.path.exists(filepath):
        print(f"Error: file not found: {filepath}")
        sys.exit(1)

    print(f"Reading input: {filepath}")
    reader = vtk.vtkDataSetReader()
    reader.SetFileName(filepath)
    reader.Update()

    geometry_filter = vtk.vtkGeometryFilter()
    geometry_filter.SetInputData(reader.GetOutput())
    geometry_filter.Update()

    triangle_filter = vtk.vtkTriangleFilter()
    triangle_filter.SetInputData(geometry_filter.GetOutput())
    triangle_filter.Update()

    clean_filter = vtk.vtkCleanPolyData()
    clean_filter.SetInputData(triangle_filter.GetOutput())
    clean_filter.Update()

    return clean_filter.GetOutput()


def get_triangles_from_polydata(polydata):
    cells = vtk_to_numpy(polydata.GetPolys().GetData())

    try:
        return cells.reshape(-1, 4)[:, 1:].astype(np.int64)
    except ValueError:
        triangles = []
        idx = 0
        while idx < len(cells):
            n = int(cells[idx])
            if n == 3:
                triangles.append(cells[idx + 1: idx + 4])
            idx += n + 1
        return np.asarray(triangles, dtype=np.int64)


def set_polydata_points(polydata, points):
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(points, deep=True))
    polydata.SetPoints(vtk_points)
    polydata.Modified()


def normalize_polydata_by_bbox(polydata):
    points = vtk_to_numpy(polydata.GetPoints().GetData()).astype(np.float64)
    bbox_min = points.min(axis=0)
    bbox_max = points.max(axis=0)
    center = 0.5 * (bbox_min + bbox_max)
    scale = float(np.linalg.norm(bbox_max - bbox_min))

    if scale < 1e-12:
        raise ValueError("Input surface has near-zero bounding-box diagonal.")

    normalized_points = (points - center) / scale
    set_polydata_points(polydata, normalized_points)

    print("Bounding-box normalization:")
    print(f"  bbox_min: {bbox_min.tolist()}")
    print(f"  bbox_max: {bbox_max.tolist()}")
    print(f"  center:   {center.tolist()}")
    print(f"  scale:    {scale:.12g}")

    return center, scale


def save_normalization_metadata(path, center, scale):
    metadata = {
        "center": [float(v) for v in center],
        "scale": float(scale),
        "restore_formula": "original = normalized * scale + center",
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"Saved normalization metadata: {path}")


def compute_area_weighted_normals(polydata):
    print("Computing area-weighted vertex normals...")
    points = vtk_to_numpy(polydata.GetPoints().GetData()).astype(np.float64)
    triangles = get_triangles_from_polydata(polydata)

    point_normals = np.zeros_like(points)

    p0 = points[triangles[:, 0]]
    p1 = points[triangles[:, 1]]
    p2 = points[triangles[:, 2]]
    face_weighted_normals = np.cross(p1 - p0, p2 - p0)

    np.add.at(point_normals, triangles[:, 0], face_weighted_normals)
    np.add.at(point_normals, triangles[:, 1], face_weighted_normals)
    np.add.at(point_normals, triangles[:, 2], face_weighted_normals)

    norms = np.linalg.norm(point_normals, axis=1, keepdims=True)
    norms[norms < 1e-12] = 1.0
    point_normals /= norms

    return point_normals, triangles


def smooth_vertex_normals(current_normals, triangles, iterations=1):
    if iterations <= 0:
        return current_normals

    print(f"Smoothing vertex normals: iterations={iterations}")
    smoothed = current_normals.copy()

    for i in range(iterations):
        neighbor_sum = np.zeros_like(smoothed)

        np.add.at(neighbor_sum, triangles[:, 0], smoothed[triangles[:, 1]])
        np.add.at(neighbor_sum, triangles[:, 0], smoothed[triangles[:, 2]])
        np.add.at(neighbor_sum, triangles[:, 1], smoothed[triangles[:, 0]])
        np.add.at(neighbor_sum, triangles[:, 1], smoothed[triangles[:, 2]])
        np.add.at(neighbor_sum, triangles[:, 2], smoothed[triangles[:, 0]])
        np.add.at(neighbor_sum, triangles[:, 2], smoothed[triangles[:, 1]])

        smoothed = smoothed + 0.5 * neighbor_sum
        norms = np.linalg.norm(smoothed, axis=1, keepdims=True)
        norms[norms < 1e-12] = 1.0
        smoothed /= norms
        print(f"  finished smoothing pass {i + 1}")

    return smoothed


def extrude_boundary_layer(polydata, normals, thickness):
    print(f"Generating WEDGE boundary layer, normalized thickness={thickness}")

    points_old = vtk_to_numpy(polydata.GetPoints().GetData()).astype(np.float64)
    num_points = len(points_old)
    points_new = points_old + normals * float(thickness)
    all_points = np.vstack([points_old, points_new])

    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(all_points, deep=True))

    triangles = get_triangles_from_polydata(polydata)
    num_cells = len(triangles)

    ugrid = vtk.vtkUnstructuredGrid()
    ugrid.SetPoints(vtk_points)

    conn_array = np.zeros((num_cells, 7), dtype=np.int64)
    conn_array[:, 0] = 6
    conn_array[:, 1:4] = triangles
    conn_array[:, 4:7] = triangles + num_points

    cell_data = numpy_to_vtk(conn_array.ravel(), deep=True, array_type=vtk.VTK_ID_TYPE)
    cell_array = vtk.vtkCellArray()
    cell_array.SetCells(num_cells, cell_data)
    ugrid.SetCells(vtk.VTK_WEDGE, cell_array)

    all_normals = np.vstack([normals, normals])
    vtk_normals = numpy_to_vtk(all_normals, deep=True)
    vtk_normals.SetName("SmoothNormals")
    ugrid.GetPointData().SetNormals(vtk_normals)

    region = np.hstack([
        np.zeros(num_points, dtype=np.int32),
        np.ones(num_points, dtype=np.int32),
    ])
    vtk_region = numpy_to_vtk(region, deep=True)
    vtk_region.SetName("region")
    ugrid.GetPointData().AddArray(vtk_region)

    return ugrid


def save_vtk_unstructured(ugrid, filepath):
    print(f"Saving result: {filepath}")
    writer = vtk.vtkUnstructuredGridWriter()
    writer.SetFileName(filepath)
    writer.SetInputData(ugrid)
    writer.SetFileTypeToBinary()
    if writer.Write() != 1:
        raise RuntimeError(f"Failed to write VTK file: {filepath}")


if __name__ == "__main__":
    try:
        surface_mesh = load_vtk_surface(CONFIG["input_file"])

        center, scale = normalize_polydata_by_bbox(surface_mesh)
        save_normalization_metadata(CONFIG["normalization_output"], center, scale)

        normals, triangles = compute_area_weighted_normals(surface_mesh)

        if CONFIG["smooth_iters"] > 0:
            normals = smooth_vertex_normals(
                normals,
                triangles,
                iterations=CONFIG["smooth_iters"],
            )
        else:
            print("Normal smoothing disabled.")

        boundary_layer_mesh = extrude_boundary_layer(
            surface_mesh,
            normals,
            CONFIG["thickness"],
        )

        save_vtk_unstructured(boundary_layer_mesh, CONFIG["output_file"])
        print("Done.")

    except Exception as exc:
        import traceback

        traceback.print_exc()
        print(f"Error: {exc}")
