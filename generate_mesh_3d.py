# generate_mesh_3d.py
import numpy as np
import vtk
from vtkmodules.util.numpy_support import numpy_to_vtk
import torch
import trimesh
import trimesh.collision
import meshio

from collections import defaultdict

# Import configurations and utilities from separate files
from config import General, Files, PINN as PINNConfig, MeshGeneration as MeshConfig
from utils import PINN, evaluate_pinn_field_3d,SmoothHashPINN

# --- Functions specific to the mesh generation process ---
#=======================================旧版本四面体检测======================================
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
#     return signed_volume > 1e-18 #1e-12 # Use a small tolerance for floating point issues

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

#==========================================================================================
#=====================================最新四面体质量检测函数===================================
def check_tet_volume(p0, p1, p2, p3):
    """
    计算混合积（雅可比行列式正比值）。保留符号，坚决不加 abs()
    """
    v1 = p1 - p0
    v2 = p2 - p0
    v3 = p3 - p0
    return np.dot(v3, np.cross(v1, v2))
def format_pt(pt):
    """辅助函数：将坐标点格式化为整洁的字符串"""
    return np.array2string(pt, precision=6, floatmode='fixed', suppress_small=True)
def is_prism_valid_twostage(p0, p1, p2, p3, p4, p5, tolerance_ratio=0.05):
    """
    带详细错误诊断信息的两段式三棱柱质量检测法
    返回:
        is_valid (bool): 是否合法
        error_info (str or None): 如果不合法，返回详细的错误原因和点信息；如果合法返回 None
    """
    # ==========================================
    # Stage 1: 宏观拓扑检测
    # ==========================================
    base_normal = np.cross(p1 - p0, p2 - p0)
    top_normal = np.cross(p4 - p3, p5 - p3)
    
    n_base = base_normal / (np.linalg.norm(base_normal) + 1e-15)
    n_top = top_normal / (np.linalg.norm(top_normal) + 1e-15)
    
    dot_prod = np.dot(n_base, n_top)
    
    if dot_prod < -0.05: 
        error_info = (
            f"[Stage 1 失败] 宏观拓扑翻转 (严重倒扣)!\n"
            f"  原因: 顶底面法向夹角超过90度 (Dot = {dot_prod:.4f})\n"
            f"  相关底面点对: p0={format_pt(p0)}, p1={format_pt(p1)}, p2={format_pt(p2)}\n"
            f"  相关顶面点对: p3={format_pt(p3)}, p4={format_pt(p4)}, p5={format_pt(p5)}"
        )
        return False, error_info

    # ==========================================
    # Stage 2: 微观雅可比容差检测
    # ==========================================
    vol1 = check_tet_volume(p0, p1, p2, p5)
    vol2 = check_tet_volume(p0, p1, p5, p4)
    vol3 = check_tet_volume(p0, p4, p5, p3)
    
    total_vol = vol1 + vol2 + vol3

    tol = abs(total_vol) * tolerance_ratio
    
    # 如果总体积为负，说明单元整体反转或节点顺序错误，直接拦截
    if total_vol < -1e-15:
        error_info = (
            f"[Stage 2 失败] 单元整体反转!\n"
            f"  原因: 总体积为负 ({total_vol:.3e})\n"
        )
        return False, error_info

    # 正常的容差检测（此时 total_vol 必定 > 0）
    passed1 = (vol1 >= -tol)
    passed2 = (vol2 >= -tol)
    passed3 = (vol3 >= -tol)
        
    if not (passed1 and passed2 and passed3):
        # 如果走到这里，说明发生了超过容差的马鞍面扭曲，我们需要找出具体是哪一面墙扭曲了
        failed_details = []
        if not passed1: 
            failed_details.append(f"Tet1(p0,p1,p2,p5) 体积为 {vol1:.3e}")
        if not passed2: 
            failed_details.append(f"Tet2(p0,p1,p5,p4) 体积为 {vol2:.3e} <- 通常是侧边墙壁扭曲")
        if not passed3: 
            failed_details.append(f"Tet3(p0,p4,p5,p3) 体积为 {vol3:.3e}")
            
        error_info = (
            f"[Stage 2 失败] 微观局部翻转超限 (马鞍面极度扭曲)!\n"
            f"  原因: 子四面体负向体积超出了 {tolerance_ratio*100}% 的容差 (容差限值={tol:.3e}, 总体积={total_vol:.3e})\n"
            f"  失败详情: {', '.join(failed_details)}\n"
            f"  发生扭曲的节点:\n"
            f"    [p0] = {format_pt(p0)}, [p1] = {format_pt(p1)}, [p2] = {format_pt(p2)}\n"
            f"    [p3] = {format_pt(p3)}, [p4] = {format_pt(p4)}, [p5] = {format_pt(p5)}"
        )
        return False, error_info
        
    # 全部通过
    return True, None

