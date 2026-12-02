# IJNMF 论文修改指南：第 3、4、5 条审稿意见

## 1. 结论、范围与使用方式

**判断：在当前这份七条审稿意见中，第 5 条最有把握通过论文表述、公式和图示语义的统一得到充分回应。** 第 3 条有明确的统计纠错依据，但部分投稿参数还需要追溯；第 4 条的边界提取与监督方向能够从代码解释清楚，但初始网格的实际来源和投稿时的采样分支尚需作者确认。

本文针对 [七条审稿意见](E:/ProjectCode/codePY/mesh_model_train/3d/IJNMF_审稿意见_7条.md) 中的第 3、4、5 条，给出代码依据、论文修改位置和可采用的英文表述。不涉及新增训练、流场计算、参数敏感性、多随机种子或纯排版修改。表 4 的核对属于既有数据纠错；图 3 的修改属于方法含义纠正，仍纳入本指南。

本指南没有修改论文 PDF、源代码或实验数据。当前工作区未发现论文 `.tex` 源文件，因此采用“投稿 PDF 页码＋章节＋公式／图表编号＋原句关键词”定位。新增内容后，正式稿的页码和公式编号可能变化。

**编号对应关系：** 本指南第 3、4、5 条分别对应最初十条意见中的第 9、2、4 条。以下“第 5 条最容易充分回应”的判断，针对七条文件中已经限定的说明与统一要求，不代表最初十条中要求的方向场测量已经完成。

### 1.1 先统一三个处理原则

1. 论文应描述产生投稿结果时的实际实现。当前工作区、Git HEAD 和实验归档并不完全相同，不能把最新默认值直接写成全部投稿实验的参数。
2. 已有代码可以证明某种流程被实现，不能单独证明每个投稿算例均采用了该流程。
3. 补充适用条件、承认理论边界可以回应说明性意见，但不能写成已经完成新实验或证明了新的性能结论。

### 1.2 修改总览

| 审稿意见 | 主要修改位置（原 PDF） | 可立即完成的内容 | 尚需核实的内容 |
| --- | --- | --- | --- |
| 第 3 条：参数、归一化、统计 | §3.1／3.2，pp.5–6；§3.3，pp.6–7；§3.4–3.6，pp.8–11；表 1，p.12；表 4，p.17 | 两级坐标说明、稳定常数分类、表 4 纠错、统计口径 | 投稿实际的 α、γ、δ；输出网格物理尺度的恢复方式 |
| 第 4 条：输入与外边界来源 | §3.1–3.2，p.5；§3.3，p.6；§3.5，p.10；摘要／引言／结论的流程范围 | WEDGE 边界拆分、参考推进方向定义、外边界插值、TetGen 的角色 | 每个模型的初始单层网格来源、前处理参数、人工操作、实际采样分支 |
| 第 5 条：平滑对象与适用范围 | §3.4，pp.8–9；图 3，p.8；§3.5，pp.9–11；§3.6，p.11；摘要、§4.2.2 解释与结论 | Φ／组合场／推进方向的区分，损失公式与代码一致，五次插值的作用范围，结论收紧 | 核对投稿时损失归约方式与当前／HEAD 一致；不需要新实验即可完成主要修改 |

## 2. 第 3 条：关键参数、坐标归一化与统计口径

### 2.1 代码能确认什么，不能确认什么

