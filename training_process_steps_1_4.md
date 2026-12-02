# 模型训练流程梳理：步骤 1-4

本文档整理当前代码中模型训练前四个阶段的主要逻辑、关键概念、输入输出，以及涉及的 `config.py` 参数。

相关主文件：

- `train_model_3d.py`：训练主流程
- `config.py`：训练配置、模型配置、路径配置
- `utils.py`：模型结构、方向场计算、几何辅助函数

---

## 第一步：读取输入网格，提取内外边界

### 1.1 代码入口

训练主流程从 `train_model_3d.py` 的主函数开始：

```python
raw_inner_mesh, raw_outer_mesh, outer_vertex_normals = read_vtk_and_extract_boundaries(Files.INPUT_VTK)
```

对应函数：

```python
def read_vtk_and_extract_boundaries(vtk_file_path):
```

当前输入文件来自 `config.py`：

```python
class Files:
    INPUT_VTK = "pl002.vtk"
```

### 1.2 这一步的目标

模型训练不是直接读取任意表面，而是从已有的三棱柱边界层网格中提取：

- `inner_mesh`：内边界，也就是贴近物体表面的那一层三角面
- `outer_mesh`：外边界，也就是三棱柱另一侧的外层三角面
- `outer_vertex_normals`：从内边界指向外边界的推进方向

这些数据会作为后续训练方向场的几何基础。

### 1.3 WEDGE 单元如何拆成内外边界

代码期望输入 VTK 是 `UnstructuredGrid`，并且其中包含 `WEDGE` 单元：

```python
if pv.CellType.WEDGE not in grid.celltypes:
    raise ValueError(...)
```

一个 WEDGE 三棱柱有 6 个顶点：

```python
p0, p1, p2, p3, p4, p5 = cell
```

代码默认：

```python
inner_faces_orig_indices.append([p0, p1, p2])
outer_faces_orig_indices.append([p3, p4, p5])
```

也就是说：

- `[p0, p1, p2]` 被认为是内层三角面
- `[p3, p4, p5]` 被认为是外层三角面

因此，这一步强烈依赖 WEDGE 顶点顺序。如果输入网格的点顺序不符合这个假设，内外边界和推进方向都可能被提错。

### 1.4 外边界方向如何计算

代码通过三棱柱对应顶点之间的连线计算推进方向：

```python
side_edges = {
    p3: points[p3] - points[p0],
    p4: points[p4] - points[p1],
    p5: points[p5] - points[p2]
}
```

也就是：

```text
p0 -> p3
p1 -> p4
p2 -> p5
```

这些向量被单位化后，作为外边界顶点的目标方向。

这里的 `outer_vertex_normals` 更准确地说不是传统几何外法向，而是：

```text
从内边界推向外边界的目标推进方向
```

### 1.5 为什么转成 Trimesh

提取出内外边界三角面后，代码构造：

```python
inner_mesh = trimesh.Trimesh(vertices=points, faces=inner_faces_orig_indices, process=True)
outer_mesh = trimesh.Trimesh(vertices=points, faces=outer_faces_orig_indices, process=True)
```

后续很多几何操作都依赖 `trimesh`，例如：

- 顶点法向计算
- 表面采样
- 最近点查询
- 三角面投影
- R-tree 空间加速查询

### 1.6 本步骤输出

第一步输出：

```python
raw_inner_mesh
raw_outer_mesh
outer_vertex_normals
```

它们会传入第二步做归一化和法向处理。

---

## 第二步：几何预处理和归一化

### 2.1 代码入口

主流程中：

```python
norm_inner_mesh, center, scale = normalize_mesh_3d(raw_inner_mesh)
```

然后外边界使用同一组 `center` 和 `scale`：

```python
raw_outer_mesh.vertices -= center
raw_outer_mesh.vertices /= scale
norm_outer_mesh = raw_outer_mesh
```

对应函数：

```python
def normalize_mesh_3d(mesh):
```

### 2.2 为什么需要归一化

原始 VTK 文件中的几何可能有不同尺度和不同位置。如果直接把原始坐标喂给神经网络，训练会受到坐标尺度影响，优化会更困难。

归一化的目标是：

```text
把任意位置、任意尺度的几何移动到原点附近，并缩放到相对统一的尺度
```

这样模型训练更稳定。

### 2.3 归一化公式

代码核心逻辑：

```python
mesh.fix_normals()
center = mesh.bounds.mean(axis=0)
scale = mesh.scale
mesh.vertices -= center
mesh.vertices /= scale
```

也就是：

```text
新坐标 = (原坐标 - center) / scale
```

其中：

- `center`：轴对齐包围盒中心
- `scale`：模型整体尺度，通常接近包围盒对角线长度

### 2.4 包围盒是否紧贴模型

