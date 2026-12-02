# IJNMF 数据定位与无需新增实验的修稿核查

核查日期：2026-11-18。核查对象为本工作区的投稿 PDF、七条版审稿意见、现有 Excel、实验归档与代码。没有改动代码、论文、Excel、模型或实验数据，没有运行训练、网格生成或新增方向场测量。本次只新增本文档；读取已有数组核对统计属于数据审计。

## 一、先打开哪份 Excel

**与投稿论文主体结果相对应、目前内容最完整的汇总表是：**

[hash/Ablation_new/newinput/data.xlsx](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/data.xlsx)

判断依据是其中表格与论文表 2–4、实验目录保存的逐单元质量数组相符，而不是仅按文件名或修改时间判断。该 Excel 没有公式，属于保存统计值的汇总表，原始逐单元数据仍在各实验目录中。

[data.backup_before_quality_update.xlsx](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/data.backup_before_quality_update.xlsx) 是更新前备份。它与当前表的既有 HashGrid/MLP 主统计、平滑损失主统计一致，但后面的层数比较及分箱工作表为空，部分 normal/norm 对照尚未补齐或修正。不能把这份备份直接认定为“投稿冻结版”。

另一个容易混淆的旧文件是 `hash/Ablation/all.xlsx`：当前工作区已删除，Git HEAD 尚保留历史内容。本次仅在内存读取，没有恢复。旧表按 ac001/ms001/pl001/pl002/rabbit 五模型整理 angleloss/smoothstep/pdeloss，数字与本次投稿不符，例如旧 pl001 cosine 平均正交质量为 0.987，而投稿对应数据为 0.9345；它不是这篇投稿的最终汇总表。

## 二、Excel 工作表、论文和实验目录的对应关系

以下实验路径都以 [newinput 目录](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput) 为起点。

| Excel 工作表 | 内容与位置 | 对应的现有实验目录 |
| --- | --- | --- |
| `structure` | D/E/F 列分别为 pl001/pl002/rabbit；2–8 行 HashGrid，9–15 行 MLP，16–22 行 normal | `structure/{模型}/{hashgrid,mlp,normal}/` |
| `angleloss` | D/E/F 列同上；2–8 行 baseline，9–15 行 chord，16–22 行 norm | `angleloss/{模型}/{baseline,chord,norm}/` |
| `smoothloss` | D/E/F 列同上；2–8 行 λ=0，9–15 行 λ=0.001，16–22 行 λ=0.05 | `smoothloss/{模型}/{0,1e-3,0.05}/` |
| `Sheet1` | rabbit 的层数比较；D/E/F/G/H 列为 15/20/25/30/35 层；2–8 行 λ=0，9–15 行 λ=0.05，16–22 行 λ=0.001 | `smoothloss/rabbit/{0,0.05,1e-3}/{15,20,25,30,35}/` |
| `pl002_mlp` | **A:E 是 HashGrid，G:K 才是 MLP**，各含表头和十个分箱 | `structure/pl002/hashgrid/`、`structure/pl002/mlp/` |
| `Sheet3` | pl001 分箱；A:E 是 HashGrid，H:L 是 MLP | `structure/pl001/hashgrid/`、`structure/pl001/mlp/` |

每个七行指标块依次是：正交质量 min/max/average，偏斜度 min/max/average，Angular Quality average。最后一项在这里是 `1−偏斜度均值` 的派生量。

模型编号经论文描述、表格数值和保存日志交叉对应为：**model1=pl001，model2=pl002，model3=rabbit（Stanford Bunny）**。

### 论文表 2：平滑损失比较

- λ=0：`smoothloss!D2:F8`。
- λ=0.05：`smoothloss!D16:F22`。
- 对应 [smoothloss 目录](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/smoothloss) 中各模型的 `0/` 和 `0.05/`。

### 论文表 3：rabbit 的层数比较

- 无平滑正交质量均值：`Sheet1!D4:H4`。
- 有平滑正交质量均值：`Sheet1!D11:H11`。
- 无平滑偏斜度均值：`Sheet1!D7:H7`。
- 有平滑偏斜度均值：`Sheet1!D14:H14`。
- 对应 [rabbit 平滑实验目录](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/smoothloss/rabbit) 中 `0/` 和 `0.05/` 下的五个层数子目录。