| 项目 | 代码或归档证据 | 论文应如何处理 |
| --- | --- | --- |
| 距离调制函数 | `calculate_f_d` 为 A[1−exp(−αd)]；A 来自 `F_D_FACTOR` | 对应归档 A＝1，因此原式（7）可保持不变；若其他结果使用了不同 A，应逐项说明 |
| α | 当前及 `structure/pl002/hashgrid/config.py` 为 45；Git HEAD 配置为 20 | 45 仅有相关归档支持。先核对论文各组结果，不直接写“所有实验 α＝45” |
| γ | 当前和上述归档的 `HYBRID` 为 0.1；p.9 却写所有实验 γ＝1 | 这是方法参数冲突，必须核实后修改，不应只删除数值掩盖问题 |
| δ | 当前训练调用为 2／512＝0.00390625；Git HEAD 的调用显式为 10⁻³ | 根据产生投稿模型的训练脚本确定。不能仅看 `compute_laplacian` 的默认值，因为调用方可以覆盖它 |
| K | 对应归档为 20 | 在 §3.3 与参数表统一为实际使用值 |
| 距离加权稳定量 | `utils.py:380` 使用 10⁻⁹ | 记为 ε_d，专用于 1／(dᵢ＋ε_d) |
| 采样权重下限 | 重要性采样函数使用 10⁻⁶ | 记为 ε_w，不与距离稳定量混写 |
| Hash 坐标映射稳定量 | AABB 逐轴映射的分母添加 10⁻⁸ | 记为 ε_box，属于编码坐标映射 |
| 余弦计算稳定量 | 调用 `F.cosine_similarity`，未传显式 eps；本地安装实现默认 10⁻⁸ | 单独定义 ε_cos，并说明实际采用的稳定余弦计算；以投稿软件环境记录复核默认值 |
| 推进归一化稳定量 | `generate_mesh_3d.py:865` 的分母为 ‖u‖＋10⁻⁹ | 记为 η_adv，与 ε_d 数值相同但用途不同 |

证据定位：[距离调制和几何融合](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:294)、[训练调用中的差分步长](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:542)、[归档配置](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/hashgrid/config.py:73)。

**γ 不能简单用“最终会归一化”解释掉。** 仅改变 γ 会改变几何先验与残差的相对贡献，通常改变方向。除非同步重参数化残差并核对训练目标，否则 γ＝1 与 γ＝0.1 不可直接视为等价。

### 2.2 修改 A：在 §3.1 后增加坐标约定，§3.4 交代编码内部映射

目前文字主要描述 HashGrid 的包围盒映射，缺少在此之前的几何整体归一化。应分成两个阶段。

**阶段一：统一几何尺度。** 令物理／原始输入坐标为 x，物面 AABB 中心为 c，AABB 对角线长度为 s，则：

$$
\tilde{\mathbf x}=\frac{\mathbf x-\mathbf c}{s},\qquad
\mathbf x=\mathbf c+s\tilde{\mathbf x}.
$$

内外边界采用同一组 c、s。所有几何投影距离、域内偏移距离和差分步长均在该整体归一化空间中使用。相应长度满足 ℓ_original＝sℓ_normalized。s 的单位继承自原输入；没有输入单位记录时，不能直接称为米。

**阶段二：Hash 编码坐标。** 对整体归一化后的点再做逐轴映射：

$$
\boldsymbol\xi=
\operatorname{clip}\left(
\frac{\tilde{\mathbf x}-\mathbf b_{\min}}
{\mathbf b_{\max}-\mathbf b_{\min}+\epsilon_{\rm box}},0,1\right).
$$

除法按分量进行。训练代码从归一化内外边界的合并 AABB 取上下界，并分别外扩 0.1。ξ 只用于特征编码；不能把 ξ 中的距离当成式（4）的几何距离，也不能把 δ 误写成每个 Hash 层的网格间距。

可在 §3.1 末尾插入：

> Before constructing the training samples, the inner and outer surfaces are transformed using the same translation and uniform scale. Let c be the center of the inner-surface axis-aligned bounding box and s its diagonal length. The normalized coordinates are defined by x_tilde = (x − c)/s. Geometric distances, sampling offsets, and the finite-difference step are evaluated in this normalized coordinate system. An original-coordinate length is recovered by multiplying the corresponding normalized length by s.

可在 §3.4 第一段后插入：

> The HashGrid encoder applies a second, axis-wise mapping from the normalized geometry coordinates to the unit cube. Its bounds are obtained from the combined inner- and outer-surface bounding box, expanded by 0.1 in each direction. This mapping is used only for feature encoding and does not redefine the distances used by the geometric guidance field or the boundary modulation function.

正式排版时，将段落中的文字变量换成与公式一致的数学符号，并在编码公式中给出 ε_box。

代码依据：[整体归一化](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:164)、[内外边界同变换](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:604)、[编码边界](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:419)、[编码映射](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:184)。

**关于输出尺度的额外核对：** 当前 `generate_mesh_3d.py:1306` 将归一化生成点直接赋给 `all_points_original_scale`，该处没有执行“乘 s 加 c”。因此可以写明数学换算关系，但尚不能写“程序自动恢复原物理尺度”。投稿计算网格是否另经缩放，应核对实际导出／导入过程。此问题也关系到首层厚度的单位说明。