`mesh.bounds` 得到的是轴对齐包围盒，也叫 AABB。

它由所有顶点坐标的最小值和最大值决定：

```text
[xmin, ymin, zmin]
[xmax, ymax, zmax]
```

所以它在 x/y/z 三个坐标方向上紧贴模型极值。

但它不是任意方向旋转后的最小包围盒。如果模型斜放，包围盒仍然沿全局坐标轴包住模型。

### 2.5 为什么外边界必须用同一套归一化参数

内边界和外边界原本处在同一个物理坐标系中。

如果分别归一化，内外边界的相对距离和空间关系会被破坏。

因此代码以 `inner_mesh` 计算出的 `center` 和 `scale` 为基准，同时作用于外边界：

```python
raw_outer_mesh.vertices -= center
raw_outer_mesh.vertices /= scale
```

这样可以保持内外边界之间的真实相对位置。

### 2.6 顶点法向

归一化后，代码计算内边界顶点法向：

```python
inner_vertex_normals = get_angle_weighted_vertex_normals(norm_inner_mesh)
```

函数定义：

```python
def get_angle_weighted_vertex_normals(mesh):
    return mesh.vertex_normals.astype(np.float32)
```

需要注意：函数名叫角度加权顶点法向，但当前代码实际直接使用的是 `trimesh` 的 `mesh.vertex_normals`。

### 2.7 角度加权顶点法向的概念

一个顶点通常会被多个三角面共享。每个相邻三角面都有自己的面法向。顶点法向需要把这些面法向合成一个方向。

角度加权法向的常见公式是：

```text
n_vertex = normalize(sum(theta_i * n_face_i))
```

其中：

- `n_face_i`：第 i 个相邻三角面的面法向
- `theta_i`：该三角面在当前顶点处的内角
- `normalize`：单位化

如果一个顶点被 4 个面片共享，就考虑 4 个面片；如果被 5 个面片共享，就考虑 5 个面片。

这种方法适合光滑曲面，但在机翼-机身连接、尖角、折角等特征边处可能会把真实特征抹平。因为这些位置的真实法向可能本来就是多值的。

### 2.8 本步骤输出

第二步输出：

```python
norm_inner_mesh
norm_outer_mesh
inner_vertex_normals
center
scale
```

其中 `center` 和 `scale` 后续会被保存，用于生成阶段复现训练时的归一化坐标系。

---

## 第三步：构造训练样本

### 3.1 代码入口

主流程调用：

```python
model, viz_data = solve_potential_field_with_pinn_3d(
    inner_mesh_data,
    norm_outer_mesh,
    outer_vertex_normals
)
```

对应函数：

```python
def solve_potential_field_with_pinn_3d(inner_mesh_data, outer_mesh, outer_vertex_normals):
```

这一阶段的目标是：

```text
把归一化后的几何边界转成神经网络可训练的数据点和监督目标
```

### 3.2 三类训练点

训练样本主要分成三类：

1. 域内点 `domain_pts_xyz`
2. 外边界点 `p_bc_outer_xyz`
3. 内边界点 `p_bc_inner_xyz`

它们分别负责：

```text
域内点：约束方向场平滑
外边界点：约束外边界处的目标推进方向
内边界点：约束物面处的初始推进方向
```

### 3.3 域内点

域内点通过：

```python
domain_pts_xyz = sample_points_in_domain_3d(outer_mesh, inner_mesh, inner_vertex_normals)
```

生成方式主要包括：

- 用 TetGen 在内外边界之间做四面体剖分，得到内部点
- 沿内边界法向增加近壁分层点

近壁分层距离：

```python
push_distances = [0.01, 0.001, 0.0001]
```

如果域内点过多，会下采样到：

```python
Training.NUM_DOMAIN_POINTS = 5000
```

域内点主要用于 HashGrid 模式下的平滑损失。

### 3.4 外边界点

外边界点来自外边界表面采样：

```python
bc_outer_points_xyz, face_indices = trimesh.sample.sample_surface(
    outer_mesh,
    count=TrainConfig.NUM_OUTTER_BOUNDARY_POINTS
)
```

配置：

```python
Training.NUM_OUTTER_BOUNDARY_POINTS = 500
```

外边界点的目标方向来自 `outer_vertex_normals` 在三角面上的插值。

代码会计算采样点所在三角形的重心坐标，并插值得到：

```python
bc_outer_target_normals_np
```

这就是外边界监督目标。

### 3.5 `bc_outer_distances` 和 `bc_outer_inner_normals_np`

外边界点还会计算：

```python
bc_outer_distances, bc_outer_inner_normals_np = find_k_closest_projections_and_interpolate_normals_3d(
    bc_outer_points_xyz,
    inner_mesh,
    inner_vertex_normals,
    PINNConfig.K_NEIGHBORS
)
```

