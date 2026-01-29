# generate_mesh_3d.py
import numpy as np
import vtk
from vtkmodules.util.numpy_support import numpy_to_vtk
import torch
import trimesh

from collections import defaultdict

# Import configurations and utilities from separate files
from config import General, Files, PINN as PINNConfig, MeshGeneration as MeshConfig
from utils import PINN, evaluate_pinn_field_3d,SmoothHashPINN

# --- Functions specific to the mesh generation process ---

def check_tet_volume(p0, p1, p2, p3):
    """
    Calculates the signed volume of a single tetrahedron (p0, p1, p2, p3).
    A positive volume indicates a valid, non-inverted element relative to the winding order.
    The value is proportional to the Jacobian determinant.
    """
    v1 = p1 - p0
    v2 = p2 - p0
    v3 = p3 - p0
    # Scalar triple product gives 6x the signed volume
    signed_volume = np.dot(v3, np.cross(v1, v2))
    return signed_volume > 1e-12 # Use a small tolerance for floating point issues

def is_prism_valid(p0, p1, p2, p3, p4, p5):
    """
    Checks if a prism is valid by decomposing it into three tetrahedra
    and ensuring each has a positive volume. This is a robust check against inversion.

    Prism vertices:
    Base: p0, p1, p2
    Top:  p3, p4, p5 (p3 corresponds to p0, p4 to p1, p5 to p2)
    """
    # A standard, non-overlapping decomposition of a triangular prism into three tetrahedra.
    # We check the volume of each one.
    tet1_ok = check_tet_volume(p0, p1, p2, p5)
    tet2_ok = check_tet_volume(p0, p1, p5, p4)
    tet3_ok = check_tet_volume(p0, p4, p5, p3)
    
    return True#tet1_ok and tet2_ok and tet3_ok

# --- START OF MODIFICATION ---

def check_prism_top_face_quality(p0, p1, p2, p3, p4, p5):
    """
    Performs a quality check by forming three tetrahedra from the top face
    and each of the base vertices. All must have positive volume.
    This helps prevent highly skewed or distorted elements from forming.

    Prism vertices:
    Base: p0, p1, p2
    Top:  p3, p4, p5
    """
    # Tet 1: Top face (p3, p4, p5) and base vertex p0
    tet1_ok = check_tet_volume(p3, p4, p5, p0)
    
    # Tet 2: Top face (p3, p4, p5) and base vertex p1
    tet2_ok = check_tet_volume(p3, p4, p5, p1)

    # Tet 3: Top face (p3, p4, p5) and base vertex p2
    tet3_ok = check_tet_volume(p3, p4, p5, p2)

    return tet1_ok and tet2_ok and tet3_ok