### 2.3 修改 B：在表 1 增加参数，并在公式附近分别定义稳定常数

表 1 建议增加：α、γ、δ、K、ε_d、ε_w、ε_box、ε_cos、η_adv。重复项可在表中引用所属公式。α、γ、δ 的最终数值必须来自对应实验记录。

在式（7）后增加如下模板，填完占位项后才可用于论文：

> The modulation rate α is [TO CONFIRM: value or model-specific values]. The geometric-prior weight γ is [TO CONFIRM: value or model-specific values]. Both the distance d and the finite-difference step δ are defined in the uniformly normalized geometry coordinates. The values used for the reported results are listed in Table 1.

在式（13）后明确 δ 的实际数值，不用“a small step”替代。若投稿脚本确认使用 10⁻³，可写：

> The finite-difference step is δ = 10⁻³ in the uniformly normalized geometry coordinates.

若证实使用 2／N_max，则如实写 δ＝2／512，并说明这是整体归一化坐标中的选取规则，不宣称它等于逐轴 Hash 映射后的精确网格间距。两种版本只能选择实际产生结果的一种；若不同实验不同，应分别列出。

### 2.4 修改 C：式（3）、算法 1 与余弦稳定计算也要和实现一致

参数披露不能只补一串 ε 的数值，还应核对它们在哪里使用。

**GGGF 法向归一化：** 当前代码先对每个插值法向、再对融合向量进行安全归一化：范数非零时除以范数，零向量保留为零。它不是原式（3）中的“除以范数加 ε”。如确认投稿沿用该实现，建议定义：

$$
\mathcal N_0(\mathbf v)=
\begin{cases}
\mathbf v/\|\mathbf v\|_2,&\|\mathbf v\|_2>0,\\
\mathbf 0,&\|\mathbf v\|_2=0.
\end{cases}
$$

把式（3）写成 u_GGGF＝N₀(Σᵢwᵢnᵢ)，算法 1 第 10、14 行相应使用 N₀；ε_d 只保留在距离权重中。零向量分支属于数值约定，不构成几何方向存在或有效推进的保证。

**余弦计算：** 当前代码使用的稳定余弦形式为：

$$
\operatorname{cos}_{\epsilon}(\mathbf a,\mathbf b)=
\frac{\mathbf a\cdot\mathbf b}
{\max(\|\mathbf a\|_2,\epsilon_{\rm cos})
 \max(\|\mathbf b\|_2,\epsilon_{\rm cos})}.
$$

这与式（9）、（11）中给两个范数的乘积直接加 ε 的写法不完全一致。建议定义上述稳定余弦算子，再将内外边界损失写成相应的 1−cos_ε 平均值。正常非零向量下二者差异很小，但复现说明应如实。

### 2.5 修改 D：表 4 的确定性纠错与表注

本次只读取现有 CSV 与 `.npy` 数组，没有重新生成网格。核对结果如下：

| 对象 | 正交质量数组长度 | 偏斜度数组长度 | 偏斜度最后一档数量 | 最后一档百分比 |
| --- | ---: | ---: | ---: | ---: |
| MLP，model2 | 2,130,850 | 2,130,850 | **29,000** | **1.36%** |
| HashGrid，model2 | 2,130,850 | 2,130,850 | 29,684 | 1.39% |

两套数组均无 NaN／Inf；按原脚本重新分箱，计数与对应 CSV 一致，所有单元均落在统计范围内。原表 MLP 的最后一个偏斜度计数误用了 HashGrid 的 29,684，多出的 684 正好解释原表两列合计不一致。

**论文修改：** 将表 4 中 MLP 的偏斜度最后一档数量从 29,684 改为 29,000，保留 1.36%。不要误改 HashGrid 对应数量；其 29,684 和 1.39% 正确。

建议表注：

> For each method, both metrics are evaluated on the same set of 2,130,850 generated prism cells. The bins are left-closed and right-open, except for the final bin [0.9, 1.0], which includes both endpoints. Percentages are calculated using the total number of cells for that method and rounded to two decimal places; their displayed sum may therefore differ slightly from 100%.