其中：

- `bc_outer_distances`：每个外边界点到内边界/物面的距离
- `bc_outer_inner_normals_np`：每个外边界点投影回内边界后，对应位置的内边界参考法向

它们用于构造外边界处的预测方向：

```python
u_hat_bc_outer = PINNConfig.HYBRID * bc_outer_inner_normals_tensor + f_d_bc_outer * net_out_bc_outer
```

也就是：

```text
预测方向 = 少量内边界参考法向 + 距离权重 * 网络输出
```

这里的距离权重为：

```python
f(d) = F_D_FACTOR * (1 - exp(-EXP_DECAY_RATE * d))
```

相关配置：

```python
PINN.K_NEIGHBORS = 20
PINN.F_D_FACTOR = 1.0
PINN.EXP_DECAY_RATE = 200.0
PINN.HYBRID = 0.05
```

### 3.6 内边界点

内边界点来自物面顶点。

如果顶点数量超过配置数量，则按曲率重要性采样：

```python
if num_inner_vertices > TrainConfig.NUM_INNTER_BOUNDARY_POINTS:
    p_bc_inner_xyz_np, target_bc_inner_np = sample_inner_boundary_points_by_curvature(...)
else:
    p_bc_inner_xyz_np = inner_mesh.vertices.astype(np.float32)
    target_bc_inner_np = inner_vertex_normals.astype(np.float32)
```

配置：

```python
Training.NUM_INNTER_BOUNDARY_POINTS = 5000
```

内边界点的目标方向就是内边界顶点法向：

```python
target_bc_inner = inner_vertex_normals
```

内边界点距离为 0：

```python
d_bc_inner_np = np.zeros((len(p_bc_inner_xyz_np), 1), dtype=np.float32)
```

### 3.7 本步骤涉及的 config 参数

```python
Training.NUM_DOMAIN_POINTS = 5000
```

域内点最大数量，用于平滑损失。

```python
Training.NUM_OUTTER_BOUNDARY_POINTS = 500
```

外边界采样点数量。

```python
Training.NUM_INNTER_BOUNDARY_POINTS = 5000
```

内边界采样点数量。

```python
PINN.K_NEIGHBORS = 20
```

最近投影和法向插值使用的邻近三角面数量。数值越大，结果越平滑，但也越可能抹平特征。

```python
PINN.F_D_FACTOR = 1.0
PINN.EXP_DECAY_RATE = 200.0
PINN.HYBRID = 0.05
```

控制方向混合公式中距离权重和内边界参考法向的影响。

---

## 第四步：初始化模型和优化器

### 4.1 代码入口

在 `solve_potential_field_with_pinn_3d()` 中，准备好训练数据后，代码判断模型类型：

```python
is_hash_mode = (PINNConfig.MODEL_TYPE == "HashGrid")
```

对应配置：

```python
PINN.MODEL_TYPE = "HashGrid"
```

当前默认使用 HashGrid 模型。

### 4.2 两种模型分支

代码支持两种模型：

```text
HashGrid -> SmoothHashPINN
MLP      -> PINN
```

当前配置为：

```python
MODEL_TYPE = "HashGrid"
```

因此实际初始化：

```python
pinn_model = SmoothHashPINN(b_min, b_max, PINNConfig).to(General.DEVICE)
```

### 4.3 HashGrid 模型的空间范围

HashGrid 初始化前会计算空间包围范围：

```python
all_verts = np.vstack([inner_mesh.vertices, outer_mesh.vertices])
b_min = all_verts.min(0) - 0.1
b_max = all_verts.max(0) + 0.1
```

这个范围用于把输入点坐标归一化到 HashGrid 编码空间中。

额外减加 `0.1` 是为了给边界外留一点余量。

### 4.4 SmoothHashPINN 的结构

`SmoothHashPINN` 定义在 `utils.py` 中：

```python
class SmoothHashPINN(nn.Module):
```

它可以理解为：

```text
多分辨率 HashGrid 编码器 + Tiny MLP
```

输入：

```text
(x, y, z)
```

输出：

```text
(vx, vy, vz)
```

也就是三维方向修正量。

HashGrid 会在多个分辨率层级上对输入坐标进行哈希查表和三线性插值，然后把所有层的特征拼接起来，送入一个小 MLP。

### 4.5 HashGrid 相关 config 参数

```python
PINN.HASH_NUM_LEVELS = 16
```

多分辨率层数。层数越多，越能同时表达粗尺度和细尺度变化。

```python
PINN.HASH_BASE_RES = 16
```

最粗层网格分辨率。

```python
PINN.HASH_MAX_RES = 512
```

最细层网格分辨率。数值越大，空间切分越细，越能表达小尺度局部变化，但也可能更容易震荡或过拟合。