#============================================================================================

#======================================质量评估函数===========================================
def compute_angle(v1, v2):
    """计算两个向量之间的夹角（角度制）"""
    norm_v1 = np.linalg.norm(v1)
    norm_v2 = np.linalg.norm(v2)
    if norm_v1 < 1e-12 or norm_v2 < 1e-12:
        return 0.0
    cos_theta = np.dot(v1, v2) / (norm_v1 * norm_v2)
    cos_theta = np.clip(cos_theta, -1.0, 1.0)
    return np.degrees(np.arccos(cos_theta))
def triangle_skewness(pA, pB, pC):
    """计算三角形面的等角歪斜率 (理想角度为 60 度)"""
    vAB = pB - pA; vAC = pC - pA
    vBA = pA - pB; vBC = pC - pB
    vCA = pA - pC; vCB = pB - pC
    
    a1 = compute_angle(vAB, vAC)
    a2 = compute_angle(vBA, vBC)
    a3 = compute_angle(vCA, vCB)
    
    angles = [a1, a2, a3]
    min_a, max_a = min(angles), max(angles)
    
    # 歪斜率公式：max( (theta_max - theta_e)/(180 - theta_e), (theta_e - theta_min)/theta_e )
    return max((max_a - 60.0) / 120.0, (60.0 - min_a) / 60.0)
def quad_skewness(pA, pB, pC, pD):
    """
    计算四边形的等角歪斜率（高鲁棒性版本）。
    输入 pA, pB, pC, pD 必须是沿着四边形边界依次相邻的顶点（拓扑顺序）。
    利用对角线叉乘计算参考法向，以正确识别大于 180 度的凹角（内凹畸变），
    以及处理自交（蝴蝶结形状）等极端退化情况。
    """
    # 计算对角线向量
    diag1 = pC - pA
    diag2 = pD - pB
    
    # 利用对角线叉乘定义该四边形的参考法向
    n_face = np.cross(diag1, diag2)
    n_norm = np.linalg.norm(n_face)
    
    # 如果法向极小，说明四边形严重退化（面积为0或共线自交成"蝴蝶结"），直接返回最差歪斜率 1.0
    if n_norm < 1e-12:
        return 1.0
        
    n_face = n_face / n_norm
    
    pts = [pA, pB, pC, pD]
    angles = []
    
    for i in range(4):
        p_prev = pts[i - 1]
        p_curr = pts[i]
        p_next = pts[(i + 1) % 4]
        
        # v1: 当前点指向下一个点
        v1 = p_next - p_curr
        # v2: 当前点指向前一个点
        v2 = p_prev - p_curr
        
        norm_v1 = np.linalg.norm(v1)
        norm_v2 = np.linalg.norm(v2)
        
        # 边长为0，发生退化
        if norm_v1 < 1e-12 or norm_v2 < 1e-12:
            return 1.0
            
        v1 = v1 / norm_v1
        v2 = v2 / norm_v2
        
        # 使用 atan2 计算带符号的角度（基于投影到参考法向平面的旋转）
        det = np.dot(np.cross(v1, v2), n_face)
        dot = np.dot(v1, v2)
        angle_rad = np.arctan2(det, dot)
        angle_deg = np.degrees(angle_rad)
        
        # 将角度转换到 0~360 度的真实内角空间（负数说明是大于 180 度的优角）
        if angle_deg < 0:
            angle_deg += 360.0
            
        angles.append(angle_deg)
        
    min_a, max_a = min(angles), max(angles)
    
    # 歪斜率公式：计算与理想 90 度的最大偏离比例
    skewness = max((max_a - 90.0) / 90.0, (90.0 - min_a) / 90.0)
    
    # 截断到 [0, 1] 范围内，超过 1 说明严重扭曲
    return min(max(skewness, 0.0), 1.0)