原脚本使用步长 0.1 的 `numpy.histogram`，百分比保留两位小数。上述表注适用于已经核实的 model2 表 4，不能直接推广为其他图表的统一单元数量。

证据：[MLP CSV](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp/mesh_quality_stats.csv:11)、[HashGrid CSV](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/hashgrid/mesh_quality_stats.csv:11)、[统计脚本](E:/ProjectCode/codePY/mesh_model_train/3d/drawhistograms.py:7)。

### 2.6 完成第 3 条的判定条件

表 4 与坐标说明可立即修改；只有在实际使用的 α、γ、δ 以及输出尺度记录核对完成后，才适合在回复信中写“参数与复现信息已补齐”。本次七条意见没有要求多随机种子，不需要主动增加这项承诺。

## 3. 第 4 条：输入单层网格、外参考方向与自动化范围

### 3.1 必须解释清楚的实际关系

输入单层棱柱 → 提取内外三角面及对应顶点 → 构造边界监督与域内样本 → 学习残差场 → 引导最终多层推进。

对于一个按代码约定排列的 WEDGE 单元 (v₀,v₁,v₂,v₃,v₄,v₅)：

| 数据 | 当前实现 |
| --- | --- |
| 内边界三角面 | (v₀,v₁,v₂) |
| 外参考边界三角面 | (v₃,v₄,v₅) |
| 三组对应顶点 | v₀↔v₃，v₁↔v₄，v₂↔v₅ |
| 外边界顶点参考方向 | 对应顶点位置差的单位向量 |
| 外边界采样点目标方向 | 对三角面的顶点参考方向进行重心插值，再归一化 |

外边界“目标法向”应改称 **outer-boundary reference growth direction** 或 **target growth direction**。它不一定等于外表面的几何法向。

该提取流程依赖输入约定，不能写成程序能够自动识别任意 WEDGE 排列。当前读取函数检查了数据类型和是否含 WEDGE，但不自动证明单层性、闭合性、无自交或正体积。论文应把这些作为输入有效性的要求，而不是声称程序已经自动验证。

### 3.2 修改 A：替换 §3.1 的第一项流程说明

定位：p.5，“Read a 3D volume mesh file containing a single boundary layer”所在条目。

建议替换为：

> The method takes a valid single-layer prismatic mesh as input. Its connectivity defines the inner wall surface, an outer reference surface, and the correspondence between their vertices. For each prism, the first and second triangular faces are interpreted as the inner and outer faces according to the prescribed vertex ordering. Unit vectors along the corresponding inner-to-outer vertex connections provide the outer-boundary reference growth directions. The automated learning and extrusion stages start from this prescribed input.

随后必须增加一句真实的输入来源，选择并填写实际情况：

> For the reported geometries, the input layer was constructed using [TO CONFIRM: software or script], with [TO CONFIRM: offset and normal-smoothing parameters]. The preprocessing involved [TO CONFIRM: no additional manual operations, or a description of the operations performed].

不能在没有记录的情况下填“无人工处理”。若不同模型来源不同，做一张小表分别列明，不必强行把它们描述成同一条流程。

### 3.3 修改 B：在 §3.1 或 §3.2 增加参考方向公式

对有效的非零对应边，令内外顶点为 xⱼ、yⱼ：

$$
\mathbf t_j=\frac{\mathbf y_j-\mathbf x_j}
{\|\mathbf y_j-\mathbf x_j\|_2}.
$$

外边界三角面上一个采样点的重心权重为 β₁、β₂、β₃，其目标方向为：

$$
\mathbf n_{\rm out}(\mathbf p)=
\mathcal N\left(\sum_{a=1}^{3}\beta_a\mathbf t_a\right).
$$

这里的 N 应按实际外目标归一化约定定义，至少说明公式适用于非零插值向量。代码在极小范数时采用阈值分支，不应据此宣称方向始终严格为单位向量。

可插入说明：

> These targets encode the reference extrusion directions supplied by the input layer. They are not obtained by recomputing the geometric normals of the outer reference surface. For each sampled outer-boundary point, the target is obtained by barycentric interpolation of the three vertex reference directions, followed by normalization for a nonzero interpolated vector.

§3.5 式（11）后的 n_out 也使用同一定义；不要在一处写“外表面几何法向”，另一处仍采用对应边方向。