表 3 的所有数字均与 Excel 及对应质量数组相符。`Sheet1` 还保留了 λ=0.001 的五组结果，论文表 3 未使用这组。

### 论文表 4：model2 的 HashGrid/MLP 分箱

- HashGrid：`pl002_mlp!A1:E11`，原始记录在 [HashGrid 实验目录](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/hashgrid)。
- MLP：`pl002_mlp!G1:K11`，原始记录在 [MLP 实验目录](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp)。
- 两种方法的正交质量与偏斜度数组长度均为 **2,130,850**，各档 CSV 和 Excel 均与数组分箱逐项一致。

## 三、“原始数据”分别在哪里

应区分输入几何、实验输出和汇总表，避免将一个 Excel 当成全部原始记录。

### 1. 投稿实验采用的输入网格

| 论文模型 | 归档配置所指的根目录输入文件 | 直接入口 |
| --- | --- | --- |
| model1 / pl001 | `pl001_xit.vtk` | [输入网格](E:/ProjectCode/codePY/mesh_model_train/3d/pl001_xit.vtk) |
| model2 / pl002 | `e24.vtk` | [输入网格](E:/ProjectCode/codePY/mesh_model_train/3d/e24.vtk) |
| model3 / rabbit | `latest_r.vtk` | [输入网格](E:/ProjectCode/codePY/mesh_model_train/3d/latest_r.vtk) |

这些文件均存在，文件名不一定与模型名相同。归档 `geometry_data_3d.npz` 中的内壁顶点经 `center/scale` 逆变换后，与上述当前输入几何在保存精度内相符，支持这一输入对应关系。这能够确认所用几何，不能单独证明初始单层网格当时由什么工具、什么人工步骤构造。

三组归档内壁分别有 pl001 59,831 个顶点、pl002 42,619 个顶点、rabbit 568 个顶点。其 scale 分别约为 5691.404716、4005.932171、7.475687，单位继承各自输入文件。

### 2. 每个实验目录中的文件

| 文件 | 含义及用途 |
| --- | --- |
| `ortho_qualities.npy` | 每个已生成棱柱单元的正交质量，计算 min/max/mean 和分箱的底层数值来源 |
| `skewnesses.npy` | 每个棱柱单元的偏斜度；与上一数组逐单元配套 |
| `pinn_prism_mesh_3d.vtk` | 最终生成的棱柱网格，可用于查看几何结果 |
| `log.txt` | 生成层数、单元数量及质量 min/max/mean 等运行记录 |
| `mesh_quality_stats.csv` | 由质量数组派生的分箱统计；个别 rabbit 目录有不配套问题，见下文 |
| `loss_log.csv` | 训练迭代过程的损失记录，可追溯论文训练收敛图 |
| `pinn_model_3d.pth` | 保存的网络权重 |
| `config.py` | 归档参数；与日志或历史代码可能存在版本差异，不应单独作为全部历史事实的依据 |
| `geometry_data_3d.npz` | 归一化内壁顶点、三角面、法向及 center/scale；不包含完整外边界、α、γ、δ 等元数据 |
| `boundary_conditions_3d.vtk` | 保存的边界监督可视化记录，不等同于最初输入网格 |

举例，表 4 的 MLP 原始质量数组为：

- [正交质量数组](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp/ortho_qualities.npy)
- [偏斜度数组](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp/skewnesses.npy)
- [配套分箱 CSV](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp/mesh_quality_stats.csv)

当前质量评估调用的对象是 `generated_prisms`，并将得到的两个数组保存为 `.npy`，见 [生成程序](E:/ProjectCode/codePY/mesh_model_train/3d/generate_mesh_3d.py:1327)。因此这里的统计总体是生成的边界层棱柱，不应把 2,130,850 直接写成 Fluent 完整流体域总单元数。