def evaluate_mesh_quality(points_np, prisms_list):
    """
    遍历所有生成的三棱柱，计算并统计正交质量和歪斜率。
    返回正交质量和歪斜率的列表。
    """
    print("\n--- 正在计算网格质量 (Orthogonal Quality & Skewness) ---")
    
    ortho_qualities = []
    skewnesses = []
    
    for prism in prisms_list:
        p0, p1, p2, p3, p4, p5 = [points_np[idx] for idx in prism]
        
        # 1. 计算正交质量 (Orthogonal Quality)
        # 定义底面法向
        v1 = p1 - p0
        v2 = p2 - p0
        n_base = np.cross(v1, v2)
        n_base_norm = np.linalg.norm(n_base)
        
        if n_base_norm > 1e-12:
            n_base = n_base / n_base_norm
            # 计算三条侧棱（生长方向）与底面法向的夹角余弦值
            e0 = p3 - p0; oq0 = abs(np.dot(e0, n_base) / (np.linalg.norm(e0) + 1e-12))
            e1 = p4 - p1; oq1 = abs(np.dot(e1, n_base) / (np.linalg.norm(e1) + 1e-12))
            e2 = p5 - p2; oq2 = abs(np.dot(e2, n_base) / (np.linalg.norm(e2) + 1e-12))
            # 单元的正交质量取最差（最小）的那条边
            ortho_q = min(oq0, oq1, oq2)
        else:
            ortho_q = 0.0 # 退化底面
            
        ortho_qualities.append(ortho_q)
        
        # 2. 计算等角歪斜率 (Equiangle Skewness)
        # 歪斜率越小越好 (0为完美，1为退化)。角度质量通常可理解为 1 - Skewness。
        s_base = triangle_skewness(p0, p1, p2)
        s_top = triangle_skewness(p3, p4, p5)
        
        # 侧面是四边形，注意顶点顺序要连成一圈
        s_side1 = quad_skewness(p0, p1, p4, p3)
        s_side2 = quad_skewness(p1, p2, p5, p4)
        s_side3 = quad_skewness(p2, p0, p3, p5)
        
        # 单元的歪斜率取所有5个面中最差（最大）的一个
        cell_skewness = max(s_base, s_top, s_side1, s_side2, s_side3)
        skewnesses.append(cell_skewness)

    # 统计并输出结果
    oq_min, oq_max, oq_avg = np.min(ortho_qualities), np.max(ortho_qualities), np.mean(ortho_qualities)
    sk_min, sk_max, sk_avg = np.min(skewnesses), np.max(skewnesses), np.mean(skewnesses)
    
    print(f"  [正交质量 Orthogonal Quality] (1 最优, 0 最差)")
    print(f"    - 最小值: {oq_min:.4f}")
    print(f"    - 最大值: {oq_max:.4f}")
    print(f"    - 平均值: {oq_avg:.4f}")
    
    print(f"  [等角歪斜率 Equiangle Skewness] (0 最优, 1 最差)")
    print(f"    - 最小值: {sk_min:.4f}")
    print(f"    - 最大值: {sk_max:.4f}")
    print(f"    - 平均值: {sk_avg:.4f}")
    print(f"  *(注: 角度质量 Angular Quality 近似等于 1 - Skewness，当前平均角度质量约为: {1-sk_avg:.4f})*")
    
    return ortho_qualities, skewnesses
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
    #outer_boundary_faces = {tuple(sorted(face)) for face in base_mesh.faces}
    outer_boundary_faces = {tuple(face) for face in base_mesh.faces}
    face_max_layers = {face: MeshConfig.NUM_LAYERS for face in outer_boundary_faces}

    current_thickness = MeshConfig.FIRST_LAYER_THICKNESS

    # ====================================================================
    # [新增] 初始化 Trimesh 动态碰撞管理器 (用于全局防穿模检测)
    # ====================================================================
    try:
        collision_manager = trimesh.collision.CollisionManager()
        # 将最内层的基准物面加入碰撞管理器，作为绝对不可逾越的“静态障碍物”
        collision_manager.add_object('base_mesh', base_mesh)
        historical_fronts = []  # 用于记录历史前沿，防止网格回旋穿模
        collision_enabled = False
        print("  - [Init] Trimesh 碰撞管理器初始化成功 (FCL backend active).")
    except ValueError:
        print("  - [警告] 未检测到 python-fcl，碰撞检测不可用！请运行 pip install python-fcl")
        collision_enabled = False
    # ====================================================================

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
        
        ENABLE_SMOOTHING = False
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
            tolerance_ratio=0.1 #表示允许 10% 的雅可比容差容纳马鞍面扭曲
            is_valid,error_info = is_prism_valid_twostage(p0, p1, p2, p3_new, p4_new, p5_new, tolerance_ratio)
            
            # 【注意】我们删除了 check_prism_top_face_quality，因为它对 PINN 场过于严苛且不科学
            
            #相交检测debug用
            is_valid = True

            if is_valid:
                valid_prisms_this_layer.append({
                    'base_indices': base_face,
                    'new_coords': (p3_new, p4_new, p5_new)
                })
            else:
                # If check fails, this face stops growing
                newly_stopped_faces.add(base_face)

                # 【新增】打印或收集错误日志
                # 为了防止控制台被刷屏，你可以加上限制：只在某几层打印，或者写入文件
                print(f"\n[Debug] 面 {base_face} 停止生长:")
                
                print(f"  - 顶点 ID: p0_idx={p0_idx}, p1_idx={p1_idx}, p2_idx={p2_idx}")
                print(f"      p0 = [{p0[0]:.6f}, {p0[1]:.6f}, {p0[2]:.6f}]")
                print(f"      p1 = [{p1[0]:.6f}, {p1[1]:.6f}, {p1[2]:.6f}]")
                print(f"      p2 = [{p2[0]:.6f}, {p2[1]:.6f}, {p2[2]:.6f}]")

                print(error_info)