证据：[边界提取](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:56)、[外目标插值](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:388)。

### 3.4 修改 C：根据真实投稿流程修订 §3.2 的 TetGen 段落

**存在版本差异：** 当前 `USE_TETGEN_DOMAIN_POINTS=False`，代码提前返回纯法向偏移采样点，不执行 TetGen。Git HEAD 则有 TetGen 采样及固定偏移距离 [0.01,0.001,0.0001]。原稿却写 TetGen 加按最终层高布置样本。必须先确认投稿模型实际使用哪一版。

**若确认投稿使用 TetGen：**

> TetGen is used only to obtain interior sample locations between the prescribed inner and outer surfaces. Additional samples are placed at [TO CONFIRM: the offsets actually used] along the inner-surface vertex normals. These sample locations are used to evaluate the residual-field regularizer; the tetrahedralization is not the final boundary-layer mesh and does not provide supervised prism-cell outputs. The final prism layers are generated separately by the learned-field-guided advancing procedure.

**若确认投稿没有使用 TetGen：**

> Interior regularization samples are constructed by offsetting inner-surface vertices along their vertex-normal directions at [TO CONFIRM: the offsets actually used]. The resulting set is deduplicated and, when necessary, reduced by importance sampling. These samples are used for residual-field regularization. No TetGen-generated interior samples were used for the reported results.

如果不同结果使用不同分支，应明确各组对应关系，不能将其中一条表述扩展为全部实验事实。对于沿法向偏移得到的点，在没有额外包含性检查的情况下，避免宣称它们“严格位于所有复杂几何的内外环形域中”。

### 3.5 修改 D：只在确认后加入前处理脚本的构造方式

[已有前处理脚本](E:/ProjectCode/codePY/mesh_model_train/3d/vtk/preprocess.py:64) 支持面积加权顶点法向、邻域法向平滑、按指定厚度偏移并生成单层棱柱；示例参数为厚度 0.5、平滑 3 次。但其示例输入／输出路径不能证明与全部投稿模型相同。

若确认采用该脚本，可描述为：

> The input layer is constructed by offsetting the surface vertices along smoothed, area-weighted vertex normals and connecting corresponding triangles to form prisms. The offset thickness and the number of smoothing iterations are specified for each geometry. The offset controls the location of the outer reference surface, while the smoothed directions determine its reference growth targets.

还应补一句影响范围：

> The construction of this reference layer affects the sampling region and boundary supervision. The present method assumes a valid reference layer and does not establish independence from its construction parameters.

该段只解释参数的角色，不声称已经证明参数不敏感。若初始网格来自其他工具，则按真实操作描述，不必为了贴合代码把流程改写成这段。

### 3.6 摘要、引言与结论的联动修改

在首次称“automated framework”处增加输入条件，或改为：

> an automated learning and extrusion procedure conditioned on a prescribed single-layer prismatic input

摘要中“from the CAD boundary”宜准确说明依赖的是从输入层提取的离散物面，而不是直接读取 B-Rep。结论保留自动化贡献，但增加：

> The current workflow assumes a valid single-layer prismatic input. Its construction and any geometry repair required beforehand remain part of the preprocessing stage.

**完成第 4 条的判定条件：** 输入来源、工具／脚本、具体参数、人工处理、实际采样分支都填写完毕，并与摘要、§3.1–3.2、§3.5、结论一致。只补“读取单层网格”一句，仍不足以回答来源问题。

## 4. 第 5 条：残差平滑、组合场与最终推进方向

### 4.1 先统一三种量

| 量 | 含义 | 当前代码行为 |
| --- | --- | --- |
| Φ(p;θ) | 网络残差向量场 | HashGrid 解码器直接返回三维原始输出，没有单位化 |
| u_pred(p)＝γu_GGGF(p)＋f(d)Φ(p;θ) | 归一化前的组合场 | 几何先验和残差在该处组合 |
| s_η(p)＝u_pred／(‖u_pred‖＋η_adv) | 实际用于步进的正则化归一方向 | 当前推进代码使用该表达式，η_adv＝10⁻⁹ |

式（14）的理想化单位方向 s＝u_pred／‖u_pred‖ 可保留为非零场下的理论形式，但应增加实际归一化说明。s_η 的范数并非严格等于 1；当 ‖u_pred‖ 远大于 η_adv 时接近单位方向。