```python
PINN.HASH_LOG2_SIZE = 19
```

哈希表大小为：

```text
2^19
```

哈希表越大，冲突越少，显存占用越高。

```python
PINN.HASH_FEATURES = 2
```

每一层每个哈希格点存储的特征维度。

当前编码维度为：

```text
HASH_NUM_LEVELS * HASH_FEATURES = 16 * 2 = 32
```

如果改成 `HASH_FEATURES = 3`，编码维度变成：

```text
16 * 3 = 48
```

这会增强表达容量，但也会增加参数量、显存占用和过拟合风险。

### 4.6 `HASH_FEATURES` 和 `HASH_MAX_RES` 的区别

二者都会增强表达能力，但作用不同：

```text
HASH_FEATURES：每个格点能存多少信息
HASH_MAX_RES：最细网格切得有多细
```

可以理解为：

```text
HASH_FEATURES 像加宽信息通道
HASH_MAX_RES 像提高空间分辨率
```

如果复杂几何的小尺度方向变化表达不出来，可以优先考虑提高 `HASH_MAX_RES`。

如果整体表达容量不足、loss 难以下降，可以考虑提高 `HASH_FEATURES`。

如果方向场已经出现局部震荡、交叉或杂乱，盲目提高这两个参数可能会让问题更严重。

### 4.7 普通 MLP 分支

如果配置改为：

```python
MODEL_TYPE = "MLP"
```

代码会初始化：

```python
pinn_model = PINN(PINNConfig.NETWORK_LAYERS).to(General.DEVICE)
```

对应配置：

```python
PINN.NETWORK_LAYERS = [4, 256, 512, 512, 256, 128, 128, 64, 32, 3]
```

MLP 输入为：

```text
(x, y, z, d)
```

输出为：

```text
(vx, vy, vz)
```

其中 `d` 是当前点到内边界的距离。

### 4.8 优化器初始化

HashGrid 模式下：

```python
optimizer_adam = torch.optim.Adam([
    {'params': [pinn_model.embeddings], 'lr': TrainConfig.LR_HASH_EMBEDDING},
    {'params': pinn_model.mlp.parameters(), 'lr': TrainConfig.LR_HASH_NET}
], betas=(0.9, 0.99), eps=1e-15)
```

这里把参数分为两组：

- `pinn_model.embeddings`：HashGrid 哈希特征表
- `pinn_model.mlp.parameters()`：后面的 Tiny MLP

对应学习率：

```python
Training.LR_HASH_EMBEDDING = 1e-2
Training.LR_HASH_NET = 1e-3
```

HashGrid embedding 学习率更大，因为它是局部查表参数，更新相对稀疏。

Tiny MLP 是全局共享网络，影响范围更大，因此学习率较小。

MLP 模式下：

```python
optimizer_adam = torch.optim.Adam(pinn_model.parameters(), lr=TrainConfig.LEARNING_RATE)
```

对应配置：

```python
Training.LEARNING_RATE = 1e-4
```

### 4.9 学习率的作用

学习率决定每次参数更新时沿梯度方向走多大一步：

```text
新参数 = 旧参数 - 学习率 * 梯度
```

学习率太小：

- loss 下降慢
- 训练时间变长
- 可能训练结束仍未收敛

学习率太大：

- loss 可能震荡
- 训练不稳定
- 甚至发散

### 4.10 设备配置

模型会被移动到：

```python
General.DEVICE
```

对应配置：

```python
General.USE_DEVICE = "cuda"
```

如果 CUDA 可用，则使用：

```python
torch.device("cuda:0")
```

否则回退到 CPU。

HashGrid 模式通常强依赖 GPU，否则训练速度会很慢。

### 4.11 Loss 日志初始化

模型和优化器初始化后，代码创建 loss 记录文件：

```python
log_dir = "hash" if is_hash_mode else "old"
loss_log_path = f"{log_dir}/loss_log.csv"
```

HashGrid 模式记录：

```text
Epoch, Total_Loss, BC_Outer_Loss, BC_Inner_Loss, Smooth_Loss
```

MLP 模式记录：

```text
Epoch, Total_Loss, BC_Outer_Loss, BC_Inner_Loss
```

---

## 前四步总结

前四步完成的是正式训练前的准备工作：

1. 从 VTK/WEDGE 网格中提取内边界、外边界和目标推进方向。
2. 对几何进行归一化，并计算内边界顶点法向。
3. 从内边界、外边界和域内空间构造训练样本。
4. 根据配置初始化 HashGrid 或 MLP 模型，并创建优化器。

经过这四步后，模型还没有真正开始学习，但训练所需的几何数据、监督目标、模型结构、优化器和日志文件都已经准备完毕。