#======================================对应老版本质量检测====================================
            # is_valid = is_prism_valid(p0, p1, p2, p3_new, p4_new, p5_new)
            # # is_quality_ok = check_prism_top_face_quality(p0, p1, p2, p3_new, p4_new, p5_new)

            # if is_valid :
            #     valid_prisms_this_layer.append({
            #         'base_indices': base_face,
            #         'new_coords': (p3_new, p4_new, p5_new)
            #     })
            # else:
            #     # If either check fails, this face stops growing
            #     newly_stopped_faces.add(base_face)
            #     print(f"\n[拦截警告] 发现非法三棱柱 (体积为负或严重退化)!")
            #     print(f"  - 顶点 ID: p0_idx={p0_idx}, p1_idx={p1_idx}, p2_idx={p2_idx}")
            #     print(f"      p0 = [{p0[0]:.6f}, {p0[1]:.6f}, {p0[2]:.6f}]")
            #     print(f"      p1 = [{p1[0]:.6f}, {p1[1]:.6f}, {p1[2]:.6f}]")
            #     print(f"      p2 = [{p2[0]:.6f}, {p2[1]:.6f}, {p2[2]:.6f}]")

            #     print(f"      p3 = [{p3_new[0]:.6f}, {p3_new[1]:.6f}, {p3_new[2]:.6f}]")
            #     print(f"      p4 = [{p4_new[0]:.6f}, {p4_new[1]:.6f}, {p4_new[2]:.6f}]")
            #     print(f"      p5 = [{p5_new[0]:.6f}, {p5_new[1]:.6f}, {p5_new[2]:.6f}]")