HashGrid 与标准 MLP 分支不能混写：当前标准 MLP 在自身 `forward` 中会归一化输出，而 HashGrid 残差没有这一操作。此处讨论五次插值与残差正则化时，应明确针对 HashGrid 表示。

### 4.2 需要逐处修改的位置

| 位置 | 原稿问题／关键词 | 建议处理 |
| --- | --- | --- |
| p.8，§3.4 平滑段 | “∇²u”没有明确变量 | 改为 Φ 的有限差分拉普拉斯，说明不直接对组合场或单位方向施加该损失 |
| p.8，图 3 网络输出 | “normalized residual correction” | 改为“residual correction”；HashGrid 输出处移除单位化含义 |
| p.8，图 3 平滑框 | L_lap＝‖∇²u_pred‖² | 改为 L_smooth，作用于 Φ，并从残差输出连接到该损失 |
| p.8，图 3 边界损失 | 只画统一的组合场余弦监督 | 区分 L_in 作用于 Φ，L_out 作用于 u_pred；与式（9）、（11）一致 |
| p.8，图 3 总损失 | a₀L_bc＋a₁L_lap | 改为式（8）的 λ_in L_in＋λ_out L_out＋λ_s L_smooth |
| pp.8–9，五次插值解释 | 从插值光滑性直接推断最终场平滑 | 将性质限定到编码及残差表示，删除未经证明的全局保证 |
| p.9，式（6）后 | “producing a smooth ... growth-direction field” | 改为“regularizing the residual contribution to the growth-direction field”或增加适用条件 |
| p.10，式（12） | 向量范数求和与代码分量均值有因子差异 | 按实际实现增加 1／3，或明确等价权重关系 |
| p.11，§3.6／式（14）后 | 只给精确单位化形式 | 说明实际 η_adv 正则化及非零方向适用范围 |
| p.15，§4.2.2 解释 | “enforces second-order spatial continuity across the computational domain” | 改为“penalizes second-order finite-difference variation of the residual field at sampled points” |
| 摘要、引言与 p.18 结论 | 残差正则化与全局最终场性质混用 | 统一写“regularizes the residual field”；不把网格外观改善等同于光滑性证明 |

图 3 的改动是对象和计算路径纠正，不是字号或美化问题，应随本条一并处理。

### 4.3 修改 A：替换 §3.4 对平滑机制的说明

建议英文：

> The Laplacian regularizer is applied directly to the learned residual field Φ, rather than to the composite field u_pred or its normalized advancing direction. At sampled interior points, central finite differences are used to penalize the component-wise second-order variation of Φ. The geometric guidance field and the distance modulation are evaluated separately when constructing u_pred. Therefore, residual regularization is intended to reduce oscillatory corrections; it does not by itself establish global smoothness of the final advancing direction.

该段应替换或修订 p.8 中含“∇²u”的段落，与 §3.5 的实际损失对象保持一致。

### 4.4 修改 B：把式（12）的归约方式与实际训练统一

当前和 Git HEAD 训练代码均使用 `torch.mean(lap_val ** 2)`。`lap_val` 为 B×3 张量，因此实际损失为：

$$
L_{\rm smooth}^{\rm impl}
=\frac{1}{3B}\sum_{i=1}^{B}\sum_{c=1}^{3}
\left[(\Delta_\delta\Phi_c)(\mathbf p_i)\right]^2
=\frac{1}{3B}\sum_{i=1}^{B}
\|\Delta_\delta\boldsymbol\Phi(\mathbf p_i)\|_2^2.
$$

其中 Δ_δ 为式（13）的三轴中心差分之和，B 是该步实际采用的域内样本数。它不是对三个轴分别求平方再相加。

**建议采用最直接的修订：** 让式（12）按上式使用样本和三个输出分量的均值，并在文字中写明该约定；保留经实验记录确认的训练权重，不改训练结果。

可在式后插入：

> The regularizer is averaged over both the sampled points and the three output components, matching the mean reduction used in the implementation. Here B denotes the number of interior points used in the current training step, and Δ_δ is the central finite-difference operator defined below.