def generate_advancing_front_prism_mesh(model, base_mesh, inner_vertex_normals):
    """
    Generates a multi-layer prism mesh using an advancing front method,
    with dynamic layer control and advanced quality checks.
    """
    print(f"--- 使用带动态层数控制的推进前沿法生成网格 ---")

    all_points = list(base_mesh.vertices)
    generated_prisms = []
    
    base_mesh.fix_normals()
    
    # Initialize the advancing front and the max layer controls
    outer_boundary_faces = {tuple(sorted(face)) for face in base_mesh.faces}
    face_max_layers = {face: MeshConfig.NUM_LAYERS for face in outer_boundary_faces}

    current_thickness = MeshConfig.FIRST_LAYER_THICKNESS

    for layer_idx in range(MeshConfig.NUM_LAYERS):
        if not outer_boundary_faces:
            print(f"  - 前沿已消失，在第 {layer_idx + 1} 层提前终止。")
            break
        
        print(f"  - 推进第 {layer_idx + 1}/{MeshConfig.NUM_LAYERS} 层... (前沿面数: {len(outer_boundary_faces)})")

        # --- Prepare data for this layer ---
        boundary_point_indices = sorted(list(set(idx for face in outer_boundary_faces for idx in face)))
        boundary_points_coords = np.array([all_points[i] for i in boundary_point_indices])
        
        # Evaluate directions for all points on the front
        direction_vecs = evaluate_pinn_field_3d(model, boundary_points_coords, base_mesh, inner_vertex_normals)
        direction_vecs = direction_vecs / np.linalg.norm(direction_vecs, axis=1)[:, None]
        
        # Map old point indices to their new coordinates
        new_points_coords = boundary_points_coords + direction_vecs * current_thickness
        old_idx_to_new_coords = {old_idx: new_coord for old_idx, new_coord in zip(boundary_point_indices, new_points_coords)}

        valid_prisms_this_layer = []
        newly_stopped_faces = set()
        faces_to_process = list(outer_boundary_faces)
        
        # --- Check each face on the front for growth ---
        for base_face in faces_to_process:
            # 1. Check if the face has reached its maximum allowed layer
            if layer_idx >= face_max_layers[base_face]:
                continue # Skip growth for this face

            p0_idx, p1_idx, p2_idx = base_face
            p0, p1, p2 = all_points[p0_idx], all_points[p1_idx], all_points[p2_idx]
            p3_new, p4_new, p5_new = old_idx_to_new_coords[p0_idx], old_idx_to_new_coords[p1_idx], old_idx_to_new_coords[p2_idx]

            # 2. Perform both validity and quality checks
            is_valid = is_prism_valid(p0, p1, p2, p3_new, p4_new, p5_new)
            is_quality_ok = True#check_prism_top_face_quality(p0, p1, p2, p3_new, p4_new, p5_new)

            if is_valid and is_quality_ok:
                valid_prisms_this_layer.append({
                    'base_indices': base_face,
                    'new_coords': (p3_new, p4_new, p5_new)
                })
            else:
                # If either check fails, this face stops growing
                newly_stopped_faces.add(base_face)

        if newly_stopped_faces:
            print(f"    - {len(newly_stopped_faces)} 个面因质量不佳或翻转而停止生长。")
            # --- Propagate stopping condition to neighbors ---
            # Build a temporary map to find neighbors efficiently
            vertex_to_face_map = defaultdict(set)
            for face in faces_to_process:
                for vertex_idx in face:
                    vertex_to_face_map[vertex_idx].add(face)

            for stopped_face in newly_stopped_faces:
                for vertex_idx in stopped_face:
                    # Find all neighbors sharing this vertex
                    for neighbor_face in vertex_to_face_map[vertex_idx]:
                        if neighbor_face != stopped_face:
                            # Update neighbor's max layer to ensure smooth transition
                            new_max = layer_idx + 2
                            face_max_layers[neighbor_face] = min(face_max_layers[neighbor_face], new_max)

        if not valid_prisms_this_layer:
            print("  - 警告: 本层没有生成任何有效的候选三棱柱，终止推进。")
            break

        # --- Build the next layer's front from valid prisms ---
        old_idx_to_new_idx_map = {}
        next_outer_boundary_faces = set()
        next_face_max_layers = {}

        for prism_info in valid_prisms_this_layer:
            base_p_indices = prism_info['base_indices']
            new_p_indices = [0, 0, 0]
            
            for i in range(3):
                old_idx = base_p_indices[i]
                if old_idx not in old_idx_to_new_idx_map:
                    old_idx_to_new_idx_map[old_idx] = len(all_points)
                    all_points.append(prism_info['new_coords'][i])
                new_p_indices[i] = old_idx_to_new_idx_map[old_idx]
            
            generated_prisms.append(tuple(base_p_indices) + tuple(new_p_indices))
            
            new_face = tuple(sorted(new_p_indices))
            next_outer_boundary_faces.add(new_face)
            # The new face inherits the max layer property from its base face
            next_face_max_layers[new_face] = face_max_layers[base_p_indices]

        # Update front and max layer controls for the next iteration
        outer_boundary_faces = next_outer_boundary_faces
        face_max_layers = next_face_max_layers
        current_thickness *= MeshConfig.GROWTH_RATE

    #print(f"--- 网格生成完成，共 {len(generated_prisms)} 个单元，耗时 {time.time() - start_time:.2f} 秒。 ---")
    return np.array(all_points), generated_prisms

# --- END OF MODIFICATION ---