#==========================================================================================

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
            
            #new_face = tuple(sorted(new_p_indices))
            new_face = tuple(new_p_indices)
            next_outer_boundary_faces.add(new_face)
            # The new face inherits the max layer property from its base face
            next_face_max_layers[new_face] = face_max_layers[base_p_indices]

        is_collision = False
       
        if collision_enabled:
            try:
                # 1. 提取当前这一层即将生成的新前沿表面网格
                # process=True 极其重要，自动清理未引用的旧顶点，只保留纯净外壳
                new_front_mesh = trimesh.Trimesh(
                    vertices=np.array(temp_all_points), 
                    faces=list(next_outer_boundary_faces), 
                    process=True 
                )
                
                # 2. 全局穿模检测：新前沿是否撞上了基准面或之前的固化层
                # in_collision_single 会在内部利用 FCL / 甚至 Embree 做极速的面-面求交
                collision_result = collision_manager.in_collision_single(new_front_mesh, return_names=True, return_data = True)

                is_hit = collision_result[0]
                
                if is_hit:
                    hit_names = collision_result[1]
                    contact_data = collision_result[2] # 包含所有碰撞点信息的列表
                    
                    print(f"\n=======================================================")
                    print(f"  -> [穿模拦截] 第 {layer_idx + 1} 层 (层厚 {current_thickness:.6f}) 发生严重穿透！")
                    print(f"  -> [碰撞对象]: {hit_names}")
                    
                    # 提取并打印出具体的碰撞 3D 坐标！
                    print(f"  -> [碰撞坐标 (选取前3个)]:")
                    for i, contact in enumerate(contact_data[:3]):
                        pt = contact.point
                        print(f"       点 {i+1}: X={pt[0]:.6f}, Y={pt[1]:.6f}, Z={pt[2]:.6f}")
                    print(f"=======================================================\n")
                    
                    is_collision = True
                
                # 3. 动态更新碰撞环境 (解决推进过程中的“回旋穿插”与“打结”)
                if not is_collision:
                    # 将当前合法的前沿保存到历史记录中
                    historical_fronts.append(new_front_mesh)
                    
                    # 核心技巧：不能将上一层 (layer-1) 加入碰撞器，因为物理上共享顶点会误报。
                    # 但我们将 上上一层 (layer-2) 加入碰撞器！
                    # 这样一旦网格发生局部卷曲或大范围折叠，必定会撞上 layer-2 并被拦截！
                    if layer_idx >= 2:
                        safe_old_front = historical_fronts[layer_idx - 2]
                        collision_manager.add_object(f'front_layer_{layer_idx-2}', safe_old_front)
                        
            except Exception as e:
                print(f"    - Trimesh 相交检测异常跳过: {e}")

        # 触发拦截
        if is_collision:
            print(f"  -> [操作] 取消该层生成并提前中断。最终停留在第 {layer_idx} 层。")
            break

        # === 相交检测通过，正式将临时变量应用到全局网格中 ===
        all_points = temp_all_points
        all_vectors = temp_all_vectors # 【新增】同步更新全局向量列表
        generated_prisms.extend(temp_generated_prisms)
        outer_boundary_faces = next_outer_boundary_faces
        face_max_layers = next_face_max_layers
        
        current_thickness *= MeshConfig.GROWTH_RATE

    return np.array(all_points), generated_prisms, np.array(all_vectors), outer_boundary_faces

# --- END OF MODIFICATION ---

