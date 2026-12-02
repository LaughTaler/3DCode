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

# def check_tet_volume(p0, p1, p2, p3):
#     """
#     Calculates the signed volume of a single tetrahedron (p0, p1, p2, p3).
#     A positive volume indicates a valid, non-inverted element relative to the winding order.
#     The value is proportional to the Jacobian determinant.
#     """
#     v1 = p1 - p0
#     v2 = p2 - p0
#     v3 = p3 - p0
#     # Scalar triple product gives 6x the signed volume
#     signed_volume = np.dot(v3, np.cross(v1, v2))
#     return abs(signed_volume) > 1e-18 #1e-12 # Use a small tolerance for floating point issues

# def is_prism_valid(p0, p1, p2, p3, p4, p5):
#     """
#     Checks if a prism is valid by decomposing it into three tetrahedra
#     and ensuring each has a positive volume. This is a robust check against inversion.

#     Prism vertices:
#     Base: p0, p1, p2
#     Top:  p3, p4, p5 (p3 corresponds to p0, p4 to p1, p5 to p2)
#     """
#     # A standard, non-overlapping decomposition of a triangular prism into three tetrahedra.
#     # We check the volume of each one.
#     tet1_ok = check_tet_volume(p0, p1, p2, p5)
#     tet2_ok = check_tet_volume(p0, p1, p5, p4)
#     tet3_ok = check_tet_volume(p0, p4, p5, p3)
    
#     return tet1_ok and tet2_ok and tet3_ok
#     return true

# # --- START OF MODIFICATION ---

# def check_prism_top_face_quality(p0, p1, p2, p3, p4, p5):
#     """
#     Performs a quality check by forming three tetrahedra from the top face
#     and each of the base vertices. All must have positive volume.
#     This helps prevent highly skewed or distorted elements from forming.

#     Prism vertices:
#     Base: p0, p1, p2
#     Top:  p3, p4, p5
#     """
#     # Tet 1: Top face (p3, p4, p5) and base vertex p0
#     tet1_ok = check_tet_volume(p3, p4, p5, p0)
    
#     # Tet 2: Top face (p3, p4, p5) and base vertex p1
#     tet2_ok = check_tet_volume(p3, p4, p5, p1)

#     # Tet 3: Top face (p3, p4, p5) and base vertex p2
#     tet3_ok = check_tet_volume(p3, p4, p5, p2)

#     return tet1_ok and tet2_ok and tet3_ok


# #=================================另一个版本的四面体检测======================================
def check_tet_volume(p0, p1, p2, p3):
    """
    计算混合积 (6倍四面体体积)
    保留数学符号，不加 abs()
    """
    v1 = p1 - p0
    v2 = p2 - p0
    v3 = p3 - p0
    return np.dot(v3, np.cross(v1, v2))

def is_prism_valid(p0, p1, p2, p3, p4, p5):
    # 1. 计算底面法向与预期总体积
    base_normal = np.cross(p1 - p0, p2 - p0)
    growth_vec = p3 - p0
    expected_volume = np.dot(growth_vec, base_normal)
    
    # 检测：退化或完全没有向前生长
    if abs(expected_volume) < 1e-18:
        print(f"\n[Debug] is_prism_valid 拦截: 预期总体积接近 0 ({expected_volume:.3e})，底面退化或未生长。")
        print(f"  底面坐标: p0={p0}, p1={p1}, p2={p2}")
        print(f"  生长向量: p3-p0={growth_vec}")
        return False
        
    expected_sign = np.sign(expected_volume)
    dynamic_tol = abs(expected_volume) * 0.001 
    
    # 2. 分别计算构成三棱柱的 3 个四面体
    vol1 = check_tet_volume(p0, p1, p2, p5)
    vol2 = check_tet_volume(p0, p1, p5, p4)
    vol3 = check_tet_volume(p0, p4, p5, p3)
    
    # 3. 严格校验：符号一致，且绝对值大于动态阈值
    if expected_sign > 0:
        is_valid = (vol1 > dynamic_tol) and (vol2 > dynamic_tol) and (vol3 > dynamic_tol)
    else:
        is_valid = (vol1 < -dynamic_tol) and (vol2 < -dynamic_tol) and (vol3 < -dynamic_tol)

    # 如果不合格，输出 Debug 信息
    if not is_valid:
        print(f"\n[Debug] is_prism_valid 拦截: 检测到网格内部翻转/交叉或体积过小！")
        print(f"  预期符号: {expected_sign}, 预期体积: {expected_volume:.3e}, 动态阈值: {dynamic_tol:.3e}")
        print(f"  拆分四面体体积: vol1={vol1:.3e}, vol2={vol2:.3e}, vol3={vol3:.3e}")
        print(f"  发生异常的三棱柱坐标点:")
        print(f"    [底面] p0 = {np.array2string(p0, precision=6, floatmode='fixed')}")
        print(f"    [底面] p1 = {np.array2string(p1, precision=6, floatmode='fixed')}")
        print(f"    [底面] p2 = {np.array2string(p2, precision=6, floatmode='fixed')}")
        print(f"    [顶面] p3 = {np.array2string(p3, precision=6, floatmode='fixed')} (对应p0)")
        print(f"    [顶面] p4 = {np.array2string(p4, precision=6, floatmode='fixed')} (对应p1)")
        print(f"    [顶面] p5 = {np.array2string(p5, precision=6, floatmode='fixed')} (对应p2)")

    return is_valid