**同目录文件不一定来自同一次运行。** 例如 pl001 的生成日志包含后续局部自交步长收缩记录，配置与训练日志的次数也有差异。当前 Excel 与数组匹配能确认“现存这些数字来自哪些结果”，不能证明该目录是一份从投稿日起完全未变的冻结包。

### 3. Fluent 升阻力原始数据

在本工作区及其上一级 `mesh_model_train` 范围内，排除翼型坐标库和构建目录后，未找到可识别的 Fluent case/data、`.out/.xy/.jou/.trn` 或升阻力曲线数据。翼型库中的大量 `.dat` 是翼型坐标文件，不是 Fluent 结果。当前 `drawgraph.py` 和 `drawgraph_1.py` 是 Graphviz 技术路线图脚本，也不是升阻力绘图脚本。

**因此，本次找到了论文消融与网格质量的原始记录及最终汇总表，尚未找到图 9 的 Fluent 原始曲线和算例文件。** 不能从现有网格质量 Excel 补出 Fluent 求解设置或气动力分量。

## 四、已确认的统计问题

### 1. 表 4：MLP 偏斜度最后一档抄错

| 方法 | 偏斜度 [0.9,1.0] 数量 | 占比（保留两位小数） | Excel 位置 |
| --- | ---: | ---: | --- |
| HashGrid | 29,684 | 1.39% | `pl002_mlp!D11:E11` |
| MLP | **29,000** | **1.36%** | `pl002_mlp!J11:K11` |

MLP 的正确值为 29,000；其数组和 CSV 均支持这一结果。论文使用了 HashGrid 那一格的 29,684，导致 MLP 两种指标计数总和相差 684。改正后，两列均合计 2,130,850。

表注可明确：统计生成的棱柱单元；前九档左闭右开、末档 [0.9,1.0] 两端闭合；百分比以该组全部棱柱单元数为分母并保留两位小数。对应实现见 [分箱脚本](E:/ProjectCode/codePY/mesh_model_train/3d/drawhistograms.py:7)。

### 2. 表 2：model1 加平滑后的最小偏斜度不符

论文第 14 页表 2 中，model1、λ=0.05 的最小偏斜度写为 **0.0003**。但 `smoothloss!D19` 为 0，配套数组最小值为 **0.00003693023700925835**，按论文四位小数格式应为 **0.0000**，保存日志也为 0.0000。

证据：[数组](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/smoothloss/pl001/0.05/skewnesses.npy)、[日志](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/smoothloss/pl001/0.05/log.txt:189)。这里的显示值 0.0000 不表示真实数值恰好为零。

### 3. 部分 rabbit 分箱 CSV 与同目录数组不配套

| 目录 | 数组最后一档：正交质量 / 偏斜度 | CSV 最后一档：正交质量 / 偏斜度 |
| --- | ---: | ---: |
| `structure/rabbit/hashgrid` | 17,134 / 20 | 4,825 / 2,519 |
| `angleloss/rabbit/baseline` | 17,134 / 20 | 4,825 / 2,519 |
| `smoothloss/rabbit/0.05` | 17,134 / 20 | 4,825 / 2,519 |
| `angleloss/rabbit/norm` | 4,825 / 2,519 | 17,130 / 20 |

上述每组数组和 CSV 的总数都为 28,300，但分箱不同，说明“总数相同”不足以证明文件配套。前三份 CSV 的分箱与 rabbit norm 数组一致，存在历史混放或未更新的迹象，具体发生过程未能确定。这些目录若需要分箱应重新核对已有数组，不能直接复制 CSV。

**这一问题不影响已经逐档核对正确的 pl002 表 4。** 本次核查了三个主工作表 26 个有值的实验块、每块七项统计，均与对应数组四位小数一致；`Sheet1` 的 15 组层数结果也相符。`structure/pl001/normal` 虽有数组，Excel 对应块仍为空，不能声称整个 Excel 每一格都已填完。

## 五、七条意见中，哪些能不改代码、不补实验

这里按 [七条版审稿意见](E:/ProjectCode/codePY/mesh_model_train/3d/IJNMF_审稿意见_7条.md) 编号。第 1、2 条为流场算例，第 6、7 条为文献/图形格式；剩下正是第 3、4、5 条。它们分别对应最初十条版的第 9、2、4 条，但七条版已经缩小了要求范围。