原稿的 1／N∑‖ΔΦ‖² 比上述实现大 3 倍。如果坚持保留原稿定义，与代码相同的有效权重应为 λ_s,impl／3。例如代码 λ_s＝0.05 时，对未除以 3 的范数平方定义，其等效权重为 0.05／3。不要一面保留原定义，一面声称数值权重和损失尺度与代码完全相同。

这只是准确报告既有训练定义，不需要为配合文字重新训练。

### 4.5 修改 C：修订五次插值的作用范围

五次核 S₂(t)＝6t⁵−15t⁴＋10t³ 在端点的一阶、二阶导数为零。对固定的 Hash 特征表，在编码内部的网格单元交界处，这使相邻插值片段更适合进行二阶差分；结合 SiLU 解码器，可以讨论残差表示的连续性。它不直接约束几何先验、距离函数或最终归一化方向。

建议替换 §3.4 五次插值讨论的收尾：

> The fifth-order interpolation kernel has zero first and second derivatives at its endpoints, providing C²-compatible transitions between adjacent encoding cells in the interior of the encoding domain. Combined with the smooth SiLU decoder, it improves the regularity of the residual representation used by the finite-difference regularizer. This property concerns the encoded residual and does not constitute a global smoothness guarantee for the composite or normalized direction field.

谨慎处理 p.9 关于“更高阶插值会过度平滑”的断言：若没有对应证据，可删除这一推断，改为说明本文选用五次核是为了满足端点二阶导数条件。多项式阶数本身不自动决定训练后几何细节的保留程度。

### 4.6 修改 D：增加最终方向的局限说明

建议放在 §3.4 末尾、§3.6 或结论局限段：

> The geometric guidance field and the fused distance depend on a finite set of nearby surface triangles. Changes in this candidate set may affect their continuity, and no global continuity result is established here. In addition, normalization can amplify local variation when the composite field has a small magnitude. The present formulation should therefore be interpreted as residual-field regularization, rather than a proof of global smoothness or a guaranteed nonzero advancing field.

如果希望增加一个简短的数学解释，可用以下局部关系，不必展开为新定理：

$$
\nabla\mathbf s
=\frac{\mathbf I-\mathbf s\mathbf s^{\mathsf T}}
{\|\mathbf u_{\rm pred}\|_2}\nabla\mathbf u_{\rm pred},
\qquad
\mathbf s=\frac{\mathbf u_{\rm pred}}{\|\mathbf u_{\rm pred}\|_2}.
$$

该式只在组合场可微且非零的位置使用。它说明最终方向的变化还依赖组合场的范数和几何项的变化，不能仅由 Φ 的拉普拉斯损失推出。不要把此局部关系写成已证明整个方向场连续。

### 4.7 修改 E：式（14）的数值实现说明

可在推进公式后增加：

> In the implementation, the advancing vector is evaluated as u_pred/(‖u_pred‖₂ + η_adv), with η_adv = 10⁻⁹. This regularization avoids division by zero but does not guarantee a valid unit direction when the composite field vanishes or becomes very small. The ideal normalized expression assumes a nonzero composite field.

代码中 `ENABLE_SMOOTHING=False`，另有可选的前沿方向邻域平滑分支。不能把“存在这个分支”写成“投稿生成结果已经使用额外方向平滑”。除非实际实验记录另有证明，本文的平滑机制应描述为 Hash 残差正则化。

证据：[HashGrid 原始输出](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:254)、[差分算子](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:265)、[损失归约](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py:543)、[组合场](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py:420)、[推进与可选平滑](E:/ProjectCode/codePY/mesh_model_train/3d/generate_mesh_3d.py:864)。

### 4.8 完成第 5 条的判定条件

全文只把 Φ 称为被直接正则化的场；图 3、式（8）–（14）与实现一致；五次插值的性质限定到编码／残差；最终方向的非零条件和几何切换限制交代清楚；摘要、消融解释和结论没有重新引入全局保证。满足这些条件，即可较完整回应七条意见中的第 5 条，而不需要声称增加了方向场测量。

## 5. 哪一条最能在修改后满足审稿人要求