def check_prism_top_face_quality(p0, p1, p2, p3, p4, p5):
    """
    顶面质量检测，附带 Debug 输出
    """
    top_normal = np.cross(p4 - p3, p5 - p3)
    dir_to_base = p0 - p3
    expected_volume = np.dot(dir_to_base, top_normal)
    
    if abs(expected_volume) < 1e-18:
        print(f"\n[Debug] top_face_quality 拦截: 预期总体积接近 0 ({expected_volume:.3e})，顶面可能退化。")
        print(f"  顶面坐标: p3={p3}, p4={p4}, p5={p5}")
        return False
        
    expected_sign = np.sign(expected_volume)
    dynamic_tol = abs(expected_volume) * 0.001
    
    vol1 = check_tet_volume(p3, p4, p5, p0)
    vol2 = check_tet_volume(p3, p4, p5, p1)
    vol3 = check_tet_volume(p3, p4, p5, p2)
    
    if expected_sign > 0:
        is_valid = (vol1 > dynamic_tol) and (vol2 > dynamic_tol) and (vol3 > dynamic_tol)
    else:
        is_valid = (vol1 < -dynamic_tol) and (vol2 < -dynamic_tol) and (vol3 < -dynamic_tol)

    if not is_valid:
        print(f"\n[Debug] top_face_quality 拦截: 生成的顶面存在严重畸变或马鞍面现象！")
        print(f"  预期符号: {expected_sign}, 预期体积: {expected_volume:.3e}, 动态阈值: {dynamic_tol:.3e}")
        print(f"  反向四面体体积: vol1={vol1:.3e}, vol2={vol2:.3e}, vol3={vol3:.3e}")
        print(f"  发生异常的三棱柱坐标点:")
        print(f"    [底面] p0 = {np.array2string(p0, precision=6, floatmode='fixed')}")
        print(f"    [底面] p1 = {np.array2string(p1, precision=6, floatmode='fixed')}")
        print(f"    [底面] p2 = {np.array2string(p2, precision=6, floatmode='fixed')}")
        print(f"    [顶面] p3 = {np.array2string(p3, precision=6, floatmode='fixed')} (基准)")
        print(f"    [顶面] p4 = {np.array2string(p4, precision=6, floatmode='fixed')}")
        print(f"    [顶面] p5 = {np.array2string(p5, precision=6, floatmode='fixed')}")

    return is_valid

#============================================================================================



def generate_advancing_front_prism_mesh(model, base_mesh, inner_vertex_normals):
    """
    Generates a multi-layer prism mesh using an advancing front method,
    with dynamic layer control and advanced quality checks.
    """
    print(f"--- 使用带动态层数控制和相交检测的推进前沿法生成网格 ---")

    all_points = list(base_mesh.vertices)
    # 【新增】用于记录每个点的生长方向向量，初始点的向量设为对应的法向量或0
    all_vectors = [np.zeros(3) for _ in range(len(all_points))]
    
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

        # # ... (前面的代码不变) ...
        boundary_point_indices = sorted(list(set(idx for face in outer_boundary_faces for idx in face)))
        boundary_points_coords = np.array([all_points[i] for i in boundary_point_indices])
        
        # 1. 原始预测方向
        direction_vecs = evaluate_pinn_field_3d(model, boundary_points_coords, base_mesh, inner_vertex_normals)
        # 先做一次归一化
        direction_vecs = direction_vecs / (np.linalg.norm(direction_vecs, axis=1)[:, None] + 1e-9)
        
        ENABLE_SMOOTHING = True
