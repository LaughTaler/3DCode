# config.py
import torch

# ==============================================================================
#  General Settings
# ==============================================================================
class General:
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ==============================================================================
#  File Paths
# ==============================================================================
class Files:
    # Input for training
    INPUT_VTK = "latest.vtk"
    #INPUT_STL = "Bullet001.stl"
    # Shared outputs/inputs
    MODEL_SAVE = "pinn_model_3d.pth"
    GEOMETRY_SAVE = "geometry_data_3d.npz"
    
    # Visualization and final output
    BOUNDARY_VIZ = "boundary_conditions_3d.vtk"
    SOLUTION_VIZ = "pinn_solution_3d.vtk"
    FINAL_PRISM_MESH = "pinn_prism_mesh_3d.vtk"
    BOUNDARY_VIZ = "boundary_conditions_3d.vtk"

# ==============================================================================
#  PINN Model & Physics Definition (Shared between training and generation)
# ==============================================================================
class PINN:
    # Network architecture: Input(x,y,z,d), Output(correction_vx, correction_vy, correction_vz)
    NETWORK_LAYERS = [4, 256,512,512,256, 128,128,64,32,3]
    FOURIER_EMBED_DIMS = 256  # Output dimension of the Fourier embedding. 256 is a good start.
    FOURIER_SCALE = 10.0      # Frequency scale. 10 is a good default.
    # Parameters for the distance weighting function f(d)
    # The formula is: u_hat = normal + f(d) * network_output
    # f(d) = F_D_FACTOR * (1.0 - exp(-EXP_DECAY_RATE * d))
    F_D_FACTOR = 1.0
    K_NEIGHBORS = 20 
    EXP_DECAY_RATE = 20.0 # Controls how quickly f(d) saturates to F_D_FACTOR
    HYBRID=0.1

# ==============================================================================
#  Training-Specific Parameters
# ==============================================================================
class Training:
    # Learning parameters
    LEARNING_RATE = 1e-4
    EPOCHS = 100000 # Increased for better convergence
    
    # Data sampling
    NUM_DOMAIN_POINTS = 5000
    NUM_OUTTER_BOUNDARY_POINTS = 500
    NUM_INNTER_BOUNDARY_POINTS = 5000
    
    # Loss weighting
    LAMBDA_BC = 1 # Weight for the outer boundary condition loss
    
    # Geometry for training domain
    OUTER_CUBE_HALF_SIDE = 10
    
        # 外层立方体边界损失的权重。这个边界条件更重要，因为它定义了场的整体形态。
    LAMBDA_BC_OUTER = 0.001  # 给予更大的权重
    # 内层物面边界损失的权重。由于 u_hat 的构造，这个损失理论上应为0，
    # 但我们仍可设置一个权重以在结构上包含它。
    LAMBDA_BC_INNER = 1
    LAMBDA_BC_INNER_MAG = 1.0  # <--- 新增：内边界模长损失的权重

# ==============================================================================
#  Mesh Generation-Specific Parameters
# ==============================================================================
class MeshGeneration:
    NUM_LAYERS = 30
    FIRST_LAYER_THICKNESS = 0.00005
    GROWTH_RATE = 1.15