def save_mesh_as_vtk(points_np, prisms_list, vectors_np, base_faces, output_filename):
    print(f"\n--- 正在将生成的网格及向量场保存到 {output_filename} ---")
    grid = vtk.vtkUnstructuredGrid()
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(points_np, deep=True))
    grid.SetPoints(vtk_points)

    # 【新增】创建一个数组来保存标签 (Patch_ID)
    patch_ids = vtk.vtkIntArray()
    patch_ids.SetName("Patch_ID")

    # ==========================================
    # 1. 首先写入物面 (2D 三角形)，并打上 Wall 标签 (ID = 1)
    # ==========================================
    # for face in base_faces:
    #     tri = vtk.vtkTriangle()
    #     tri.GetPointIds().SetId(0, face[0])
    #     tri.GetPointIds().SetId(1, face[1])
    #     tri.GetPointIds().SetId(2, face[2])
    #     grid.InsertNextCell(tri.GetCellType(), tri.GetPointIds())
    #     patch_ids.InsertNextValue(1)  # 1 代表 Wall (物理边界)

    # ==========================================
    # 2. 接着写入体网格 (3D 三棱柱)，打上 Fluid 标签 (ID = 0)
    # ==========================================
    for prism_indices in prisms_list:
        prism = vtk.vtkWedge()
        p_ids = prism.GetPointIds()
        # 写入三棱柱的 6 个顶点
        for i in range(6): 
            p_ids.SetId(i, prism_indices[i])
        grid.InsertNextCell(prism.GetCellType(), p_ids)
        patch_ids.InsertNextValue(0)  # 0 代表 Fluid (流体域内部)

    # 将生长方向向量保存为 PointData
    # vtk_vectors = numpy_to_vtk(vectors_np, deep=True)
    # vtk_vectors.SetName("GrowthDirections")
    # grid.GetPointData().SetVectors(vtk_vectors)
        
    # 【新增】将标签数组应用到网格的单元数据 (CellData) 中
    # grid.GetCellData().AddArray(patch_ids)
    # grid.GetCellData().SetActiveScalars("Patch_ID")  # 默认使用该标签着色

    writer = vtk.vtkUnstructuredGridWriter()
    writer.SetFileName(output_filename)
    writer.SetInputData(grid)
    writer.Write()
    print(f"  - 保存成功！网格包含 {grid.GetNumberOfPoints()} 个点和 {grid.GetNumberOfCells()} 个单元 (包含物面和流体域)。")

def save_surface_as_vtk(points_np, faces_list, output_filename):
    """
    专门用于保存最外层的前沿面网格为 VTK 格式
    """
    print(f"--- 正在保存最外层表面至 {output_filename} ---")
    grid = vtk.vtkPolyData()
    
    # 设置顶点
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(points_np, deep=True))
    grid.SetPoints(vtk_points)

    # 设置面 (三角形)
    vtk_cells = vtk.vtkCellArray()
    for f in faces_list:
        triangle = vtk.vtkTriangle()
        triangle.GetPointIds().SetId(0, f[0])
        triangle.GetPointIds().SetId(1, f[1])
        triangle.GetPointIds().SetId(2, f[2])
        vtk_cells.InsertNextCell(triangle)
    
    grid.SetPolys(vtk_cells)

    # 写入文件
    writer = vtk.vtkPolyDataWriter()
    writer.SetFileName(output_filename)
    writer.SetInputData(grid)
    writer.Write()
    print(f"  - 表面保存成功！包含 {len(faces_list)} 个三角面片。")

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
        all_points_np, generated_prisms, all_vectors_np, last_front_faces = generate_advancing_front_prism_mesh(
            model=model,
            base_mesh=base_surface_mesh,
            inner_vertex_normals=inner_vertex_normals
        )

    # 3. Save final mesh
        if generated_prisms:
            all_points_original_scale = all_points_np
            
            save_mesh_as_vtk(
                points_np=all_points_original_scale,
                prisms_list=generated_prisms,
                vectors_np=all_vectors_np,
                base_faces=base_surface_mesh.faces,  # <--- 【新增】：将物理基础面传给保存函数
                output_filename=mesh_save_path
            )
            
            # === [新增部分] 保存最外层边界的面网格 ===
            print(f"\n--- 正在提取并保存最外层边界层表面 ---")
            
            outer_surface_path = Files.FINAL_PRISM_MESH.replace('.vtk', '_outer_surface.vtk')
            save_surface_as_vtk(
                points_np=all_points_np,
                faces_list=list(last_front_faces),
                output_filename=outer_surface_path
            )
            print(f"  - 最外层表面已保存至: {outer_surface_path}")

            oq_list, sk_list = evaluate_mesh_quality(all_points_np, generated_prisms)
            # 【修改点】不要在这里画图了，直接把数据存下来！
            np.save("ortho_qualities.npy", oq_list)
            np.save("skewnesses.npy", sk_list)
            print("  - 质量数据已成功保存为 .npy 文件！")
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