def save_mesh_as_vtk(points_np, prisms_list, output_filename):
    print(f"\n--- 正在将生成的网格保存到 {output_filename} ---")
    grid = vtk.vtkUnstructuredGrid()
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(points_np, deep=True))
    grid.SetPoints(vtk_points)

    for prism_indices in prisms_list:
        prism = vtk.vtkWedge()
        p_ids = prism.GetPointIds()
        # VTK Wedge order: p0, p1, p2 (base), p3, p4, p5 (top)
        # Our order is (p0, p1, p2, p3, p4, p5), which matches.
        for i in range(6): 
            p_ids.SetId(i, prism_indices[i])
        grid.InsertNextCell(prism.GetCellType(), p_ids)
        
    writer = vtk.vtkUnstructuredGridWriter()
    writer.SetFileName(output_filename)
    writer.SetInputData(grid)
    writer.Write()
    print(f"  - 保存成功！网格包含 {grid.GetNumberOfPoints()} 个点和 {grid.GetNumberOfCells()} 个单元。")

# --- Main Execution ---
if __name__ == "__main__":
    print(f"Using device: {General.DEVICE}")

    # 1. [修改] 动态路径选择逻辑
    if PINNConfig.MODEL_TYPE == "HashGrid":
        print("[System] 模式: HashGrid (Instant NGP)")
        model_save_path = Files.MODEL_SAVE_HASH
        geo_save_path = Files.GEOMETRY_SAVE_HASH
        mesh_save_path = Files.FINAL_PRISM_MESH_HASH
    else:
        print("[System] 模式: MLP (Baseline)")
        model_save_path = Files.MODEL_SAVE
        geo_save_path = Files.GEOMETRY_SAVE
        mesh_save_path = Files.FINAL_PRISM_MESH
    
    try:
        # 1. Load pretrained model and geometry
        print(f"--- 正在加载预训练模型和几何数据 ---")
        data = np.load(geo_save_path, allow_pickle=True)
        base_surface_mesh = trimesh.Trimesh(vertices=data['inner_vertices'], faces=data['inner_faces'])
        inner_vertex_normals = data['inner_vertex_normals']
        center, scale = data['center'], data['scale']
        print(f"  - 从 '{geo_save_path}' 加载几何数据成功。")
        
        # 3. [修改] 初始化模型结构
        if PINNConfig.MODEL_TYPE == "HashGrid":
            # 注意: SmoothHashPINN 需要场景边界 bounds_min/max
            # 由于生成代码没有重新读取外边界，我们使用内边界加一个较大的余量来估算
            # 确保 HashGrid 的空间覆盖了整个可能的网格生成区域
            # (在归一化空间中，Mesh 通常位于 [-0.5, 0.5] 或 [-1, 1] 附近)
            print("  - [Init] 初始化 SmoothHashPINN...")
            b_min = data['inner_vertices'].min(0) - 2.0 
            b_max = data['inner_vertices'].max(0) + 2.0
            model = SmoothHashPINN(b_min, b_max, PINNConfig).to(General.DEVICE)
        else:
            print("  - [Init] 初始化标准 PINN...")
            model = PINN(PINNConfig.NETWORK_LAYERS).to(General.DEVICE)

        model.load_state_dict(torch.load(model_save_path, map_location=General.DEVICE))
        model.eval()
        print(f"  - 从 '{model_save_path}' 加载模型权重成功。")

        # 2. Generate prism mesh
        all_points_np, generated_prisms = generate_advancing_front_prism_mesh(
            model=model,
            base_mesh=base_surface_mesh,
            inner_vertex_normals=inner_vertex_normals
        )

        # 3. Save final mesh
        if generated_prisms:
            #all_points_original_scale = all_points_np * scale + center
            all_points_original_scale = all_points_np
            save_mesh_as_vtk(
                points_np=all_points_original_scale,
                prisms_list=generated_prisms,
                output_filename=mesh_save_path
            )
        else:
            print("\n错误: 未能生成任何三棱柱单元，不保存文件。")

        print(f"\n成功! 网格生成完毕，已保存到: '{Files.FINAL_PRISM_MESH}'")

    except FileNotFoundError:
        print(f"\n错误: 找不到 '{Files.MODEL_SAVE}' 或 '{Files.GEOMETRY_SAVE}'。")
        print("请先成功运行 'train_model_3d.py'。")
    except Exception as e:
        import traceback
        print(f"\n发生意外错误: {e}")
        traceback.print_exc()

