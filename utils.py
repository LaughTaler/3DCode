# utils.py
import torch
import numpy as np
import trimesh
import torch.nn as nn
from scipy.spatial import KDTree
from scipy.interpolate import Rbf
import time
# Import config to access shared model parameters
from config import PINN as PINNConfig
from config import General
import torch.nn.functional as F

# ==============================================================================
#  (新) 带有傅里叶特征映射的PINN模型
# ==============================================================================
class PINN(nn.Module):
    """
    PINN model with Fourier Feature Mapping for the input.
    This helps the network to learn high-frequency functions, which is crucial for
    complex geometries and solutions.
    """
    def __init__(self, layer_sizes, input_dims, mapping_size=256, scale=10.0, epsilon=1e-8):
        """
        Args:
            layer_sizes (list): List of MLP layer sizes, e.g., [input_mapping_size, 64, 64, 3].
                                The first element MUST be the mapping_size.
            input_dims (int): Dimensionality of the raw input (e.g., 4 for x, y, z, d).
            mapping_size (int): The number of Fourier features to generate. Must be an even number.
            scale (float): Standard deviation of the random Gaussian matrix for Fourier features.
                           This is a crucial hyperparameter to tune.
            epsilon (float): Small constant for normalization.
        """
        super(PINN, self).__init__()
        
        if mapping_size % 2 != 0:
            raise ValueError("mapping_size must be an even number.")

        self.activation = nn.SiLU()
        self.epsilon = epsilon
        
        # 1. 傅里叶特征映射矩阵 B
        # B is not a trainable parameter, so we register it as a buffer.
        B = torch.randn((input_dims, mapping_size // 2)) * scale
        self.register_buffer('B', B)
        
        self.input_dims = input_dims
        self.mapping_size = mapping_size

        # 2. 创建MLP层
        # The actual input to the MLP is the mapped features, not the raw coordinates.
        mlp_layer_sizes = [mapping_size] + layer_sizes[1:] # Use mapping_size as the first layer's input
        
        self.layers = nn.ModuleList([
            nn.Linear(mlp_layer_sizes[i], mlp_layer_sizes[i+1]) for i in range(len(mlp_layer_sizes) - 1)
        ])
        
        # 3. 初始化网络权重
        for layer in self.layers:
            if isinstance(layer, nn.Linear):
                nn.init.xavier_uniform_(layer.weight)
                nn.init.zeros_(layer.bias)

    def fourier_mapping(self, x):
        """
        Maps the input tensor x to a higher-dimensional space using Fourier features.
        Args:
            x (torch.Tensor): Input tensor of shape (batch_size, input_dims).
        Returns:
            torch.Tensor: Mapped tensor of shape (batch_size, mapping_size).
        """
        # Project input using the random matrix B
        # x @ self.B -> (batch_size, input_dims) @ (input_dims, mapping_size/2) -> (batch_size, mapping_size/2)
        x_proj = 2. * np.pi * x @ self.B
        
        # Concatenate sin and cos components
        return torch.cat([torch.sin(x_proj), torch.cos(x_proj)], dim=-1)

    def forward(self, x):
        """
        Defines the forward pass with Fourier mapping and output normalization.
        """
        # 1. Apply Fourier Feature Mapping
        mapped_x = self.fourier_mapping(x)
        
        # 2. Pass through the MLP
        for i in range(len(self.layers) - 1):
            mapped_x = self.activation(self.layers[i](mapped_x))
        
        raw_output = self.layers[-1](mapped_x)
        
        # 3. Normalize the output vector
        norm = torch.norm(raw_output, p=2, dim=1, keepdim=True)
        normalized_output = raw_output / (norm + self.epsilon)
        
        return normalized_output

# ==============================================================================
#  (原始) 标准PINN模型 (保留用于对比)
# ==============================================================================
class PINN(nn.Module):
    """
    Original Physics-Informed Neural Network model. (3D Version)
    """
    def __init__(self, layer_sizes, epsilon=1e-8):
        super(PINN, self).__init__()
        self.activation = nn.Tanh()
        self.epsilon = epsilon
        
        self.layers = nn.ModuleList([
            nn.Linear(layer_sizes[i], layer_sizes[i+1]) for i in range(len(layer_sizes) - 1)
        ])
        
        for layer in self.layers:
            if isinstance(layer, nn.Linear):
                nn.init.xavier_uniform_(layer.weight)
                nn.init.zeros_(layer.bias)

    def forward(self, x):
        for i in range(len(self.layers) - 1):
            x = self.activation(self.layers[i](x))
        
        raw_output = self.layers[-1](x)
        
        norm = torch.norm(raw_output, p=2, dim=1, keepdim=True)
        normalized_output = raw_output / (norm + self.epsilon)
        
        return normalized_output

# utils.py (追加内容)

class SmoothHashPINN(nn.Module):
    def __init__(self, bounds_min, bounds_max, config_pinn):
        super().__init__()
        # 场景边界 (用于归一化坐标)
        self.bounds_min = torch.tensor(bounds_min).float()
        self.bounds_max = torch.tensor(bounds_max).float()
        
        # 配置参数
        self.num_levels = config_pinn.HASH_NUM_LEVELS
        self.base_res = config_pinn.HASH_BASE_RES
        self.max_res = config_pinn.HASH_MAX_RES
        self.log2_hashmap_size = config_pinn.HASH_LOG2_SIZE
        self.features_per_level = config_pinn.HASH_FEATURES
        self.hash_table_size = 2 ** self.log2_hashmap_size

        # 计算几何级数分辨率
        # b = exp((ln(max) - ln(min)) / (num_levels - 1))
        b = np.exp((np.log(self.max_res) - np.log(self.base_res)) / (self.num_levels - 1))
        self.resolutions = [int(self.base_res * (b ** i)) for i in range(self.num_levels)]
        
        # 初始化哈希表参数 (Embeddings)
        # 使用 ParameterList 存储每一层的哈希表
        self.embeddings = nn.ParameterList([
            nn.Parameter(torch.nn.init.uniform_(torch.empty(self.hash_table_size, self.features_per_level), -1e-4, 1e-4))
            for _ in range(self.num_levels)
        ])
        
        # Tiny MLP Decoder
        # 输入维度 = 层数 * 每层特征数
        input_dim = self.num_levels * self.features_per_level
        self.mlp = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.SiLU(), # SiLU (Swish) 是 C_inf 光滑的，比 ReLU 更适合物理求导
            nn.Linear(64, 64),
            nn.SiLU(),
            nn.Linear(64, 3) # 输出 3D 向量 (u, v, w)
        )
        
        # 哈希常用的大质数
        self.primes = [1, 2654435761, 805459861]

    def forward(self, x):
        # x: [Batch, 3]
        device = x.device
        
        # 1. 坐标归一化到 [0, 1]
        b_min = self.bounds_min.to(device)
        b_max = self.bounds_max.to(device)
        box_size = b_max - b_min
        # 加上极小值防止除零，并限制在 [0,1] 范围内
        x_norm = (x - b_min) / (box_size + 1e-8)
        x_norm = torch.clamp(x_norm, 0.0, 1.0) 

        feat_list = []
        
        # 2. 遍历每一层分辨率进行插值
        for i, res in enumerate(self.resolutions):
            # 将归一化坐标映射到当前分辨率网格坐标
            scaled_x = x_norm * res
            
            # --- 关键：C2 连续插值逻辑 ---
            
            # 找到左下角索引 (Floor)
            x0 = scaled_x.floor().long()
            # 这里的 clamp 是防止索引越界 (虽然哈希会处理，但为了数值稳定)
            x0 = torch.clamp(x0, min=0, max=res) 
            
            # 计算小数部分
            w = scaled_x - x0.float()
            
            # Smootherstep (二阶导连续): 6t^5 - 15t^4 + 10t^3
            w_smooth = w * w * w * (w * (w * 6.0 - 15.0) + 10.0)
            
            # 执行 8 顶点哈希插值
            level_feat = self._hash_interp(x0, w_smooth, self.embeddings[i])
            feat_list.append(level_feat)
            
        # 3. 拼接所有层特征并通过 Tiny MLP
        h = torch.cat(feat_list, dim=-1) # [Batch, num_levels * features]
        out = self.mlp(h)
        return out

    def _hash_interp(self, x0, w, table):
        # x0: [N, 3] 基准网格点索引
        # w:  [N, 3] 平滑后的权重
        # table: [Size, Feat] 当前层的哈希表
        
        # 获取 8 个角的偏移量 (000, 001, ..., 111)
        # 构造 8 个角的相对坐标
        corners = []
        weights = []
        
        for dx in range(2):
            for dy in range(2):
                for dz in range(2):
                    # 计算当前角的权重乘积
                    # 如果 dx=1，取 w_x；如果 dx=0，取 (1-w_x)
                    wx = w[:, 0] if dx else 1.0 - w[:, 0]
                    wy = w[:, 1] if dy else 1.0 - w[:, 1]
                    wz = w[:, 2] if dz else 1.0 - w[:, 2]
                    weight = (wx * wy * wz).unsqueeze(-1) # [N, 1]
                    weights.append(weight)
                    
                    # 计算当前角的空间索引
                    pos = x0 + torch.tensor([dx, dy, dz], device=x0.device)
                    corners.append(pos)
        
        # 聚合结果
        result = 0
        for pos, weight in zip(corners, weights):
            # 空间哈希函数: (x*p1 ^ y*p2 ^ z*p3) % size
            h_idx = ((pos[:, 0] * self.primes[0]) ^ 
                     (pos[:, 1] * self.primes[1]) ^ 
                     (pos[:, 2] * self.primes[2])) % self.hash_table_size
            
            # 查表并加权
            val = F.embedding(h_idx, table) # using functional embedding lookup
            result += val * weight
            
        return result

# ... (您的其余辅助函数保持不变) ...
def calculate_f_d(d_tensor):
    """
    Calculates the distance weighting factor f(d) using a single, consistent formula.
    """
    factor = PINNConfig.F_D_FACTOR
    decay = PINNConfig.EXP_DECAY_RATE
    return factor * (1.0 - torch.exp(-decay * d_tensor))

def calculate_distance_and_interpolate_normals_rbf_3d(query_points, mesh, vertex_normals):
    # ... (此函数无需修改) ...
    print(f"  - (评估) 正在为 {len(query_points)} 个点计算距离和法向 (RBF插值法)...")
    start_time = time.time()
    source_points = mesh.vertices
    tree = KDTree(source_points)
    distances, _ = tree.query(query_points, k=1)
    rbf_nx = Rbf(source_points[:, 0], source_points[:, 1], source_points[:, 2], vertex_normals[:, 0], function='multiquadric')
    rbf_ny = Rbf(source_points[:, 0], source_points[:, 1], source_points[:, 2], vertex_normals[:, 1], function='multiquadric')
    rbf_nz = Rbf(source_points[:, 0], source_points[:, 1], source_points[:, 2], vertex_normals[:, 2], function='multiquadric')
    interp_nx = rbf_nx(query_points[:, 0], query_points[:, 1], query_points[:, 2])
    interp_ny = rbf_ny(query_points[:, 0], query_points[:, 1], query_points[:, 2])
    interp_nz = rbf_nz(query_points[:, 0], query_points[:, 1], query_points[:, 2])
    interpolated_normals = np.vstack([interp_nx, interp_ny, interp_nz]).T
    norms = np.linalg.norm(interpolated_normals, axis=1, keepdims=True)
    norms[norms < 1e-8] = 1.0
    normalized_normals = interpolated_normals / norms
    print(f"  - RBF法向计算完成，耗时 {time.time() - start_time:.2f} 秒。")
    return distances.astype(np.float32), normalized_normals.astype(np.float32)

def find_k_closest_projections_and_interpolate_normals_3d(points, inner_mesh, inner_vertex_normals, k):
    # ... (此函数无需修改) ...
    if k == 1:
        return find_closest_projection_and_interpolate_normals_3d(points, inner_mesh, inner_vertex_normals)
    num_points = len(points)
    triangle_ids_k = np.zeros((num_points, k), dtype=np.int64)
    tree = inner_mesh.triangles_tree
    for i, p in enumerate(points):
        ids = list(tree.nearest(p, num_results=k))
        if not ids:
            _, _, single_face_id = trimesh.proximity.closest_point(inner_mesh, [p])
            triangle_ids_k[i, :] = single_face_id[0]
            continue
        ids_processed = ids[:k]
        num_found = len(ids_processed)
        if num_found < k:
            ids_processed.extend([ids_processed[-1]] * (k - num_found))
        triangle_ids_k[i, :] = ids_processed
    triangles_k_verts = inner_mesh.vertices[inner_mesh.faces[triangle_ids_k]]
    points_repeated = np.repeat(points, k, axis=0)
    triangles_flat_verts = triangles_k_verts.reshape(-1, 3, 3)
    closest_points_flat = trimesh.triangles.closest_point(triangles_flat_verts, points_repeated)
    distances_flat = np.linalg.norm(points_repeated - closest_points_flat, axis=1)
    distances_k = distances_flat.reshape(num_points, k)
    bary_flat = trimesh.triangles.points_to_barycentric(triangles_flat_verts, closest_points_flat)
    normals_k_verts = inner_vertex_normals[inner_mesh.faces[triangle_ids_k]]
    bary_k = bary_flat.reshape(num_points, k, 3)
    bary_k_expanded = bary_k[..., np.newaxis]
    interpolated_normals_k = np.sum(bary_k_expanded * normals_k_verts, axis=2)
    norms = np.linalg.norm(interpolated_normals_k, axis=2, keepdims=True)
    interpolated_normals_k = np.divide(interpolated_normals_k, norms, out=np.zeros_like(interpolated_normals_k), where=norms!=0)
    weights = 1.0 / (distances_k + 1e-9)
    weights /= np.sum(weights, axis=1, keepdims=True)
    final_distances = np.sum(distances_k * weights, axis=1)
    weighted_normals = interpolated_normals_k * weights[..., np.newaxis]
    final_normals = np.sum(weighted_normals, axis=1)
    final_norm = np.linalg.norm(final_normals, axis=1, keepdims=True)
    final_normals = np.divide(final_normals, final_norm, out=np.zeros_like(final_normals), where=final_norm!=0)
    return final_distances.astype(np.float32), final_normals.astype(np.float32)

def find_closest_projection_and_interpolate_normals_3d(points, inner_mesh, inner_vertex_normals):
    # ... (此函数无需修改) ...
    closest_points, distances, triangle_id = trimesh.proximity.closest_point(inner_mesh, points)
    triangles = inner_mesh.faces[triangle_id]
    verts = inner_mesh.vertices
    barycentric_coords = trimesh.triangles.points_to_barycentric(
        triangles=verts[triangles], points=closest_points
    )
    normals_A = inner_vertex_normals[triangles[:, 0]]
    normals_B = inner_vertex_normals[triangles[:, 1]]
    normals_C = inner_vertex_normals[triangles[:, 2]]
    interpolated_normals = (barycentric_coords[:, 0, np.newaxis] * normals_A +
                            barycentric_coords[:, 1, np.newaxis] * normals_B +
                            barycentric_coords[:, 2, np.newaxis] * normals_C)
    norm = np.linalg.norm(interpolated_normals, axis=1, keepdims=True)
    interpolated_normals = np.divide(interpolated_normals, norm, out=np.zeros_like(interpolated_normals), where=norm!=0)
    return distances.astype(np.float32), interpolated_normals.astype(np.float32)

def evaluate_pinn_field_3d(model, points_xyz_np, inner_mesh, inner_vertex_normals):
    # ... (此函数无需修改) ...
    model.eval()
    with torch.no_grad():
        distances_np, normals_np = find_k_closest_projections_and_interpolate_normals_3d(
            points_xyz_np, inner_mesh, inner_vertex_normals, k=PINNConfig.K_NEIGHBORS
        )
        points_xyz_tensor = torch.tensor(points_xyz_np, dtype=torch.float32).to(General.DEVICE)
        distances_d_tensor = torch.tensor(distances_np, dtype=torch.float32).to(General.DEVICE).unsqueeze(1)
        normals_bc_tensor = torch.tensor(normals_np, dtype=torch.float32).to(General.DEVICE)
        augmented_input = torch.cat([points_xyz_tensor, distances_d_tensor], dim=1)
        network_output = model(augmented_input)
        f_d = calculate_f_d(distances_d_tensor)
        u_hat = PINNConfig.HYBRID*normals_bc_tensor + f_d * network_output
        return u_hat.cpu().numpy()

# utils.py

import torch

def compute_laplacian(model, x_input, eps=1e-3):
    """
    [优化版] 使用有限差分法 (Finite Difference) 近似计算拉普拉斯算子。
    相比自动求导，这只需要前向传播，速度快10倍以上，显存占用极低。
    
    Args:
        model: 神经网络模型，用于计算 u(x+eps) 等
        x_input: 输入坐标点 [N, 3]
        eps: 差分步长，建议 1e-3 或 1e-4
    Returns:
        laplacian: 每个分量的拉普拉斯值 [N, 3]
    """
    #return torch.zeros_like(x_input)
    # 1. 计算中心点的值
    u_center = model(x_input)
    
    # 初始化拉普拉斯结果，形状与输出一致
    laplacian_val = torch.zeros_like(u_center)
    
    # 2. 对 x, y, z 三个维度分别进行差分
    for i in range(3):
        # 创建偏移向量，例如 [eps, 0, 0]
        offset = torch.zeros_like(x_input)
        offset[:, i] = eps
        
        # 计算偏移后的坐标
        x_plus = x_input + offset
        x_minus = x_input - offset
        
        # 前向传播计算 u(x+e) 和 u(x-e)
        # 注意：这里会自动构建关于模型参数的计算图，用于反向传播
        u_plus = model(x_plus)
        u_minus = model(x_minus)
        
        # 中心差分公式: f''(x) ≈ (f(x+e) - 2f(x) + f(x-e)) / eps^2
        diff_second_order = (u_plus + u_minus - 2 * u_center) / (eps ** 2)
        
        # 累加到拉普拉斯算子 (Laplacian = d2x + d2y + d2z)
        laplacian_val += diff_second_order
    
    return laplacian_val


def compute_laplacian_autograd(model, points_xyz):
    """
    使用 PyTorch Autograd 计算拉普拉斯算子 (Laplacian)。
    Laplacian(u) = d2u/dx2 + d2u/dy2 + d2u/dz2
    
    参数:
        model: 神经网络模型
        points_xyz: 输入坐标点 Tensor [N, 3]
    返回:
        laplacian: 计算出的拉普拉斯值 [N, Output_Dim]
    """
    # 确保输入点需要计算梯度
    if not points_xyz.requires_grad:
        points_xyz.requires_grad_(True)
    
    # 1. 前向传播
    u = model(points_xyz)  # 输出可能是 [N, 3] (向量场) 或 [N, 1] (标量场)
    
    laplacian_list = []
    
    # 针对输出的每一个维度分别计算拉普拉斯 (例如 u_x, u_y, u_z)
    output_dim = u.shape[1]
    
    for i in range(output_dim):
        u_comp = u[:, i]
        
        # 2. 一阶导数 (Gradient): du_i / dxyz
        # create_graph=True 是必须的，因为我们还需要对它求导（二阶导）
        grads = torch.autograd.grad(
            outputs=u_comp,
            inputs=points_xyz,
            grad_outputs=torch.ones_like(u_comp),
            create_graph=True,
            retain_graph=True,
            only_inputs=True
        )[0]
        
        # 3. 二阶导数 (Divergence of Gradient): d2u_i / dx2 + ...
        laplacian_comp = 0
        # 遍历空间维度 x, y, z (j=0,1,2)
        for j in range(3):
            # 对梯度向量的第 j 分量，关于第 j 个坐标求导
            grad_2 = torch.autograd.grad(
                outputs=grads[:, j],
                inputs=points_xyz,
                grad_outputs=torch.ones_like(grads[:, j]),
                create_graph=True,
                retain_graph=True,
                only_inputs=True
            )[0]
            # 累加对角线元素 (d2u/dx2, d2u/dy2, d2u/dz2)
            laplacian_comp += grad_2[:, j]
            
        laplacian_list.append(laplacian_comp)
        
    # 堆叠结果 [N, Output_Dim]
    laplacian = torch.stack(laplacian_list, dim=1)
    return laplacian