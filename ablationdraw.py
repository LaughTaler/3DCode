# ==============================================================================
# 🚨 必须放在第一行：防止底层 C 库多线程死锁 (Windows 环境下尤为重要)
# ==============================================================================
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE" 

import torch
import numpy as np
import pyvista as pv
import traceback

# 导入您的项目模块
from config import General, Files, PINN as PINNConfig
from utils import PINN, SmoothHashPINN
from train_model_3d import read_vtk_and_extract_boundaries, normalize_mesh_3d

def export_surface_growth_field_3d(model, inner_mesh, save_path="surface_growth_field.vtk"):
    """
    核心逻辑：提取 3D 物体表面的点，通过神经网络预测其法向/生长向量，
    并打包为可供 ParaView 直接切片和生成箭头的 3D VTK 文件。
    """
    print("     -> [逻辑更新] 正在提取物面 (内边界) 的 3D 顶点作为起点...")
    model.eval()
    
    # 1. 直接使用兔子原始网格的顶点
    pts_3d = inner_mesh.vertices.astype(np.float32)
    pts_tensor = torch.tensor(pts_3d).to(General.DEVICE)
    
    print(f"     -> 正在通过神经网络预测表面 {len(pts_3d)} 个点的物理场生长方向...")
    try:
        with torch.no_grad():
            u_pred = model(pts_tensor) 
            
        vectors_np = u_pred.cpu().numpy()
        
        print("     -> 正在将表面网格与预测的 3D 向量打包为 VTK 格式...")
        
        # 2. 将 trimesh 的面数据转换为 PyVista 需要的一维数组格式 
        # 格式要求: [N, p1, p2, p3, N, p4, p5, p6...] (N=3 表示三角形)
        faces = inner_mesh.faces
        faces_pv = np.hstack([np.full((len(faces), 1), 3), faces]).flatten()
        
        # 3. 创建 PyVista 表面网格对象
        surface_grid = pv.PolyData(pts_3d, faces_pv)
        
        # 4. 把神经网络预测的“生长方向”作为属性数据挂载到各个顶点上
        surface_grid.point_data["Predicted_Growth_Vector"] = vectors_np
        
        # 顺便计算模长 (Magnitude)，方便在 ParaView 中通过颜色映射大小
        magnitude = np.linalg.norm(vectors_np, axis=1)
        surface_grid.point_data["Vector_Magnitude"] = magnitude

        # 5. 二进制极速保存
        surface_grid.save(save_path, binary=True)
        print(f"  -> [SUCCESS] 🎯 3D 表面生长场已成功保存至: {save_path}")
            
    except Exception as e:
        print("\n❌ 生成 3D 表面场时发生错误！详细信息如下：")
        traceback.print_exc()

if __name__ == "__main__":
    print("=========================================")
    print("   启动离线出图模式 (VTK 纯净版)")
    print("=========================================")
    
    is_hash_mode = (PINNConfig.MODEL_TYPE == "HashGrid")
    
    # 1. 确定加载路径
    if is_hash_mode:
        model_path = Files.MODEL_SAVE_HASH
    else:
        model_path = Files.MODEL_SAVE
        
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"找不到模型权重文件: {model_path} \n请确认之前是否训练成功。")

    # 2. 重建精确的边界框 (为了完美复原 HashGrid 的输入范围)
    print("1. 正在快速读取原始 VTK 以重建精确边界框...")
    raw_inner_mesh, raw_outer_mesh, _ = read_vtk_and_extract_boundaries(Files.INPUT_VTK)
    norm_inner_mesh, center, scale = normalize_mesh_3d(raw_inner_mesh)
    raw_outer_mesh.vertices -= center
    raw_outer_mesh.vertices /= scale
    
    all_verts = np.vstack([norm_inner_mesh.vertices, raw_outer_mesh.vertices])
    b_min = all_verts.min(0) - 0.1
    b_max = all_verts.max(0) + 0.1

    # 3. 初始化网络并加载参数
    print(f"2. 正在初始化 {PINNConfig.MODEL_TYPE} 网络并加载权重...")
    if is_hash_mode:
        pinn_model = SmoothHashPINN(b_min, b_max, PINNConfig).to(General.DEVICE)
    else:
        pinn_model = PINN(PINNConfig.NETWORK_LAYERS).to(General.DEVICE)
        
    pinn_model.load_state_dict(torch.load(model_path, map_location=General.DEVICE))
    pinn_model.eval()
    print("   -> 权重加载完成！")

    # 4. 生成 3D 表面生长场 VTK
    print("3. 开始生成 3D 表面生长场...")
    output_filename = f"Surface_Growth_{PINNConfig.MODEL_TYPE}.vtk"
    export_surface_growth_field_3d(
        model=pinn_model,
        inner_mesh=norm_inner_mesh, 
        save_path=output_filename
    )

    print("=========================================")
    print("   所有离线出图任务已完成！")
    print(f"   💡 请将 '{output_filename}' 拖入 ParaView 中查看。")
    print("=========================================")