| 排序 | 意见 | 判断依据 | 主要剩余条件 |
| --- | --- | --- | --- |
| **1** | **第 5 条：统一平滑对象及适用范围** | 审稿要求主要是对象、符号与结论范围一致；代码关系明确，可逐项对应修改 | 修正图 3、损失归约及强结论，核对投稿实现没有另用不同损失 |
| 2 | 第 3 条：参数、归一化与统计 | 表 4 错误及归一化有直接依据，完成后较易核查 | α／γ／δ 不能从当前文件直接确认为投稿值；物理单位和输出恢复仍需追溯 |
| 3 | 第 4 条：输入与前处理 | 提取及监督构造清楚，解释主体可完成 | 初始网格来源与实际前处理只有作者记录能确认；TetGen 分支与稿件需对应 |

这里排的是**在现有证据条件下，无需新实验即可充分回应的把握**，不是问题的重要性。第 4 条若补齐所有来源记录，同样可以得到充分回应；目前主要障碍是记录尚未确认。

第 5 条最有说服力的回复应当是：“我们已将直接正则化对象统一为残差场，使公式和图示与实际实现一致，并明确了最终方向场性质的适用边界。”这比继续坚持未经证明的全局光滑性更准确，也更便于审稿人逐项核查。该句只能在对应修改完成后使用。

## 6. 建议实际执行顺序

1. **先核对投稿记录。** 为每组主要结果确认配置、训练代码版本、α、γ、δ、域内采样分支、初始网格来源及物理单位。保留无法确认的项，暂不填成确定事实。
2. **完成第 5 条的主干修改。** 先统一 Φ／u_pred／推进方向，再修正损失尺度、图 3 计算路径及结论范围。
3. **完成第 3 条的可确认项。** 补两级归一化、稳定常数分类，纠正表 4；核实后补全参数表。
4. **完成第 4 条的来源说明。** 按真实操作填写输入来源和采样流程，联动修改自动化范围及外边界方向定义。
5. **只读检查全文一致性。** 检索 `normalized residual`、`Laplacian`、`∇²u`、`C²`、`continuity`、`smooth`、`TetGen`、`outer normal`、`γ`、`α` 和 `δ`，避免旧表述残留。涉及实验结论的段落只收紧解释，不改动既有结果来配合新叙述。

## 7. 仍需作者确认的事项

- [ ] 论文各组模型实际使用的 α、γ、δ，以及相应训练脚本和配置。
- [ ] `HYBRID=0.1` 与稿件 γ＝1 的冲突应如何按真实运行记录纠正。
- [ ] 初始单层网格的逐模型来源、构造参数、人工修补或其他工具操作。
- [ ] 投稿域内采样是否实际使用 TetGen，近壁偏移采用固定距离还是累计层高。
- [ ] 原始几何单位，以及最终导出／Fluent 导入时的尺度恢复过程。
- [ ] 投稿平滑损失是否与当前和 HEAD 相同，采用三个输出分量的平均。

完成上述确认不等同于要求重跑实验；首先应回查已有脚本、归档、日志、模型和操作记录。若记录确实不足，应明确说明无法确认的范围，不能以最新默认设置补写历史事实。

## 8. 核对来源

- [投稿 PDF](E:/ProjectCode/codePY/mesh_model_train/3d/01_Main_Manuscript_IJNMF.pdf)
- [七条审稿意见](E:/ProjectCode/codePY/mesh_model_train/3d/IJNMF_审稿意见_7条.md)
- [训练主程序](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py)
- [模型、几何融合与差分函数](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py)
- [当前配置](E:/ProjectCode/codePY/mesh_model_train/3d/config.py)
- [表 4 对应的 HashGrid 归档配置](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/hashgrid/config.py)
- [单层棱柱前处理脚本](E:/ProjectCode/codePY/mesh_model_train/3d/vtk/preprocess.py)
- [网格推进程序](E:/ProjectCode/codePY/mesh_model_train/3d/generate_mesh_3d.py)
- [分箱统计脚本](E:/ProjectCode/codePY/mesh_model_train/3d/drawhistograms.py)
- [MLP 表 4 统计](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp/mesh_quality_stats.csv)
- [HashGrid 表 4 统计](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/hashgrid/mesh_quality_stats.csv)

另外，只读核对了上述两组归档的 `ortho_qualities.npy`、`skewnesses.npy`、`geometry_data_3d.npz`，并使用 `git show`／`git diff` 比较当前工作区与 HEAD。HEAD 只作为版本差异证据，不被预设为投稿实验版本。