| 意见 | 在“零代码修改、零新增实验”下的判断 | 必要的已有记录核实 |
| --- | --- | --- |
| **第 5 条：平滑对象与五次插值范围** | **最有把握较完整回应。修正文字、公式和图示计算路径，补条件及局限即可。** | 当前代码和 Git HEAD 的损失对象及均值归约一致，仍应按实际投稿实现表述 |
| 第 3 条：实现参数、归一化、统计 | 表格纠错及坐标说明可直接完成；整条能否充分回复，取决于历史参数能否从记录确认 | α、γ、δ 的实际版本、输入单位、物理尺度恢复过程 |
| 第 4 条：单层输入及外参考方向来源 | 可直接说明边界拆分、监督方向和采样/生成的不同作用；初始网格来源不能仅靠代码存在来认定 | 每个算例的生成工具、人工操作、构造参数、实际采样分支 |

记录追溯不等于新增实验。第 3、4 条并不天然要求重训，但记录缺失时，不能把当前默认值补写成过去的事实。

### 第 5 条具体怎么改

现有代码把网络残差、组合场和推进方向分为三步：

1. HashGrid 输出原始三维残差 Φ，没有残差输出单位化，见 [utils.py](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:254)。
2. 用 `γ u_GGGF + f(d) Φ` 构造组合场，见 [组合公式](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:420)。
3. 推进时用 `u/(‖u‖+10⁻⁹)` 归一化，见 [推进方向](E:/ProjectCode/codePY/mesh_model_train/3d/generate_mesh_3d.py:865)。

训练直接对模型输出做拉普拉斯，再对 B×3 个标量取平方均值，见 [训练损失](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:543)。实际损失应写为：

$$
L_{\mathrm{smooth}}=\frac{1}{3B}\sum_{i=1}^{B}\left\|\Delta_\delta\boldsymbol\Phi(\mathbf p_i)\right\|_2^2.
$$

原式（12）缺少 1/3。直接将论文公式与实际归约统一，保留原实际训练权重即可，不需要重新训练。这里先对三个轴的二阶差分求和形成拉普拉斯，然后平方，不是对每个轴分别平方后相加。

| 论文位置 | 应完成的修改 |
| --- | --- |
| §3.4，第 8–9 页 | 把含糊的 ∇²u 明确为对 Φ 的有限差分拉普拉斯；五次插值的连续性限定到编码及残差表示 |
| 图 3，第 8 页 | `normalized residual correction` 改为 `residual correction`；平滑支路连接 Φ；区分内边界损失作用于 Φ、外边界损失作用于组合场；总损失统一到式（8） |
| §3.5，式（12） | 补 1/3 因子，说明对样本和三个输出分量共同取平均 |
| §3.6，式（14）后 | 交代非零组合场假设和实际数值归一化；不声称稳定常数能保证方向有效 |
| §4.2.2，第 14–15 页及结论 | 将“保证最终方向全局/二阶连续”收紧为“惩罚采样点处残差场的二阶差分变化”，保留已有网格质量比较 |

五次核在端点一、二阶导数为零，可以解释编码单元间的二阶连续兼容性；但最终方向还受近邻三角形集合切换、融合距离变化以及组合向量接近零时的归一化影响。当前额外前沿方向平滑开关为 False，也不能把存在的可选代码写成投稿结果已采用的步骤。

可用于修改论文的核心英文说明：

> The Laplacian regularizer is applied directly to the learned residual field Φ. The fifth-order interpolation improves the regularity of the encoded residual representation. These mechanisms do not establish global smoothness of the final advancing direction, which also depends on the geometric guidance field, the fused distance, and the magnitude of the composite vector.

**七条版第 5 条没有要求新增最终方向场测量。** 不必沿用最初十条版中的测量承诺。图 3 的变化属于方法含义纠正，应随本条处理，即使此次排除纯格式意见。

完成对应文稿修改后，可以回复审稿人：

