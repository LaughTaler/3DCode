import os

import numpy as np
import meshlib.mrmeshpy as mr

try:
    import pyvista as pv
except ImportError:
    pv = None


# =============================================================================
# User configuration
# =============================================================================
CONFIG = {
    # Input triangular surface mesh. MeshLib detects the format by extension.
    # Common choices: .stl, .obj, .ply, .off, .ctm, .mrmesh.
    "input_surface": "E:/ProjectCode/codePY/mesh_model_train/train_data/Plane001_update_cf_rmbox.pls.vtk",

    # Output VTK UnstructuredGrid. The file is written as legacy ASCII VTK and
    # contains only VTK_WEDGE cells.
    "output_wedge_vtk": "pl001.vtk",

    # Optional debug exports.
    "save_offset_surface": True,
    "offset_surface_output": "offset_surface_debug.stl",

    # Offset distance used by MeshLib to create the reference iso-surface.
    "thickness": 65,

    # If True, reverse area-weighted input vertex normals before ray projection.
    # Use this if most rays miss because the input face orientation is inward.
    "flip_normals": False,

    # MeshLib offset settings.
    # If voxel_size is None, the script calls mr.suggestVoxelSize().
    "voxel_size": None,
    "target_voxels": 5_000_000,
    "sign_detection_mode": "HoleWindingRule",
    "offset_mode": "Standard",

    # Ray projection settings.
    # ray_end_factor=3 means each ray searches intersections up to 3*thickness.
    "ray_start_factor": 1e-5,
    "ray_end_factor": 3.0,

    # Fallback closest projection from x + thickness*n to the offset surface.
    # The fallback is accepted only if its distance from the expected point is
    # below fallback_max_dist_ratio * thickness and its direction is not too far
    # from the original normal.
    "use_closest_projection_fallback": True,
    "fallback_max_dist_ratio": 0.75,
    "fallback_min_normal_dot": 0.25,

    # Final fallback if both ray projection and closest projection fail.
    # Keeping this True makes the script always produce a WEDGE mesh, but the
    # printed statistics will report how many raw-normal fallback points exist.
    "allow_raw_normal_fallback": True,

    # WEDGE quality report threshold. This does not delete cells; it only reports
    # how many generated prisms have small or negative signed volume.
    "min_prism_volume": 1e-12,
}
# =============================================================================


SIGN_DETECTION_MODES = {
    "Unsigned": mr.SignDetectionMode.Unsigned,
    "OpenVDB": mr.SignDetectionMode.OpenVDB,
    "ProjectionNormal": mr.SignDetectionMode.ProjectionNormal,
    "WindingRule": mr.SignDetectionMode.WindingRule,
    "HoleWindingRule": mr.SignDetectionMode.HoleWindingRule,
}

OFFSET_MODES = {
    "Smooth": mr.GeneralOffsetParametersMode.Smooth,
    "Standard": mr.GeneralOffsetParametersMode.Standard,
    "Sharpening": mr.GeneralOffsetParametersMode.Sharpening,
}


def vec3_to_np(v):
    return np.array([v.x, v.y, v.z], dtype=np.float64)


def np_to_vec3(p):
    return mr.Vector3f(float(p[0]), float(p[1]), float(p[2]))


def normalize_vectors(vectors):
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    lengths[lengths < 1e-12] = 1.0
    return vectors / lengths


def mesh_to_numpy(mesh):
    topology = mesh.topology
    points_obj = mesh.points

    num_points = points_obj.size()
    points = np.empty((num_points, 3), dtype=np.float64)
    for i in range(num_points):
        points[i] = vec3_to_np(points_obj[mr.VertId(i)])

    triangles = []
    for tri in topology.getAllTriVerts():
        triangles.append([int(tri[0]), int(tri[1]), int(tri[2])])

    if not triangles:
        raise ValueError("Input mesh has no triangular faces.")

    return points, np.asarray(triangles, dtype=np.int64)


def numpy_to_meshlib_mesh(points, faces):
    vert_coords = mr.VertCoords(len(points))
    for i, point in enumerate(points):
        vert_coords[mr.VertId(i)] = np_to_vec3(point)

    triangulation = mr.Triangulation(len(faces))
    for i, face in enumerate(faces):
        tri = mr.std_array_Id_VertTag_3()
        tri[0] = mr.VertId(int(face[0]))
        tri[1] = mr.VertId(int(face[1]))
        tri[2] = mr.VertId(int(face[2]))
        triangulation[mr.FaceId(i)] = tri

    return mr.Mesh.fromTriangles(vert_coords, triangulation)


