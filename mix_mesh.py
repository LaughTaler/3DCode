# mix_mesh.py
import vtk
import numpy as np
import tetgen
import os
from vtkmodules.util.numpy_support import vtk_to_numpy, numpy_to_vtk

# --- 导入配置 ---
from config import Files, PINN as PINNConfig, Training as TrainingConfig

def load_vtk_grid(filename):
    """读取 VTK 网格"""
    print(f"--- [1/3] 读取三棱柱边界层网格: {filename} ---")
    if not os.path.exists(filename):
        raise FileNotFoundError(f"文件未找到: {filename}")
    
    reader = vtk.vtkUnstructuredGridReader()
    reader.SetFileName(filename)
    reader.Update()
    grid = reader.GetOutput()
    print(f"  - 网格概况: {grid.GetNumberOfPoints()} 点, {grid.GetNumberOfCells()} 单元")
    return grid

def extract_outer_front_surface(vtk_grid):
    """
    提取三棱柱网格的'最外层表面'。
    使用 ID 平均值判断法，确保准确识别外表面。
    """
    print("--- [2/3] 提取外层前沿面 (作为 TetGen 界面) ---")
    
    # 1. 设置 ID
    num_points = vtk_grid.GetNumberOfPoints()
    original_ids = np.arange(num_points, dtype=np.int32)
    vtk_ids = numpy_to_vtk(original_ids, deep=1)
    vtk_ids.SetName("OriginalPointIDs")
    vtk_grid.GetPointData().AddArray(vtk_ids)
    
    # 2. 提取表面
    geom_filter = vtk.vtkGeometryFilter()
    geom_filter.SetInputData(vtk_grid)
    geom_filter.Update()
    polydata = geom_filter.GetOutput()
    
    # 3. 分离连通区域
    conn_filter = vtk.vtkPolyDataConnectivityFilter()
    conn_filter.SetInputData(polydata)
    conn_filter.SetExtractionModeToAllRegions()
    conn_filter.Update()
    
    num_regions = conn_filter.GetNumberOfExtractedRegions()
    print(f"  - 检测到 {num_regions} 个独立的表面区域")
    
    # 4. 寻找外表面 (平均 ID 最大的区域)
    max_avg_id = -1.0
    outer_region_poly = None
    
    conn_filter.InitializeSpecifiedRegionList()
    
    for region_id in range(num_regions):
        conn_filter.SetExtractionModeToSpecifiedRegions()
        conn_filter.AddSpecifiedRegion(region_id)
        conn_filter.Update()
        
        region_poly = vtk.vtkPolyData()
        region_poly.DeepCopy(conn_filter.GetOutput())
        conn_filter.DeleteSpecifiedRegion(region_id)
        
        ids_data = region_poly.GetPointData().GetArray("OriginalPointIDs")
        if ids_data is None: continue
        ids_np = vtk_to_numpy(ids_data)
        if len(ids_np) == 0: continue
            
        avg_id = np.mean(ids_np)
        
        if avg_id > max_avg_id:
            max_avg_id = avg_id
            outer_region_poly = region_poly

    if outer_region_poly is None:
        raise ValueError("无法识别外表面")
    
    print(f"  - 选定外表面 (最大平均ID: {max_avg_id:.1f})")

    # 5. 准备 TetGen 数据
    tri_filter = vtk.vtkTriangleFilter()
    tri_filter.SetInputData(outer_region_poly)
    tri_filter.Update()
    tri_poly = tri_filter.GetOutput()
    
    points_np = vtk_to_numpy(tri_poly.GetPoints().GetData())
    orig_ids_np = vtk_to_numpy(tri_poly.GetPointData().GetArray("OriginalPointIDs"))
    polys_data = vtk_to_numpy(tri_poly.GetPolys().GetData())
    faces_np = polys_data.reshape(-1, 4)[:, 1:]
    
    # [修改] 增加返回 tri_poly，用于独立保存表面
    return points_np, faces_np, orig_ids_np, tri_poly