# === 可选的平滑操作 ===
        if ENABLE_SMOOTHING:
            # === 方向向量拉普拉斯平滑 (Laplacian Smoothing) ===
            # 目的：防止相邻向量交叉（剪刀差），解决第4-5层出现的打结问题
            global_to_local = {g_idx: l_idx for l_idx, g_idx in enumerate(boundary_point_indices)}
            local_faces = []
            for face in outer_boundary_faces:
                local_faces.append([global_to_local[idx] for idx in face])
            
            front_mesh = trimesh.Trimesh(vertices=boundary_points_coords, faces=local_faces, process=False)
            
            smooth_iters = 2
            smooth_factor = 0.5 # 0.0=不平滑, 1.0=完全平均
            smoothed_dirs = direction_vecs.copy()
            neighbors = front_mesh.vertex_neighbors
            
            for _ in range(smooth_iters):
                temp_dirs = smoothed_dirs.copy()
                for i in range(len(boundary_points_coords)):
                    n_indices = neighbors[i]
                    if len(n_indices) > 0:
                        avg_neighbor_dir = np.mean(temp_dirs[n_indices], axis=0)
                        new_dir = (1 - smooth_factor) * temp_dirs[i] + smooth_factor * avg_neighbor_dir
                        smoothed_dirs[i] = new_dir / (np.linalg.norm(new_dir) + 1e-9)
            
            # 用平滑后的方向覆盖原始方向
            direction_vecs = smoothed_dirs
        # ========================================================
        
        # 【记录】建立 global_idx 到当前层平滑后向量的映射，方便后面同步到 all_vectors
        idx_to_smoothed_vec = {g_idx: vec for g_idx, vec in zip(boundary_point_indices, direction_vecs)}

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
            is_quality_ok = check_prism_top_face_quality(p0, p1, p2, p3_new, p4_new, p5_new)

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

        # --- 使用临时变量构建下一层前沿，为相交检测做准备 ---
        old_idx_to_new_idx_map = {}
        next_outer_boundary_faces = set()
        next_face_max_layers = {}

        # 临时存储新生成的点和拓扑，一旦发生全局相交，就丢弃它们
        temp_all_points = list(all_points)
        temp_all_vectors = list(all_vectors) # 【新增】同步临时向量列表
        temp_generated_prisms = []

        for prism_info in valid_prisms_this_layer:
            base_p_indices = prism_info['base_indices']
            new_p_indices = [0, 0, 0]
            
            for i in range(3):
                old_idx = base_p_indices[i]
                if old_idx not in old_idx_to_new_idx_map:
                    old_idx_to_new_idx_map[old_idx] = len(temp_all_points)
                    temp_all_points.append(prism_info['new_coords'][i])
                    # 【记录】将产生该新点的生长方向存入对应的向量列表位置
                    temp_all_vectors.append(idx_to_smoothed_vec[old_idx])
                new_p_indices[i] = old_idx_to_new_idx_map[old_idx]
            
            temp_generated_prisms.append(tuple(base_p_indices) + tuple(new_p_indices))
            
            new_face = tuple(sorted(new_p_indices))
            next_outer_boundary_faces.add(new_face)
            # The new face inherits the max layer property from its base face
            next_face_max_layers[new_face] = face_max_layers[base_p_indices]


        # === [新增] 全局相交检测 (Intersection Detection) ===
        is_collision = False
        try:
            from trimesh.collision import CollisionManager
            
            # 建立旧前沿网格对象与新前沿网格对象
            old_front_mesh = trimesh.Trimesh(vertices=np.array(temp_all_points), faces=list(outer_boundary_faces), process=False)
            new_front_mesh = trimesh.Trimesh(vertices=np.array(temp_all_points), faces=list(next_outer_boundary_faces), process=False)
            
            manager = CollisionManager()
            manager.add_object('old_front', old_front_mesh)
            manager.add_object('new_front', new_front_mesh)
            
            # 检测新前沿是否与旧前沿交叉重叠
            is_collision = manager.in_collision_internal()
            
        except ImportError:
            print("    - 警告: 未检测到 python-fcl 库，精确的全局碰撞检测已跳过。")
        except Exception as e:
            print(f"    - 碰撞检测遇到异常跳过: {e}")

        # 触发拦截
        if is_collision:
            print(f"  -> [检测拦截] 第 {layer_idx + 1} 层的新生长网格与前一层网格发生相交(穿模)！取消该层生成并提前中断。")
            break

        # === 相交检测通过，正式将临时变量应用到全局网格中 ===
        all_points = temp_all_points
        all_vectors = temp_all_vectors # 【新增】同步更新全局向量列表
        generated_prisms.extend(temp_generated_prisms)
        outer_boundary_faces = next_outer_boundary_faces
        face_max_layers = next_face_max_layers
        
        current_thickness *= MeshConfig.GROWTH_RATE

    return np.array(all_points), generated_prisms, np.array(all_vectors)

# --- END OF MODIFICATION ---

def save_mesh_as_vtk(points_np, prisms_list, vectors_np, output_filename):
    print(f"\n--- 正在将生成的网格及向量场保存到 {output_filename} ---")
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
    
    # 【新增】将生长方向向量保存为 PointData
    vtk_vectors = numpy_to_vtk(vectors_np, deep=True)
    vtk_vectors.SetName("GrowthDirections")
    grid.GetPointData().SetVectors(vtk_vectors)
        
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
        # 【修改】接收新增的向量返回值
        all_points_np, generated_prisms, all_vectors_np = generate_advancing_front_prism_mesh(
            model=model,
            base_mesh=base_surface_mesh,
            inner_vertex_normals=inner_vertex_normals
        )

        # 3. Save final mesh
        if generated_prisms:
            #all_points_original_scale = all_points_np * scale + center
            all_points_original_scale = all_points_np
            # 【修改】传递向量数组进行保存
            save_mesh_as_vtk(
                points_np=all_points_original_scale,
                prisms_list=generated_prisms,
                vectors_np=all_vectors_np,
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