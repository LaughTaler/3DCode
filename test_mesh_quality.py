import numpy as np
# 导入你模块中的函数
from generate_mesh_3d import is_prism_valid_twostage, evaluate_mesh_quality

def test_prism_validity():
    print("=== 开始网格质量检测模块单元测试 ===")

    # 基准底面 (正三角形)
    p0 = np.array([0.0, 0.0, 0.0])
    p1 = np.array([1.0, 0.0, 0.0])
    p2 = np.array([0.5, 0.866, 0.0])

    # ---------------------------------------------------------
    # Test Case 1: 完美理想的三棱柱 (垂直向上生长)
    # ---------------------------------------------------------
    p3_ideal = p0 + np.array([0, 0, 1])
    p4_ideal = p1 + np.array([0, 0, 1])
    p5_ideal = p2 + np.array([0, 0, 1])
    
    is_valid, err = is_prism_valid_twostage(p0, p1, p2, p3_ideal, p4_ideal, p5_ideal)
    print(f"Test 1 (理想网格): {'通过' if is_valid else '失败'} - {err}")
    assert is_valid == True

    # ---------------------------------------------------------
    # Test Case 2: 宏观反转 (往下长了，穿模到底面以下)
    # ---------------------------------------------------------
    p3_inv = p0 + np.array([0, 0, -1])
    p4_inv = p1 + np.array([0, 0, -1])
    p5_inv = p2 + np.array([0, 0, -1])
    
    is_valid, err = is_prism_valid_twostage(p0, p1, p2, p3_inv, p4_inv, p5_inv)
    print(f"Test 2 (宏观反转): {'拦截成功' if not is_valid else '拦截失败'} -> {err.splitlines()[0] if err else ''}")
    assert is_valid == False

    # ---------------------------------------------------------
    # Test Case 3: 严重马鞍面扭曲 (底面不动，顶面旋转了60度)
    # 总体积可能是正的，但侧面产生了严重的交叉倒扣
    # ---------------------------------------------------------
    # 顶面依然在 Z=1 平面，但节点发生了错位旋转
    p3_twist = np.array([0.5, 0.866, 1.0]) # 对应 p2 的 XY
    p4_twist = np.array([0.0, 0.0, 1.0])   # 对应 p0 的 XY
    p5_twist = np.array([1.0, 0.0, 1.0])   # 对应 p1 的 XY
    
    is_valid, err = is_prism_valid_twostage(p0, p1, p2, p3_twist, p4_twist, p5_twist)
    print(f"Test 3 (极度扭曲): {'拦截成功' if not is_valid else '拦截失败'} -> {err.splitlines()[0] if err else ''}")
    assert is_valid == False

    # ---------------------------------------------------------
    # Test Case 4: 质量统计函数测试
    # ---------------------------------------------------------
    print("\n--- 质量统计函数测试 ---")
    points_np = np.vstack([p0, p1, p2, p3_ideal, p4_ideal, p5_ideal])
    prisms_list = [[0, 1, 2, 3, 4, 5]]
    oq, sk = evaluate_mesh_quality(points_np, prisms_list)
    print(f"理想网格 -> 正交质量: {oq[0]:.4f} (预期 1.0), 歪斜率: {sk[0]:.4f} (预期 0.0)")

if __name__ == "__main__":
    test_prism_validity()