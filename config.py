# config.py
import torch
import os

# ==============================================================================
#  General Settings
# ==============================================================================
class General:
# 1. 首先尝试检测 CUDA
    if torch.cuda.is_available():
        # 对于 PyTorch，NVIDIA 显卡永远从 0 开始编号，忽略集显
        # 所以这里必须写 "cuda:0"，不要写 "cuda:1"
        DEVICE = torch.device("cuda:0")
        
        # 获取显卡名称并打印，让你确认用的是哪张卡
        gpu_name = torch.cuda.get_device_name(0)
        print(f"\n{'='*60}")
        print(f"[System] 成功激活独立显卡！")
        print(f"[System] 当前使用设备: {gpu_name}")
        print(f"[System] PyTorch CUDA 版本: {torch.version.cuda}")
        print(f"{'='*60}\n")
        
    else:
        # 2. 如果检测不到，抛出红色警告并暂停，防止你误以为在用显卡跑
        DEVICE = torch.device("cpu")
        print(f"\n{'!'*60}")
        print(f"[错误] PyTorch 未检测到 NVIDIA 显卡！代码已回退到 CPU 运行。")
        print(f"[原因可能]：")
        print(f"  1. 你安装了 CPU 版本的 PyTorch（请重新安装 CUDA 版）。")
        print(f"  2. 显卡驱动过旧（请打开 GeForce Experience 更新驱动）。")
        print(f"{'!'*60}\n")
        
        # 如果你想强制终止程序以免浪费时间，可以取消下面这行的注释
        # sys.exit("错误：未检测到 GPU，停止训练。")

# ==============================================================================
#  File Paths
# ==============================================================================
class Files:
    # Input for training
    INPUT_VTK = "latest.vtk"
    #INPUT_STL = "Bullet001.stl"
    # Shared outputs/inputs
    MODEL_SAVE = "old/pinn_model_3d.pth"
    GEOMETRY_SAVE = "old/geometry_data_3d.npz"
    #for hash 
    MODEL_SAVE_HASH = "hash/pinn_model_3d.pth"
    GEOMETRY_SAVE_HASH = "hash/geometry_data_3d.npz"

    # Visualization and final output
    BOUNDARY_VIZ = "old/boundary_conditions_3d.vtk"
    SOLUTION_VIZ = "old/pinn_solution_3d.vtk"
    FINAL_PRISM_MESH = "old/pinn_prism_mesh_3d.vtk"
    #for hash
    BOUNDARY_VIZ_HASH = "hash/boundary_conditions_3d.vtk"
    SOLUTION_VIZ_HASH = "hash/pinn_solution_3d.vtk"
    FINAL_PRISM_MESH_HASH = "hash/pinn_prism_mesh_3d.vtk"

# ==============================================================================
#  PINN Model & Physics Definition (Shared between training and generation)
# ==============================================================================
class PINN:
    # --- [新增] 模型选择开关 ---
    # "MLP": 使用原来的多层感知机 (Baseline)
    # "HashGrid": 使用 Instant NGP 风格的多分辨率哈希编码 (New Method)
    MODEL_TYPE = "HashGrid"  # <--- 修改这里来切换模型 "MLP" 或 "HashGrid"
    #MODEL_TYPE = "MLP"
    # --- 1. 原有的 MLP 配置 (MODEL_TYPE="MLP" 时使用) ---
    # Network architecture: Input(x,y,z,d), Output(correction_vx, correction_vy, correction_vz)
    NETWORK_LAYERS = [4, 256, 512, 512, 256, 128, 128, 64, 32, 3]
    FOURIER_EMBED_DIMS = 256
    FOURIER_SCALE = 10.0
    
    # --- 2. [新增] HashGrid 配置 (MODEL_TYPE="HashGrid" 时使用) ---
    HASH_NUM_LEVELS = 16       # 哈希网格层级数 (论文建议 16)
    HASH_BASE_RES = 16         # 最粗层分辨率
    HASH_MAX_RES = 2048        # 最细层分辨率 (根据场景复杂度可调整)
    HASH_LOG2_SIZE = 19        # 哈希表大小 2^19 (约50万条目，显存占用小)
    HASH_FEATURES = 2          # 每层特征维度 (通常为 2)
    
    # --- 通用参数 ---
    # Parameters for the distance weighting function f(d)
    # The formula is: u_hat = normal + f(d) * network_output
    F_D_FACTOR = 1.0
    K_NEIGHBORS = 20 
    EXP_DECAY_RATE = 20.0
    HYBRID = 0.1

# ==============================================================================
#  Training-Specific Parameters
# ==============================================================================
class Training:
    # --- 学习率设置 ---
    LEARNING_RATE = 1e-4      # [原有] MLP 模式下的全局学习率
    
    # [新增] HashGrid 模式下的专用学习率
    # 哈希嵌入层参数通常稀疏更新，需要较大的学习率 (e.g. 1e-2)
    LR_HASH_EMBEDDING = 1e-2  
    # 后接的 Tiny MLP 需要较小的学习率
    LR_HASH_NET = 1e-3        
    
    # 迭代次数
    EPOCHS = 500
    
    # Data sampling
    NUM_DOMAIN_POINTS = 5000
    NUM_OUTTER_BOUNDARY_POINTS = 500
    NUM_INNTER_BOUNDARY_POINTS = 5000
    
    # Loss weighting
    LAMBDA_BC = 1 
    
    # Geometry for training domain
    OUTER_CUBE_HALF_SIDE = 10
    
    # 外层立方体边界损失的权重
    LAMBDA_BC_OUTER = 0.001 
    # 内层物面边界损失的权重
    LAMBDA_BC_INNER = 1
    LAMBDA_BC_INNER_MAG = 1.0
    
    # [新增] 域内 PDE (物理) 损失权重
    # 对于 HashGrid 方法，必须加上物理约束防止网格震荡
    LAMBDA_PDE = 0.1 
    # [新增] 平滑项权重 (论文建议增加平滑先验)
    # 这个值通常比较小，例如 1e-4 到 1e-3，防止过度平滑丢失细节
    LAMBDA_SMOOTH = 1e-3

# ==============================================================================
#  Mesh Generation-Specific Parameters
# ==============================================================================
class MeshGeneration:
    NUM_LAYERS = 30
    FIRST_LAYER_THICKNESS = 0.00005
    GROWTH_RATE = 1.15
