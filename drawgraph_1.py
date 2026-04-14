from graphviz import Digraph

# 创建一个有向图，设置全局属性
dot = Digraph('Detailed_Hexahedral_Meshing_Roadmap', comment='基于扫掠法的六面体网格生成技术路线图')
dot.attr(rankdir='TB', splines='ortho', label='基于扫掠法的六面体网格生成技术路线图', labelloc='t', fontsize='28', fontname='SimHei')
dot.attr('graph', dpi='300') # 设置输出PNG的DPI为300，提高清晰度

# 定义全局节点和边的样式
dot.attr('node', style='rounded,filled', fontname='SimHei', fontsize='12')
dot.attr('edge', fontname='SimHei', fontsize='10')

# --- 输入 ---
dot.node('input', '输入: 复杂几何构型 (B-Rep)', shape='parallelogram', fillcolor='#EFEFEF', style='filled,bold')

# --- 阶段一：几何预处理与分解 ---
with dot.subgraph(name='cluster_phase1') as c:
    c.attr(label='阶段一: 复杂扫掠体特征识别与自动分解算法模块研发', style='filled', color='#FFF5E1', fontname='SimHei', fontsize='18')
    c.node('p1_rec', ' 扫掠特征识别\n(判定源/目标/侧面)', shape='box', fillcolor='#FFE0B2')
    c.node('p1_dec_mm', ' 多源多目标体分解', shape='box', fillcolor='#FFCC80')
    c.node('p1_imprint', '关键技术: 压印(Imprint)\n算法: 基于Delaunay三角化的布尔运算', shape='note', fillcolor='#FFB74D', style='filled,bold')
    c.node('p1_dec_ms', ' 多源单目标体分解', shape='box', fillcolor='#FFA726')
    c.node('p1_vface', '关键技术: 引入控制环与虚面', shape='note', fillcolor='#FF9800', style='filled,bold')
    c.node('p1_output', '输出: 单源单目标\n简单体集合', shape='cylinder', fillcolor='#E0E0E0', style='filled,bold')
    
    c.edge('p1_rec', 'p1_dec_mm')
    c.edge('p1_dec_mm', 'p1_imprint', style='dashed')
    c.edge('p1_dec_mm', 'p1_dec_ms', label='降维')
    c.edge('p1_dec_ms', 'p1_vface', style='dashed')
    c.edge('p1_dec_ms', 'p1_output', label='完成分解')

# --- 阶段二：单体网格生成 ---
with dot.subgraph(name='cluster_phase2') as c:
    c.attr(label='阶段二: 扫掠法网格生成基础算法模块研发', style='filled', color='#E8F5E9', fontname='SimHei', fontsize='18')
    c.node('p2_plan', ' 全局网格密度规划\n算法: 整数规划模型求解', shape='box', fillcolor='#A5D6A7', style='filled,bold')
    c.node('p2_bottom_up', ' 自底向上网格生成', shape='Mdiamond', fillcolor='#81C784')
    c.node('p2_curve', 'a 曲线离散', shape='box', fillcolor='#C8E6C9')
    c.node('p2_surf', 'b 曲面网格生成', shape='box', fillcolor='#C8E6C9')
    c.node('p2_surf_decision', '判断曲面类型?', shape='diamond', fillcolor='#B39DDB')
    c.node('p2_side_mesh', '侧面: 映射/子映射法\n(结构化)', shape='note', fillcolor='white')
    c.node('p2_src_mesh', '源面: 子映射/Paving法\n(结构/非结构)', shape='note', fillcolor='white')
    c.node('p2_tgt_mesh', '目标/虚面: 投影法\n(拓扑一致)', shape='note', fillcolor='white')
    c.node('p2_vol', 'c 体网格生成 (核心扫掠)', shape='box', fillcolor='#C8E6C9')
    c.node('p2_affine', '仿射变换\n(最小化H(A)=F(A)+G(A))', shape='note', fillcolor='#66BB6A', style='filled,bold')
    c.node('p2_output', '输出: 各子体的高质量六面体网格', shape='cylinder', fillcolor='#E0E0E0', style='filled,bold')

    c.edge('p2_plan', 'p2_bottom_up', label='全局约束')
    c.edge('p2_bottom_up', 'p2_curve', label='Step 1')
    c.edge('p2_curve', 'p2_surf', label='Step 2')
    c.edge('p2_surf', 'p2_surf_decision', style='dashed')
    c.edge('p2_surf_decision', 'p2_side_mesh', label='侧面')
    c.edge('p2_surf_decision', 'p2_src_mesh', label='源面')
    c.edge('p2_surf_decision', 'p2_tgt_mesh', label='目标/虚面')
    c.edge('p2_surf', 'p2_vol', label='Step 3')
    c.edge('p2_vol', 'p2_affine', style='dashed')
    c.edge('p2_vol', 'p2_output')

# --- 阶段三：多扫掠组合体网格相容性处理 ---
with dot.subgraph(name='cluster_phase3') as c:
    c.attr(label='阶段三: 多扫掠组合体网格相容性处理算法模块研发', style='filled', color='#E3F2FD', fontname='SimHei', fontsize='18')
    c.node('p3_compat', ' 共面/共轴协调', shape='box', fillcolor='#90CAF9')
    c.node('p3_compat_note', '说明: 已由阶段二的\n"全局整数规划"隐式保证', shape='note', fillcolor='white')
    c.node('p3_multi_axis', ' 多轴扫掠协调', shape='box', fillcolor='#64B5F6')
    c.node('p3_grafting', '关键技术: 网格嫁接 (Grafting)', shape='note', fillcolor='#42A5F5', style='filled,bold')
    c.node('p3_output', '输出: 整体协调的\n高质量六面体网格', shape='parallelogram', fillcolor='#B0BEC5', style='filled,bold')
    
    c.edge('p3_compat', 'p3_compat_note', style='dashed')
    c.edge('p3_compat', 'p3_multi_axis')
    c.edge('p3_multi_axis', 'p3_grafting', style='dashed')
    c.edge('p3_multi_axis', 'p3_output')
    
    
# --- 连接各大阶段 ---
dot.edge('input', 'p1_rec', label='启动流程')
dot.edge('p1_output', 'p2_plan', label='输入简单体集合')
dot.edge('p2_output', 'p3_compat', label='输入子体网格')

# 渲染并保存为PNG和SVG
dot.render('detailed_hexa_meshing_roadmap.gv', view=False, format='png')
dot.render('detailed_hexa_meshing_roadmap.gv', view=False, format='svg')

print("高清流程图 'detailed_hexa_meshing_roadmap.gv.png' (300 DPI) 已生成。")
print("矢量流程图 'detailed_hexa_meshing_roadmap.gv.svg' 已生成 (推荐使用)。")