def generate_background_tets_and_merge(prism_grid, front_points, front_faces, front_orig_ids, box_size):
    """
    生成背景网格并合并 (不过滤内部，保留所有 TetGen 生成的网格)
    """
    print("\n--- [3/3] 生成背景四面体网格 (TetGen) ---")
    
    # 1. 构建背景盒子
    L = box_size
    print(f"  - 背景盒子大小: [-{L}, {L}]")
    box_vertices = np.array([
        [-L, -L, -L], [L, -L, -L], [L, L, -L], [-L, L, -L], 
        [-L, -L, L],  [L, -L, L],  [L, L, L],  [-L, L, L]   
    ])
    
    offset = len(front_points)
    box_faces_local = [
        [0, 3, 1], [1, 3, 2], [4, 5, 7], [5, 6, 7], 
        [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], 
        [0, 4, 7], [0, 7, 3], [1, 2, 6], [1, 6, 5]  
    ]
    box_faces = [[idx + offset for idx in face] for face in box_faces_local]
    
    # 2. TetGen 输入
    tg_points = np.vstack([front_points, box_vertices])
    tg_faces = list(front_faces) + box_faces
    
    print(f"  - TetGen 输入: {len(tg_points)} 点, {len(tg_faces)} 面")
    
    # 3. 运行 TetGen
    gen = tetgen.TetGen(tg_points, tg_faces)
    
    switches_str = 'pq1.2a0.5'
    
    try:
        tet_output = gen.tetrahedralize(switches=switches_str)
    except:
        print("  - 尝试放宽质量约束...")
        tet_output = gen.tetrahedralize(switches='pq2.0')
    
    nodes = tet_output[0]
    all_elems = tet_output[1]
    
    print(f"  - 生成网格: {len(all_elems)} 个四面体 (全量，含物体内部)")
    
    valid_elems = all_elems 
    
    # 5. 合并逻辑
    num_front = len(front_points)
    new_points_to_add = nodes[num_front:] # Box点 + Steiner点
    
    prism_points_np = vtk_to_numpy(prism_grid.GetPoints().GetData())
    final_points_np = np.vstack([prism_points_np, new_points_to_add])
    
    num_prism_total = len(prism_points_np)
    final_tet_cells = []
    
    for tet in valid_elems:
        global_tet = []
        for local_idx in tet:
            if local_idx < num_front:
                global_id = front_orig_ids[local_idx]
            else:
                offset_idx = local_idx - num_front
                global_id = num_prism_total + offset_idx
            global_tet.append(global_id)
        final_tet_cells.append(global_tet)
        
    # 6. 构建 VTK
    print("  - 合并网格数据...")
    merged_grid = vtk.vtkUnstructuredGrid()
    
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(final_points_np, deep=True))
    merged_grid.SetPoints(vtk_points)
    
    for i in range(prism_grid.GetNumberOfCells()):
        cell = prism_grid.GetCell(i)
        merged_grid.InsertNextCell(cell.GetCellType(), cell.GetPointIds())
        
    for tet_indices in final_tet_cells:
        tet = vtk.vtkTetra()
        p_ids = tet.GetPointIds()
        for i, pid in enumerate(tet_indices):
            p_ids.SetId(i, pid)
        merged_grid.InsertNextCell(vtk.VTK_TETRA, p_ids)
        
    return merged_grid

def save_vtk(grid, filename):
    print(f"--- [4/4] 保存混合网格到: {filename} ---")
    writer = vtk.vtkUnstructuredGridWriter()
    writer.SetFileName(filename)
    writer.SetInputData(grid)
    writer.Write()
    print("  - 保存成功！")

# [新增] 专门用来保存表面的函数
def save_polydata(polydata, filename):
    print(f"--- [*] 保存独立的最外层表面到: {filename} ---")
    writer = vtk.vtkPolyDataWriter()
    writer.SetFileName(filename)
    writer.SetInputData(polydata)
    writer.Write()
    print("  - 表面保存成功！")

if __name__ == "__main__":
    if PINNConfig.MODEL_TYPE == "HashGrid":
        print(f"\n[System] 模式: HashGrid")
        prism_path = Files.FINAL_PRISM_MESH_HASH
    else:
        print(f"\n[System] 模式: MLP")
        prism_path = Files.FINAL_PRISM_MESH
    
    prism_path = "C:/Users/25439/Desktop/test/10layer.vtk"

    output_path = prism_path.replace(".vtk", "_background_mixed.vtk")
    surface_output_path = prism_path.replace(".vtk", "_outer_front.vtk") # 新增表面输出路径
    
    box_half_side = TrainingConfig.OUTER_CUBE_HALF_SIDE
    
    try:
        prism_grid = load_vtk_grid(prism_path)
        
        # 接收第四个参数 f_poly
        f_points, f_faces, f_ids, f_poly = extract_outer_front_surface(prism_grid)
        
        # [新增] 在生成背景网格前，先将提取出的最外层表面保存下来
        save_polydata(f_poly, surface_output_path)
        
        final_grid = generate_background_tets_and_merge(
            prism_grid, 
            f_points, 
            f_faces, 
            f_ids, 
            box_half_side
        )
        
        save_vtk(final_grid, output_path)
        print(f"\n=== 任务完成 ===")
        print(f"生成的表面文件: {surface_output_path}")
        print(f"生成的混合网格文件: {output_path}")
        
    except Exception as e:
        import traceback
        print(f"\n发生错误: {e}")
        traceback.print_exc()