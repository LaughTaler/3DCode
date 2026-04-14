import vtk
# [修正1] 同时导入两个转换函数
from vtkmodules.util.numpy_support import vtk_to_numpy, numpy_to_vtk
import numpy as np
import os
import sys

# ==============================================================================
# 1. 用户配置区域
# ==============================================================================
CONFIG = {
    # 输入文件路径
    "input_file": "E:/ProjectCode/codePY/mesh_model_train/3d/stp/f6all.vtk", 
    
    # 输出文件路径
    "output_file": "training_input_layer.vtk",
    
    # 边界层生长厚度
    "thickness": 0.5,
    
    # [平滑参数] 0 = 不平滑; 1-5 = 平滑次数
    "smooth_iters": 3
}
# ==============================================================================

def load_vtk_surface(filepath):
    """读取 VTK 表面网格文件"""
    if not os.path.exists(filepath):
        print(f"❌ 错误：找不到文件 '{filepath}'")
        sys.exit(1)

    print(f"正在读取文件: {filepath} ...")
    reader = vtk.vtkDataSetReader()
    reader.SetFileName(filepath)
    reader.Update()

    # 自动提取表面 (兼容体网格和面网格)
    geometry_filter = vtk.vtkGeometryFilter()
    geometry_filter.SetInputData(reader.GetOutput())
    geometry_filter.Update()
    
    return geometry_filter.GetOutput()

def get_triangles_from_polydata(polydata):
    """辅助函数：解析 PolyData 中的三角形索引"""
    polys = polydata.GetPolys()
    # [修正2] 读取数据必须用 vtk_to_numpy，才能得到 numpy 数组
    cells = vtk_to_numpy(polys.GetData())
    
    try:
        # 现在 cells 是 numpy 数组，可以调用 reshape 了
        triangles = cells.reshape(-1, 4)[:, 1:]
    except ValueError:
        triangles = []
        idx = 0
        while idx < len(cells):
            n = cells[idx]
            if n == 3:
                triangles.append(cells[idx+1 : idx+4])
            idx += n + 1
        triangles = np.array(triangles)
    return triangles

def compute_area_weighted_normals(polydata):
    """计算初始的面积加权法向"""
    print("正在计算初始面积加权法向...")
    # [修正3] 读取点坐标，必须转为 numpy
    points = vtk_to_numpy(polydata.GetPoints().GetData())
    triangles = get_triangles_from_polydata(polydata)
    
    point_normals = np.zeros_like(points)
    
    p0 = points[triangles[:, 0]]
    p1 = points[triangles[:, 1]]
    p2 = points[triangles[:, 2]]

    v1 = p1 - p0
    v2 = p2 - p0
    
    face_weighted_normals = np.cross(v1, v2)

    np.add.at(point_normals, triangles[:, 0], face_weighted_normals)
    np.add.at(point_normals, triangles[:, 1], face_weighted_normals)
    np.add.at(point_normals, triangles[:, 2], face_weighted_normals)

    norms = np.linalg.norm(point_normals, axis=1, keepdims=True)
    norms[norms < 1e-12] = 1.0 
    point_normals /= norms

    return point_normals, triangles

def smooth_vertex_normals(current_normals, triangles, iterations=1):
    """Laplacian 法向平滑"""
    if iterations <= 0:
        return current_normals

    print(f"--> [平滑开启] 正在执行法向平滑 (迭代次数: {iterations})...")
    
    smoothed_normals = current_normals.copy()

    for i in range(iterations):
        neighbor_sum = np.zeros_like(smoothed_normals)
        
        np.add.at(neighbor_sum, triangles[:, 0], smoothed_normals[triangles[:, 1]])
        np.add.at(neighbor_sum, triangles[:, 0], smoothed_normals[triangles[:, 2]])
        
        np.add.at(neighbor_sum, triangles[:, 1], smoothed_normals[triangles[:, 0]])
        np.add.at(neighbor_sum, triangles[:, 1], smoothed_normals[triangles[:, 2]])
        
        np.add.at(neighbor_sum, triangles[:, 2], smoothed_normals[triangles[:, 0]])
        np.add.at(neighbor_sum, triangles[:, 2], smoothed_normals[triangles[:, 1]])
        
        smoothed_normals = smoothed_normals + 0.5 * neighbor_sum
        
        norms = np.linalg.norm(smoothed_normals, axis=1, keepdims=True)
        norms[norms < 1e-12] = 1.0
        smoothed_normals /= norms
        
        print(f"    完成第 {i+1} 轮平滑")

    return smoothed_normals

def extrude_boundary_layer(polydata, normals, thickness):
    """沿法向生长边界层 (Wedge单元)"""
    print(f"正在生成边界层 (厚度: {thickness})...")
    
    # 读取旧点 (vtk -> numpy)
    points_old = vtk_to_numpy(polydata.GetPoints().GetData())
    num_points = len(points_old)
    
    # 计算新点
    points_new = points_old + normals * thickness
    all_points = np.vstack([points_old, points_new])
    
    # 创建 VTK 点 (numpy -> vtk)
    vtk_points = vtk.vtkPoints()
    vtk_points.SetData(numpy_to_vtk(all_points, deep=True))
    
    triangles = get_triangles_from_polydata(polydata)
    num_cells = len(triangles)
    
    ugrid = vtk.vtkUnstructuredGrid()
    ugrid.SetPoints(vtk_points)
    
    # 构建单元连接数组
    conn_array = np.zeros((num_cells, 7), dtype=np.int64)
    conn_array[:, 0] = 6 
    conn_array[:, 1:4] = triangles
    conn_array[:, 4:7] = triangles + num_points 
    
    # [修正4] 正确创建 ID 数组 (numpy -> vtk，并指定类型)
    # 之前代码里的 numpy_to_vtk.IdTypeArray 是不存在的写法
    cell_data = numpy_to_vtk(conn_array.flatten(), deep=True, array_type=vtk.VTK_ID_TYPE)
    
    cell_array = vtk.vtkCellArray()
    cell_array.SetCells(num_cells, cell_data)
    
    ugrid.SetCells(vtk.VTK_WEDGE, cell_array)
    
    # 保存法向数据供参考
    all_normals = np.vstack([normals, normals]) 
    vtk_normals = numpy_to_vtk(all_normals, deep=True)
    vtk_normals.SetName("SmoothNormals") 
    ugrid.GetPointData().SetNormals(vtk_normals)
    
    return ugrid

def save_vtk_unstructured(ugrid, filepath):
    print(f"正在保存结果到: {filepath}")
    writer = vtk.vtkUnstructuredGridWriter()
    writer.SetFileName(filepath)
    writer.SetInputData(ugrid)
    writer.SetFileTypeToBinary()
    writer.Write()

if __name__ == "__main__":
    input_path = CONFIG["input_file"]
    output_path = CONFIG["output_file"]
    thickness = CONFIG["thickness"]
    smooth_iters = CONFIG["smooth_iters"]

    try:
        surface_mesh = load_vtk_surface(input_path)
        
        normals, triangles = compute_area_weighted_normals(surface_mesh)
        
        if smooth_iters > 0:
            normals = smooth_vertex_normals(normals, triangles, iterations=smooth_iters)
        else:
            print("--> [平滑关闭] 使用原始面积加权法向")

        boundary_layer_mesh = extrude_boundary_layer(surface_mesh, normals, thickness)
        
        save_vtk_unstructured(boundary_layer_mesh, output_path)
        print("处理完成！")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"发生错误: {e}")