> We have clarified that the Laplacian penalty acts on the residual field, corrected its reduction convention, and revised Fig. 3 and the associated descriptions to match the implementation. We have also restricted the continuity discussion to the encoded residual representation and stated the conditions that limit smoothness of the final advancing direction.

### 第 3 条还需要区分哪些历史记录

- 归档三类实验的配置中可见 α=45、γ=0.1，而论文第 9 页写所有实验 γ=1。应核实归档与运行对应后纠正，不能用“最后归一化”将二者视为等价，改变相对混合权重通常会改变方向。
- 当前训练调用 δ=2/512；Git HEAD 显式调用 δ=10⁻³。函数默认值不等于历史实际调用值，归档配置没有记录 δ。
- 多份归档配置写 EPOCHS=93,750，但 `structure` 三模型各自的 HashGrid/MLP 六份训练日志均有 750 条记录、最后一条为 Epoch=75,000，与投稿表 1 相符；另外抽查的 pl001 chord、rabbit λ=0 日志也止于 75,000。**不能只依据配置把论文训练次数改成 93,750。** 这也说明同目录文件的版本关系需要核对。
- 整体几何归一化为 `(x−c)/s`，内外边界共用 c、s；HashGrid 内部另做逐轴 AABB 映射。原输入长度为 `s×归一化长度`，单位继承原文件，不应无依据地称为米。
- 当前 [导出路径](E:/ProjectCode/codePY/mesh_model_train/3d/generate_mesh_3d.py:1306) 没有乘 s 加 c。可以给数学换算，但不能声称程序自动恢复了物理尺寸；Fluent 导入时是否另行缩放尚未找到记录。

因此第 3 条可以先完成已确认的两处表格纠错、统计总体与分箱口径、两级坐标定义。参数和物理单位需要补齐记录后才能完整定稿。

### 第 4 条哪些能直接解释，哪些不能推定

[边界提取代码](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:71) 将 WEDGE 的前三顶点作为内面、后三顶点作为外面，外参考方向由对应边的单位向量确定；面内再重心插值并归一化。应把它称为**外参考推进方向**，与外表面几何法向区分。

已有 [前处理脚本](E:/ProjectCode/codePY/mesh_model_train/3d/vtk/preprocess.py:64) 支持法向计算、邻域平滑、偏移及单层棱柱连接，但示例配置针对其他输入，不能据此认定投稿三个模型都由该脚本及相同参数生成。

当前代码支持禁用 TetGen 后使用法向偏移采样；部分归档配置禁用 TetGen，另一些启用或没有这个开关。需要按真实实验记录写明采样分支。TetGen 即使用于域内训练点构造，也不等于最终多层棱柱网格生成器。

可直接改 §3.1–3.2 的输入假设、§3.5 的监督方向定义，以及摘要和结论中的自动化起点。初始网格工具、人工处理和参数仍需现有操作记录，不能从这些代码推出“完全无人工前处理”。

## 六、建议采用的处理顺序

1. 用当前 `data.xlsx` 和上述目录恢复自己的数据索引，保留备份及所有原记录。
2. 优先处理七条版第 5 条，完成公式、图 3、方法段及结论范围的统一。
3. 第 3 条先改已经证实的统计错误和坐标说明，再核实历史参数。
4. 第 4 条先准确说明代码可证明的输入与监督定义，再回查三个模型的初始网格生成记录。

更长的逐段英文修改模板已在 [现有第 3–5 条修改指南](E:/ProjectCode/codePY/mesh_model_train/3d/IJNMF_第3-5条审稿意见_论文修改指南.md) 中。本次独立核查支持“第 5 条最适合仅通过论文修改回应”的判断，并新增了 Excel 溯源、rabbit CSV 不配套、表 2 数值差异和配置/训练日志不一致的核对结果。

论文位置以 [投稿主稿](E:/ProjectCode/codePY/mesh_model_train/3d/01_Main_Manuscript_IJNMF.pdf) 为准。未搜索其他磁盘上的论文源目录，尚未定位的 Fluent 文件不代表它们在整台电脑上不存在。