def load_vtk_surface_with_pyvista(path):
    if pv is None:
        raise ImportError(
            "VTK surface input requires pyvista and vtk. "
            "Install them with: python -m pip install pyvista vtk"
        )

    grid = pv.read(path)
    if not isinstance(grid, pv.PolyData):
        grid = grid.extract_surface()

    if not grid.is_all_triangles:
        grid = grid.triangulate()

    grid = grid.clean()

    points = np.asarray(grid.points, dtype=np.float64)
    faces = np.asarray(grid.faces.reshape(-1, 4)[:, 1:], dtype=np.int64)

    if len(points) == 0 or len(faces) == 0:
        raise ValueError(f"VTK surface has no usable triangles: {path}")

    return numpy_to_meshlib_mesh(points, faces)


def load_surface_mesh(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".vtk":
        return load_vtk_surface_with_pyvista(path)
    return mr.loadMesh(path)


def compute_area_weighted_vertex_normals(points, faces, flip=False):
    normals = np.zeros_like(points, dtype=np.float64)

    p0 = points[faces[:, 0]]
    p1 = points[faces[:, 1]]
    p2 = points[faces[:, 2]]
    face_normals = np.cross(p1 - p0, p2 - p0)

    np.add.at(normals, faces[:, 0], face_normals)
    np.add.at(normals, faces[:, 1], face_normals)
    np.add.at(normals, faces[:, 2], face_normals)

    normals = normalize_vectors(normals)
    if flip:
        normals *= -1.0
    return normals


def build_offset_surface(mesh, thickness, cfg):
    mesh_part = mr.MeshPart(mesh)
    params = mr.GeneralOffsetParameters()
    params.signDetectionMode = SIGN_DETECTION_MODES[cfg["sign_detection_mode"]]
    params.mode = OFFSET_MODES[cfg["offset_mode"]]

    if cfg["voxel_size"] is None:
        params.voxelSize = mr.suggestVoxelSize(mesh_part, float(cfg["target_voxels"]))
    else:
        params.voxelSize = float(cfg["voxel_size"])

    print(f"MeshLib offset voxelSize: {params.voxelSize:g}")
    return mr.generalOffsetMesh(mesh_part, float(thickness), params)


def ray_project_point(offset_mesh_part, point, normal, thickness, cfg):
    line = mr.Line3f(np_to_vec3(point), np_to_vec3(normal))
    ray_start = max(float(thickness) * float(cfg["ray_start_factor"]), 1e-9)
    ray_end = max(float(thickness) * float(cfg["ray_end_factor"]), ray_start * 10.0)

    hit = mr.rayMeshIntersect(
        offset_mesh_part,
        line,
        rayStart=ray_start,
        rayEnd=ray_end,
        closestIntersect=True,
    )
    if hit:
        return vec3_to_np(hit.proj.point), "ray"

    return None, "miss"


def closest_projection_fallback(offset_mesh_part, point, normal, thickness, cfg):
    expected = point + thickness * normal
    proj = mr.findProjection(np_to_vec3(expected), offset_mesh_part)
    if not proj:
        return None, "closest-miss"

    projected = vec3_to_np(proj.proj.point)
    from_inner = projected - point
    dist = np.linalg.norm(from_inner)
    if dist < 1e-12:
        return None, "closest-zero"

    expected_error = np.linalg.norm(projected - expected)
    if expected_error > abs(thickness) * float(cfg["fallback_max_dist_ratio"]):
        return None, "closest-too-far"

    direction_dot = float(np.dot(from_inner / dist, normal))
    if direction_dot < float(cfg["fallback_min_normal_dot"]):
        return None, "closest-bad-angle"

    return projected, "closest"


def project_outer_vertices(offset_mesh, points, normals, thickness, cfg):
    offset_mesh_part = mr.MeshPart(offset_mesh)

    outer = np.empty_like(points)
    labels = []

    for i, (point, normal) in enumerate(zip(points, normals)):
        projected, label = ray_project_point(offset_mesh_part, point, normal, thickness, cfg)

        if projected is None and cfg["use_closest_projection_fallback"]:
            projected, label = closest_projection_fallback(
                offset_mesh_part,
                point,
                normal,
                thickness,
                cfg,
            )

        if projected is None:
            if not cfg["allow_raw_normal_fallback"]:
                raise RuntimeError(f"Projection failed for vertex {i}: {label}")
            projected = point + thickness * normal
            label = "raw-normal"

        outer[i] = projected
        labels.append(label)

    return outer, labels


def prism_signed_volume(p0, p1, p2, p3, p4, p5):
    def tet6(a, b, c, d):
        return float(np.dot(d - a, np.cross(b - a, c - a)))

    # One standard tetrahedral decomposition of a triangular prism.
    return (
        tet6(p0, p1, p2, p5)
        + tet6(p0, p1, p5, p4)
        + tet6(p0, p4, p5, p3)
    ) / 6.0


def build_wedges(faces, num_inner_points):
    wedges = np.empty((len(faces), 6), dtype=np.int64)
    wedges[:, 0:3] = faces
    wedges[:, 3:6] = faces + num_inner_points
    return wedges


def write_legacy_vtk_wedges(path, points, wedges, labels=None):
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("# vtk DataFile Version 3.0\n")
        f.write("MeshLib offset-projection WEDGE boundary layer\n")
        f.write("ASCII\n")
        f.write("DATASET UNSTRUCTURED_GRID\n")
        f.write(f"POINTS {len(points)} float\n")
        for p in points:
            f.write(f"{p[0]:.9g} {p[1]:.9g} {p[2]:.9g}\n")

        f.write(f"CELLS {len(wedges)} {len(wedges) * 7}\n")
        for w in wedges:
            f.write(f"6 {w[0]} {w[1]} {w[2]} {w[3]} {w[4]} {w[5]}\n")

        f.write(f"CELL_TYPES {len(wedges)}\n")
        for _ in wedges:
            f.write("13\n")

        if labels is not None:
            # Store per-point projection method for outer points:
            # 0=inner point, 1=ray, 2=closest, 3=raw-normal, -1=other/failure label.
            label_to_code = {"ray": 1, "closest": 2, "raw-normal": 3}
            codes = np.zeros(len(points), dtype=np.int32)
            n_inner = len(labels)
            outer_codes = [label_to_code.get(label, -1) for label in labels]
            codes[n_inner:] = outer_codes

            f.write(f"POINT_DATA {len(points)}\n")
            f.write("SCALARS projection_method int 1\n")
            f.write("LOOKUP_TABLE default\n")
            for code in codes:
                f.write(f"{int(code)}\n")


def report_projection_labels(labels):
    counts = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1

    print("Projection method counts:")
    for label in sorted(counts):
        print(f"  {label}: {counts[label]}")


def report_prism_quality(points, wedges, min_volume):
    bad = 0
    min_seen = None

    for w in wedges:
        p = points[w]
        volume = prism_signed_volume(*p)
        min_seen = volume if min_seen is None else min(min_seen, volume)
        if volume <= min_volume:
            bad += 1

    print(f"Prism min signed volume: {min_seen:.9g}")
    print(f"Prisms with volume <= {min_volume:g}: {bad}/{len(wedges)}")


def run(cfg):
    if not os.path.exists(cfg["input_surface"]):
        raise FileNotFoundError(cfg["input_surface"])

    print(f"Loading input surface: {cfg['input_surface']}")
    inner_mesh = load_surface_mesh(cfg["input_surface"])
    inner_points, inner_faces = mesh_to_numpy(inner_mesh)
    print(f"Input vertices: {len(inner_points)}")
    print(f"Input triangles: {len(inner_faces)}")

    normals = compute_area_weighted_vertex_normals(
        inner_points,
        inner_faces,
        flip=cfg["flip_normals"],
    )

    print("Building MeshLib offset reference surface...")
    offset_mesh = build_offset_surface(inner_mesh, cfg["thickness"], cfg)

    if cfg["save_offset_surface"]:
        print(f"Saving offset debug surface: {cfg['offset_surface_output']}")
        mr.saveMesh(offset_mesh, cfg["offset_surface_output"])

    print("Projecting inner vertices onto the offset surface...")
    outer_points, labels = project_outer_vertices(
        offset_mesh,
        inner_points,
        normals,
        float(cfg["thickness"]),
        cfg,
    )
    report_projection_labels(labels)

    all_points = np.vstack([inner_points, outer_points])
    wedges = build_wedges(inner_faces, len(inner_points))

    report_prism_quality(all_points, wedges, float(cfg["min_prism_volume"]))

    print(f"Writing WEDGE VTK: {cfg['output_wedge_vtk']}")
    write_legacy_vtk_wedges(cfg["output_wedge_vtk"], all_points, wedges, labels)
    print("Done.")


if __name__ == "__main__":
    run(CONFIG)
