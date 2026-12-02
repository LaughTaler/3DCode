# IJNMF 七条修订版审稿建议：第 3–6 条 LaTeX 修正方案

版本日期：2026-11-18。

本方案与《IJNMF_审稿建议_7条.md》配套，只处理四条收窄后的意见：第 3 条坐标与长度、第 4 条外边界参考方向、第 5 条残差平滑与五次插值、第 6 条表 4 统计。方案依据已核查的代码、投稿 PDF 和现有质量数组编写，不要求新增训练、网格生成或流场实验。

**跨电脑使用方法：将本文件复制到有 LaTeX 源文件的电脑。** 下文已包含定位关键词、英文正文、公式和表格数据，不必在另一台电脑打开代码或读取 `.npy`。最后的代码路径仅用于保留证据。

本次实际交付的是修改方案，没有修改另一台电脑上的论文源文件。回复草稿中的 “We have ...” 仅在相应修改实际完成后使用。

## 0. 编号、定位和 LaTeX 使用规则

### 0.1 七条修订版编号

| 七条修订版意见 | 本方案内容 | 原投稿 PDF 的主要位置 |
| --- | --- | --- |
| 3 | 整体几何归一化与编码映射、长度尺度 | §3.1–3.2，p.5；§3.4，p.8；§3.6，p.11 |
| 4 | 外边界参考推进方向、顶点对应与面内插值 | §3.1，p.5；§3.5 式（11）后，p.10；图 4，p.9 |
| 5 | 平滑对象、损失归约、图 3、五次插值的范围 | §3.4–3.6，pp.8–11；§4.2.2，pp.14–15；结论，p.18 |
| 6 | 表 4 计数、百分比和分箱口径 | 表 4 与 §4.2.3，p.17 |

第 1–2 条流场算例意见、第 7 条参考文献格式意见不在本方案内。这里的第 3–6 条编号对应当前七条修订版；不要与此前《IJNMF_审稿意见_7条.md》的旧编号混用。

### 0.2 在另一台电脑上的操作顺序

1. 复制一份当前 LaTeX 工程作为修订稿，在副本中操作。
2. 用表中的章节标题、图注和英文关键词定位源文件。源文件可能通过 `\input` 或 `\include` 分散，不能假定只有一个主 `.tex` 文件。
3. 修改顺序建议为：第 3 条坐标定义 → 第 4 条参考方向 → 第 5 条公式及图示 → 第 6 条表格。
4. 对“插入”内容使用新的公式标签；对“替换原公式”保留该公式原来的 `\label{...}`，同时删除旧公式内容，避免重复公式。
5. 保留原图、原表的 `\label{...}`。本方案中的原公式（12）、图 3、表 4 等只是旧稿定位信息，新增公式后编号会变化。
6. 正文交叉引用使用 `\eqref{...}` / `\ref{...}`；避免写死编号或使用 `\tag{12}` 强行维持旧编号。
7. 编译并检查所有交叉引用、公式换行、图示及表格。下文片段采用标准 LaTeX 和 `amsmath` 写法，不依赖自定义向量命令。

本方案不设置历史 α、γ、δ 的数值，也不推定初始网格生成工具或 TetGen 的历史分支。完成本方案代表完成这四条收窄后的说明与纠错，不代表所有复现参数问题已解决。

### 0.3 全文符号约定

| 符号 | 本方案中的含义 |
| --- | --- |
| `\mathbf X` | 原始输入坐标 |
| `\mathbf p` | 统一平移、均匀缩放后的几何坐标；继续沿用原场公式中的查询点符号 p |
| `\boldsymbol\xi` | HashGrid 内部编码坐标 |
| `\boldsymbol\Phi` | 提出的 HashGrid 网络输出的残差向量场 |
| `\mathbf u_{\mathrm{pred}}` | 几何先验与调制残差的组合场 |
| `\mathbf n^{\mathrm{out}}` | 外边界参考推进目标；保留原式（11）的符号，修正其文字定义 |

这样无需把全篇既有的 p 都改成带波浪号的符号，只需在 §3.1 定义 p 的尺度，并在 §3.4 将内部编码变量另记为 ξ。已有原稿若采用其他向量排版风格，可统一调整字体，保留三种坐标和三种场的区别。

## 1. 第 3 条：区分两级坐标处理，说明长度换算

### 1.1 查找位置与需要解决的问题

- §3.1，查找 `3D Surface Parsing and Spatial Discretization` 和 `Each spatial point is first normalized`。
- §3.4 第一段，查找 `Cartesian coordinates`、`geometry-dependent bounding box`。
- §3.6，查找式（14）和 `first-layer thickness`。

现稿把“几何整体归一化”和“编码坐标映射”概括为一次归一化。代码实际先用内壁 AABB 的中心与对角线长度统一变换内外边界，再对编码输入做逐轴 AABB 映射。几何距离和编码坐标的欧氏距离不能互换。

### 1.2 插入 A：在 §3.1 流程列表之后、§3.2 之前增加坐标约定

下列是可直接粘贴的正文。假定输入几何非退化；三个投稿模型保存的 scale 均非零。

```latex
Before constructing the training samples, the inner and outer surfaces
are transformed using the same translation and uniform scale. Let
$\mathbf X$ denote an input-coordinate position. The center and scale
are computed from the axis-aligned bounding box of the inner surface:
\begin{equation}
\begin{aligned}
\mathbf c &=\frac{\mathbf X_{\min}^{\mathrm{in}}
                  +\mathbf X_{\max}^{\mathrm{in}}}{2},\\
s &=\left\|\mathbf X_{\max}^{\mathrm{in}}
                 -\mathbf X_{\min}^{\mathrm{in}}\right\|_2,\\
\mathbf p &=\frac{\mathbf X-\mathbf c}{s},
\qquad \mathbf X=\mathbf c+s\mathbf p.
\end{aligned}
\label{eq:rev-global-coordinates}
\end{equation}
The same $\mathbf c$ and $s$ are applied to both surfaces. Throughout
the geometric-field construction and residual-field evaluation,
$\mathbf p$ denotes a position in this uniformly normalized geometry
space. Projection distances, sampling offsets, and finite-difference
steps are evaluated in this space. A normalized length
$\ell_{\mathrm{norm}}$ corresponds to an input-coordinate length
$\ell_{\mathrm{input}}=s\ell_{\mathrm{norm}}$.
```

解释：s 继承原始输入文件的长度单位。这里给的是数学换算，不应扩写为“程序自动恢复米制网格”或“已确认 Fluent 导入尺度”。当前导出代码没有在保存时自动执行乘 s 加 c；本条不依赖补齐那段历史操作。

### 1.3 替换 B：明确 §3.4 的坐标映射

保留第一段关于 HashGrid 表征作用的介绍，把原来笼统的 “each spatial point ... is first normalized within a geometry-dependent bounding box” 改为下面内容。不要同时保留旧句，造成两次处理仍被说成一次。

```latex
The uniformly normalized geometry coordinates $\mathbf p$ are mapped
once more to the unit cube for HashGrid feature lookup. For coordinate
component $k\in\{1,2,3\}$, the implementation uses
\begin{equation}
\xi_k=\operatorname{clip}\!\left(
 \frac{p_k-b_{\min,k}}{b_{\max,k}-b_{\min,k}+\varepsilon_{\mathrm{box}}},
 0,1\right),
\qquad \varepsilon_{\mathrm{box}}=10^{-8}.
\label{eq:rev-encoding-coordinates}
\end{equation}
Here $\mathbf b_{\min}$ and $\mathbf b_{\max}$ are the encoder bounds
constructed from the combined normalized inner and outer surfaces
with bounding-box padding. The coordinates $\boldsymbol\xi$ are used
for feature lookup and interpolation. Geometric distances and
finite-difference offsets continue to be defined in the uniformly
normalized geometry space of
Eq.~\eqref{eq:rev-global-coordinates}.
```

代码中合并 AABB 两侧各扩 0.1，映射分母添加 10⁻⁸，再截断至 [0,1]。上面的正文给出区分两种坐标所需的映射，没有改变调制或差分参数。

### 1.4 补充 C：在 §3.6 的层厚定义后加一句单位说明

```latex
The layer thicknesses used by the advancing procedure are expressed
in the uniformly normalized geometry coordinates. Their corresponding
input-coordinate lengths are obtained by multiplication by $s$;
the unit-cube coordinates used internally by the encoder do not
define the extrusion step length.
```

此句描述程序中层厚的坐标尺度。原表 1 中的层厚数值不在本方案中重新设置；也不要把原输入长度单位直接指定为米。

### 1.5 同步修改和完成条件

- §3.1 对训练输入的描述与 §3.4 一致：几何坐标 p 进入网络，网络内部映射成 ξ。
- 几何距离 d、有限差分偏移 δ 和层厚 h 都在整体归一化空间中理解；不要写成每个 Hash 层的单元宽度。
- 图 3 若标输入 p 和编码坐标，按本方案第 3.4 节统一。
- 完成后，读者能区分 X、p、ξ，并根据 s 换算原输入长度；无需知道历史 α、γ、δ 的具体数值才能理解这一关系。

完成以上修改后，可使用的英文回复：

> We have distinguished the uniform geometry normalization from the internal HashGrid coordinate mapping. The revised manuscript defines the common translation and scale applied to both surfaces, identifies the coordinate space used for geometric distances and finite-difference offsets, and gives the conversion between normalized and input-coordinate lengths.

## 2. 第 4 条：明确外边界参考推进方向与插值

### 2.1 查找位置

- §3.1 的单层三棱柱输入说明。
- §3.5，式（11）后的 `corresponding target direction`。
- 全文 `outer normal`、`outer-boundary normal`、`target boundary normal`。
- 图 4 中统一的 `Target Normal Vector` 标注。

代码读取单层 WEDGE，将前三个顶点作为内三角面、后三个作为外三角面，顶点配对为 0↔3、1↔4、2↔5。外参考目标来自这些对应边，未重新计算外表面几何法向。

### 2.2 插入 A：在 §3.1 坐标约定之后增加输入对应与目标定义

下列代码中的 X、Y 都是原输入坐标，p 是归一化后的外边界查询点。均匀缩放不改变有效对应边的单位方向；以下主公式限定于非退化对应边。

```latex
The input single-layer prismatic mesh supplies a correspondence
between the inner and outer surface vertices. For each wedge,
the first and last three vertices define the inner and outer
triangular faces, respectively, with corresponding vertex pairs.
Let $\mathbf X_j$ and $\mathbf Y_j$ denote a corresponding inner
and outer vertex in input coordinates. For a nondegenerate pair,
the vertex reference direction is
\begin{equation}
\mathbf t_j=\frac{\mathbf Y_j-\mathbf X_j}{
                  \|\mathbf Y_j-\mathbf X_j\|_2}.
\label{eq:rev-vertex-reference}
\end{equation}
These vectors represent the reference extrusion directions supplied
by the input layer. They are distinct from geometric normals
recomputed on the outer surface.

For a sampled point $\mathbf p$ on an outer triangle, let
$\beta_a(\mathbf p)$, $a=1,2,3$, be its barycentric coordinates.
The interpolated reference and the outer-boundary target are
\begin{equation}
\begin{aligned}
\mathbf r_{\mathrm{out}}(\mathbf p)
 &=\sum_{a=1}^{3}\beta_a(\mathbf p)\mathbf t_a,\\
\mathbf n^{\mathrm{out}}(\mathbf p)
 &=\mathcal N_{\mathrm{out}}\!\left(
            \mathbf r_{\mathrm{out}}(\mathbf p)\right).
\end{aligned}
\label{eq:rev-outer-target}
\end{equation}
The numerical target-normalization operator is
\begin{equation}
\mathcal N_{\mathrm{out}}(\mathbf v)=
\begin{cases}
\mathbf v/\|\mathbf v\|_2,
  &\|\mathbf v\|_2\geq\varepsilon_{\mathrm{out}},\\
\mathbf v,&\|\mathbf v\|_2<\varepsilon_{\mathrm{out}},
\end{cases}
\qquad\varepsilon_{\mathrm{out}}=10^{-8}.
\label{eq:rev-target-normalization}
\end{equation}
At the vertex-construction stage, an edge whose input-coordinate
norm is at most $10^{-8}$ is assigned the fallback vector $(0,0,1)$.
These numerical safeguards do not imply that all interpolated
targets have unit magnitude.
```

这些阈值是当前代码中可直接核对的处理约定，和待追溯的训练超参数不同。若希望正文更短，可将最后一个分段公式及其实现说明放进方法附录，正文保留到式 `eq:rev-outer-target`，并用引用说明归一化约定。主公式和有效非退化边的适用条件应保留。

不要把代码的极小向量分支写成“零向量自动变成有效单位法向”，也不要声称这些分支保证初始层没有自交。

### 2.3 替换 B：式（11）后的目标定义

保留原外边界损失公式及其原 `\label`，只把对应目标向量的解释替换为：

```latex
Here $\mathbf n_i^{\mathrm{out}}$ is the reference extrusion target
at the outer-boundary sample $\mathbf p_i^{\mathrm{out}}$, constructed
from the corresponding inner-to-outer vertex directions by
barycentric interpolation as defined in
Eq.~\eqref{eq:rev-outer-target}. The outer-boundary loss therefore
aligns the composite field with the reference directions supplied
by the input layer.
```

继续保留原文关于外边界损失权重角色的说明；本条不修改其数值。

### 2.4 同步修改图 4 和其他称谓

| 原来含糊的名称 | 建议名称 |
| --- | --- |
| 泛指内外两类目标的 `Target Normal Vector` | `Target Boundary Direction` |
| 外边界目标的 `outer-surface normal` | `outer-boundary reference direction` |
| 特指内壁目标时的 `wall normal` | 保留；内壁几何法向与外参考方向不是同一概念 |

图 4 图注可补充：

```latex
The inner-boundary targets are wall-normal directions, whereas
the outer-boundary targets are reference extrusion directions
derived from the input-layer vertex correspondence.
```

若图 4 的文字在图片中，需在图源中改标注；仅改图注不能改变图片里的字。但无需改变示意图角度关系或重新计算实验数据。

完成后可使用的英文回复：

> We have defined the outer-boundary targets as reference extrusion directions derived from corresponding inner and outer vertices. The revised text gives their barycentric interpolation and numerical normalization, and distinguishes these targets from geometric outer-surface normals. The terminology in the loss description and the boundary-loss illustration has been made consistent.

## 3. 第 5 条：统一平滑对象、公式、图 3 和结论范围

### 3.1 先统一计算顺序

| 阶段 | 实际对象 | 文中应采用的含义 |
| --- | --- | --- |
| HashGrid 解码器输出 | Φ | 未进行输出单位化的残差向量场 |
| 几何与网络混合 | u_pred=γu_GGGF+f(d)Φ | 归一化前的组合场，保留原式（6）、（10）的形式 |
| 推进 | u_pred/(‖u_pred‖+η_adv) | 用于数值步进的归一化近似 |
| 平滑训练损失 | 对 Φ 的有限差分拉普拉斯 | 不直接计算组合场或最终推进方向的拉普拉斯 |

以上描述针对提出的 HashGrid 表示。不要据此将标准 MLP 基线的输出处理也改写成完全相同的实现。

### 3.2 替换 A：§3.4 对平滑机制的说明

查找 `To address this issue, we introduce a Laplacian smoothing loss` 开头、包含 `second-order differential operator` 的段落。用下文替换该段，避免保留其中不明确的 `\nabla^2 u`。

```latex
The Laplacian regularizer is applied directly to the learned residual
field $\boldsymbol\Phi(\mathbf p;\theta)$. At sampled interior points,
central finite differences penalize the component-wise second-order
variation of this residual field. The geometric guidance field and
distance modulation are evaluated separately when constructing
$\mathbf u_{\mathrm{pred}}$. Residual regularization is intended to
reduce oscillatory corrections; it does not by itself establish
global smoothness of the composite field or its normalized
advancing direction.
```

### 3.3 替换 B：式（12）与式（13）的数学定义

在 §3.5 找到原 `L_smooth` 公式。代码的 `lap_val` 是 B×3 张量，随后计算 `torch.mean(lap_val ** 2)`，因此用下面公式替换原式（12）。**把原式（12）的 `\label{...}` 放回相同位置，继续供原引用使用。**

```latex
\begin{equation}
L_{\mathrm{smooth}}
=\frac{1}{3B}\sum_{i=1}^{B}
 \left\|\Delta_\delta\boldsymbol\Phi
       (\mathbf p_i^{\Omega};\theta)\right\|_2^2.
% Retain the existing label of the original smoothing-loss equation.
\end{equation}
```

把原式（13）从“连续拉普拉斯近似”写成明确的有限差分算子定义。仍保留原式（13）的标签：

```latex
\begin{equation}
\Delta_\delta\boldsymbol\Phi(\mathbf p;\theta)
=\sum_{k=1}^{3}
 \frac{\boldsymbol\Phi(\mathbf p+\delta\mathbf e_k;\theta)
      -2\boldsymbol\Phi(\mathbf p;\theta)
      +\boldsymbol\Phi(\mathbf p-\delta\mathbf e_k;\theta)}{\delta^2}.
% Retain the existing label of the original finite-difference equation.
\end{equation}
```

公式之后增加或替换相应解释：

```latex
Here $B$ is the number of interior samples used in the current
training step, and the regularizer is averaged over both the samples
and the three output components. The finite-difference operator
$\Delta_\delta$ approximates the Laplacian using the coordinate
directions $\mathbf e_k$ and a step $\delta$ in uniformly normalized
geometry coordinates. The three directional second differences are
summed before taking the squared vector norm.
```

这项修改使论文准确报告既有计算。原稿的向量范数平方平均与实现相差 1/3，采用上述定义后保留实际训练权重，不要再把 λ_s 除以 3，也不要改表 2、表 3 的结果来配合公式。此处不需要设置新的 δ 数值。

### 3.4 修正 C：图 3 的计算路径和标签

在 LaTeX 中查找图注 `Multiresolution Boundary-Constrained Neural Field`，找到对应 `\includegraphics`。若图本身由外部图片提供，需要修改该图片的可编辑源；只改 `.tex` 中的图注不会改变图片内容。

| 图 3 原内容 | 修改为 |
| --- | --- |
| `normalized residual correction` | `residual correction` |
| 平滑框 `L_lap=||∇²u_pred||²`，从组合场连入 | `L_smooth`，由残差 Φ 连入；公式按 1/(3B) 的有限差分归约 |
| 统一的 `L_bc=1-cos(u_pred,n_b)` | 内边界为 Φ 与 n_in 的余弦损失，外边界为 u_pred 与 n_out 的余弦损失 |
| `a_0 L_bc+a_1 L_lap` | 与原式（8）一致的三项加权总损失 |
| 未区分的坐标 `p` / `p_hat` | p 为整体归一化查询点，ξ 为编码内部坐标；与第 3 条保持一致 |

图中的理想余弦记号可以作为边界损失的简写；正文继续定义实际使用的余弦损失。不要在图中把“残差输出”单位化后再送入混合公式。

**若另一台电脑只有旧图图片，没有绘图源：可使用下面的纯 LaTeX 版示意图。** 它保留编码、残差、混合、三项损失和推进阶段的关系，不需要 TikZ 或额外画图软件。替换原图 3 环境中的图片主体，保留原 `\begin{figure}`、`\caption`、`\label` 和 `\end{figure}`；不要另建一个重复的图 3。

```latex
\begin{minipage}{0.98\linewidth}
\centering
\small
\setlength{\fboxsep}{6pt}
\fbox{\parbox{0.94\linewidth}{\centering
Coordinate encoding and residual prediction\\[3pt]
$\mathbf p\longrightarrow\boldsymbol\xi
 \longrightarrow\mathrm{HashGrid}$
 (16 levels, 2 features per level)\\[3pt]
32-dimensional features $\longrightarrow$
MLP (64, 64; SiLU) $\longrightarrow$
$\boldsymbol\Phi(\mathbf p;\theta)$
}}\par\vspace{5pt}
$\Downarrow$\par\vspace{5pt}
\fbox{\parbox{0.94\linewidth}{\centering
Geometric guidance and residual composition\\[3pt]
$\mathbf u_{\mathrm{pred}}(\mathbf p)
 =\gamma\mathbf u_{\mathrm{GGGF}}(\mathbf p)
  +f(d)\boldsymbol\Phi(\mathbf p;\theta)$
}}\par\vspace{5pt}
\fbox{\parbox{0.94\linewidth}{\centering
Training objective: optimize $\theta$\\[3pt]
$\begin{aligned}
L_{\mathrm{in}}
 &=\operatorname{mean}\,[1-\operatorname{cos}
       (\boldsymbol\Phi,\mathbf n^{\mathrm{in}})],\\
L_{\mathrm{out}}
 &=\operatorname{mean}\,[1-\operatorname{cos}
       (\mathbf u_{\mathrm{pred}},\mathbf n^{\mathrm{out}})],\\
L_{\mathrm{smooth}}
 &=\frac{1}{3B}\sum_{i=1}^{B}
    \|\Delta_\delta\boldsymbol\Phi(\mathbf p_i^{\Omega};\theta)\|_2^2,\\
L_{\mathrm{total}}
 &=\lambda_{\mathrm{in}}L_{\mathrm{in}}
   +\lambda_{\mathrm{out}}L_{\mathrm{out}}
   +\lambda_sL_{\mathrm{smooth}}.
\end{aligned}$
}}\par\vspace{5pt}
\fbox{\parbox{0.94\linewidth}{\centering
After training: advancing-layer generation\\[3pt]
$\mathbf s_{\eta}(\mathbf p)
 =\frac{\mathbf u_{\mathrm{pred}}(\mathbf p)}{
    \|\mathbf u_{\mathrm{pred}}(\mathbf p)\|_2+\eta_{\mathrm{adv}}}$,
\quad
$\mathbf p_j^{(i+1)}=\mathbf p_j^{(i)}
        +h_i\mathbf s_{\eta}(\mathbf p_j^{(i)})$
}}
\end{minipage}
```

原图注可改为以下句子。将其文字粘贴进原 `\caption{...}`，不要重复增加 caption：

> Multiresolution boundary-constrained neural field. The HashGrid decoder predicts a residual correction, which is combined with geometric guidance. The inner-boundary loss acts on the residual, the outer-boundary loss acts on the composite field, and the Laplacian regularizer acts on the residual. Direction normalization is used during advancing-layer generation.

这是一张可替换的概念图。若保留原精细网络结构图，按前面的逐项清单修改即可，不必采用此简版。

### 3.5 替换 D：五次插值的适用范围

保留原式（5）的五次 smootherstep 多项式。查找其后关于 `Cubic smoothstep`、`Higher-order smoothstep kernels` 和“更高阶会过度平滑”的讨论。保留端点导数事实，用下文替换未经实验支持的性能推断：

```latex
The fifth-order kernel has zero first and second derivatives at
both endpoints. This provides transitions compatible with $C^2$
continuity between adjacent encoding cells in the interior of
the encoding domain.
Together with the smooth SiLU decoder, this property supports the
regularity of the residual representation used by the finite-difference
regularizer. It concerns the encoded residual representation and
does not establish global smoothness of the composite field or
the normalized advancing direction.
```

在 §3.4 末尾补充最终方向的适用条件：

```latex
The geometric guidance field and fused distance depend on a finite
set of nearby surface triangles. Changes in this candidate set may
affect their continuity. Moreover, normalization can amplify local
directional variation when the composite vector has small magnitude.
The formulation therefore provides residual-field regularization;
no global continuity or nonzero-magnitude guarantee for the final
advancing field is established here.
```

此处没有承诺补做方向场测量，也没有声称已经通过五次与三次、线性插值对比证明性能优势。

### 3.6 补充 E：式（14）的数值归一化

保留原式（14）的非零组合场下理想单位方向形式；公式后加下列实现说明：

```latex
The ideal normalized expression assumes a nonzero composite field.
In the implementation, the advancing vector is evaluated as
$\mathbf u_{\mathrm{pred}}/
(\|\mathbf u_{\mathrm{pred}}\|_2+\eta_{\mathrm{adv}})$,
with $\eta_{\mathrm{adv}}=10^{-9}$.
This numerical regularization avoids division by zero; a vanishing
or very small composite vector does not define a valid unit
advancing direction.
```

当前额外前沿方向平滑开关为 False。本方案描述残差正则化，不增加“实验中还使用额外前沿法向平滑”的陈述。

### 3.7 同步 F：流程描述、消融解释、摘要和结论

下面按原文关键词逐处修改；不要对全文 `smooth` 一词无差别替换，因为“网格外观更平滑”仍可作为已有图像的观察。

| 原位置或关键词 | 建议改写方向 |
| --- | --- |
| §3.1，`smooth, locally adaptive ... throughout the global domain` | 改为局部自适应推进及残差变化正则化，去掉整个域内的最终方向光滑保证 |
| §3.4，`producing a smooth and locally adaptive growth-direction field` | 改为 `providing a locally adaptive growth-direction field with regularized residual corrections` |
| §4.2.2，`enforces second-order spatial continuity across the computational domain` | 改为在采样点惩罚残差二阶差分变化 |
| 摘要、引言、结论出现的保证性语句 | 区分编码连续性、残差正则化和已有网格质量观察，不将三者合写成最终方向全局连续定理 |

§3.1 相应收尾可改为：

```latex
The combined field provides locally adaptive boundary-layer growth
directions, while the regularizer controls the second-order
finite-difference variation of the learned residual at sampled points.
```

§4.2.2 中原强结论可替换为：

```latex
The Laplacian term penalizes second-order finite-difference variation
of the residual field at sampled interior points. The observed mesh
comparisons and average quality metrics are consistent with reduced
local irregularity under this regularization. These observations
do not constitute a proof of global continuity of the final
advancing direction.
```

结论相关句可替换为：

```latex
The Laplacian loss regularizes the learned residual field and is
associated with improved average mesh-quality metrics in the reported
comparisons. The interpolation and residual regularization do not
provide a global smoothness guarantee for the composite advancing
direction.
```

保留其余已经有数据支撑的实验结果。图 5 若包含正则化变量，也统一为 Φ。

完成后可使用的英文回复：

> We have clarified that the Laplacian regularizer acts directly on the residual field. The revised loss definition matches the implementation's averaging over samples and output components, and Fig. 3 now distinguishes the inner-boundary, outer-boundary and residual-regularization paths. We have restricted the continuity discussion to the encoded residual representation and stated the limitations of the final normalized advancing field. These revisions correct the mathematical description without changing the training procedure or reported experiment data.

## 4. 第 6 条：核对并修正表 4

### 4.1 在另一台电脑直接定位需要修改的那一格

查找表注 `Distribution of orthogonal quality and equiangle skewness` 或 `2130850`、`29684`、`29,684`。

| 项目 | HashGrid | MLP |
| --- | ---: | ---: |
| 正交质量总计数 | 2,130,850 | 2,130,850 |
| 偏斜度总计数 | 2,130,850 | 2,130,850 |
| 偏斜度最后一档 [0.9,1.0] 数量 | **29,684，保留** | **29,000，替换原 29,684** |
| 对应最后一档百分比 | 1.39%，保留 | 1.36%，保留 |

正确值由现存两套数组、配套 CSV 和 Excel 一致支持，未重新生成网格。原稿 MLP 偏斜度合计为 2,131,534，多出的 684 正好来自末档的错误计数。

仅凭四舍五入后的 1.36% 不能唯一推出 29,000；准确值还由总数减前九档 2,101,850、以及原数组共同确认。

### 4.2 可直接替换的最后一行

以下列顺序与原表相同：正交质量区间、HashGrid 数量/百分比、MLP 数量/百分比、偏斜度区间、HashGrid 数量/百分比、MLP 数量/百分比。原表已有十列结构时，替换对应行即可。

```latex
$0.9$--$1.0$ & 1905628 & 89.43 & 1600374 & 75.10 & $0.9$--$1.0$ & 29684 & 1.39 & 29000 & 1.36 \\
```

表头的百分号应写成 `\%`。本表百分比列的数据单元格仅填 `1.36` 等数值，不必在每格再加百分号。保留原 `tabular` 的列定义、表头、横线和表标签。

### 4.3 完整十行数据备份

若希望整体复核表体，可以用下列十行替换原十行数据。**4.2 和 4.3 二选一使用，不要同时追加，避免多出第十一行。**

```latex
$0.0$--$0.1$ & 7250 & 0.34 & 22653 & 1.06 & $0.0$--$0.1$ & 674659 & 31.66 & 501737 & 23.55 \\
$0.1$--$0.2$ & 11001 & 0.52 & 20057 & 0.94 & $0.1$--$0.2$ & 477624 & 22.41 & 470831 & 22.10 \\
$0.2$--$0.3$ & 11024 & 0.52 & 14849 & 0.70 & $0.2$--$0.3$ & 319469 & 14.99 & 358929 & 16.84 \\
$0.3$--$0.4$ & 10944 & 0.51 & 16284 & 0.76 & $0.3$--$0.4$ & 204799 & 9.61 & 271303 & 12.73 \\
$0.4$--$0.5$ & 13676 & 0.64 & 23526 & 1.10 & $0.4$--$0.5$ & 107091 & 5.03 & 171079 & 8.03 \\
$0.5$--$0.6$ & 20030 & 0.94 & 32423 & 1.52 & $0.5$--$0.6$ & 85516 & 4.01 & 122023 & 5.73 \\
$0.6$--$0.7$ & 18757 & 0.88 & 52895 & 2.48 & $0.6$--$0.7$ & 77382 & 3.63 & 88852 & 4.17 \\
$0.7$--$0.8$ & 28388 & 1.33 & 118464 & 5.56 & $0.7$--$0.8$ & 80181 & 3.76 & 78300 & 3.67 \\
$0.8$--$0.9$ & 104152 & 4.89 & 229325 & 10.76 & $0.8$--$0.9$ & 74445 & 3.49 & 38796 & 1.82 \\
$0.9$--$1.0$ & 1905628 & 89.43 & 1600374 & 75.10 & $0.9$--$1.0$ & 29684 & 1.39 & 29000 & 1.36 \\
```

### 4.4 表注与正文说明

将下文放在原表 4 的 `tabular` 结束后、`table` 环境结束前；或把文字并入原表注机制。不要直接放进数据行。

```latex
\par\smallskip
{\footnotesize\noindent
For each method, both metrics are evaluated on the same set of
2,130,850 generated prism cells. Bins are left-closed and right-open,
except for the final bin $[0.9,1.0]$, which includes both endpoints.
Percentages are calculated using the total number of prism cells
for that method and rounded to two decimal places. Their displayed
sum may therefore differ slightly from $100\%$.
\par}
```

该总体是边界层生成棱柱，不是 Fluent 完整流体域总单元数。前述端点规则对应当前 `numpy.histogram` 的分箱约定。

§4.2.3 原有正交质量最高档 89.43% 与 75.10% 的对比正确，可保留。若增加偏斜度末档说明，可使用：

```latex
In the highest-skewness bin, $[0.9,1.0]$, the HashGrid and MLP meshes
contain 29,684 cells ($1.39\%$) and 29,000 cells ($1.36\%$), respectively.
The comparison is therefore interpreted using the overall quality
distribution rather than improvement in every individual bin.
```

这段是可选补充。若原文没有讨论末档，也可以仅修正计数并加表注。不要因修正了这一格而改写成“HashGrid 在每个分箱都更好”。

### 4.5 表格在另一台电脑上的自检数字

| 显示百分比之和 | 正交质量 | 偏斜度 |
| --- | ---: | ---: |
| HashGrid | 100.00% | 99.98% |
| MLP | 99.98% | 100.00% |

这些差异来自逐档保留两位小数，无需为了凑成 100% 修改某一档。四个整数计数列必须各自严格合计 2,130,850。

完成后可使用的英文回复：

> We have checked the original per-cell quality arrays and the corresponding bin counts. The MLP skewness count in the final bin has been corrected from 29,684 to 29,000, while the corresponding percentage remains 1.36%. Both metric columns now sum to 2,130,850 cells for each method. We have also specified the evaluated cell population, bin endpoints and percentage-rounding convention in the table note.

## 5. 作者自查附带更正：表 2

这不是新增的第九条审稿意见，也不是第 6 条中声称审稿人已经识别的问题。

原稿表 2 中 model1、λ=0.05、Min. Equiangle Skewness 的 `0.0003` 与原数组不符。原始最小值为 **0.00003693023700925835**，按原表四位小数精度应显示 **0.0000**。在表 2 对应位置只更改这一格，保持同一数值精度，不要把其他模型的 0.0003 一并替换。

审稿人仅凭现有表 2 通常无法判断这格有误；它属于作者回查原数据发现的附带更正。回复中需要提及时，可写：

> During the accompanying review of the quality statistics, we also corrected the minimum equiangle skewness for model1 with smoothing in the corresponding table. The corrected value is 0.0000 at the reported four-decimal precision; the underlying value is approximately $3.6930\times10^{-5}$.

不要将显示值 0.0000 写成真实偏斜度恰好为零，也不要据此新增退化单元判断。

## 6. 迁移到 LaTeX 工程后的完成清单

- [ ] 正文明确区分原输入 X、整体归一化 p、编码坐标 ξ。
- [ ] 内外边界共用 c、s；原输入长度换算明确，未补写未经确认的物理单位。
- [ ] 外边界目标定义为对应边参考方向，给出重心插值，说明非极小向量归一化及实际阈值约定。
- [ ] 原式（11）与图 4 使用相同的外目标定义；内壁 wall normal 的正确称谓保留。
- [ ] 正则化对象在 §3.4–3.5、图 3、图 5 与实验解释中统一为 Φ。
- [ ] 原式（12）改为 1/(3B)，原式（13）明确定义 Δδ，保留各自原标签。
- [ ] 图 3 区分内边界残差监督、外边界组合场监督与残差平滑；总损失和式（8）一致。
- [ ] 五次插值的连续性限定到编码/残差，未承诺最终推进方向全局光滑或永不为零。
- [ ] 原式（14）的理想非零条件及数值归一化说明齐全。
- [ ] 表 4 的 MLP 末档为 29,000/1.36%，HashGrid 为 29,684/1.39%，四列计数总数一致。
- [ ] 表 4 的总体、分箱端点、百分比精度已说明；未将此单元数混用到 Fluent 完整域。
- [ ] 表 2 附带更正仅针对指定一格，真实非零最小值与显示精度的区别清楚。
- [ ] 使用 `\label` / `\ref` / `\eqref` 更新交叉引用；没有遗留硬编码的旧公式编号。
- [ ] 没有重复插入两份表体、两个图 3 或替换前后的两套公式。
- [ ] 按原工程编译流程处理参考文献及交叉引用，检查所有新增公式、表注和图中文字。
- [ ] 完成实际修改后，才把对应英文回复草稿作为已完成的修订说明。

## 7. 已嵌入的代码证据与本机来源

以下证据用于审查本方案；前文已经给出修改所需内容，无需在另一台电脑访问这些路径。

| 证据 | 核查位置 | 关键实际行为 |
| --- | --- | --- |
| 整体变换 | `train_model_3d.py:164–175,604–607` | 内壁 bounds 中心、mesh.scale；外壁同变换 |
| 编码映射 | `train_model_3d.py:419–421`、`utils.py:188–203` | 合并 AABB 加边距；逐轴映射、clip；五次插值 |
| 顶点参考方向 | `train_model_3d.py:71–85` | 对应边单位化；极小边回退 (0,0,1) |
| 目标插值 | `train_model_3d.py:388–395` | 重心插值；小于 10⁻⁸ 的范数分母置 1 |
| 残差与边界损失 | `utils.py:254–259`、`train_model_3d.py:483–487,510–512` | HashGrid 原始残差；外监督组合场，内监督残差 |
| 拉普拉斯归约 | `utils.py:265–292`、`train_model_3d.py:543–546` | 三轴差分先相加，B×3 平方后 mean |
| 推进归一化 | `generate_mesh_3d.py:865–867` | 范数加 10⁻⁹；额外方向平滑为 False |
| 表 4 数据 | `structure/pl002/{hashgrid,mlp}` 下两组 `.npy` 和 CSV | 每数组 2,130,850 个值，无 NaN/Inf；十档与 CSV 一致 |

表 4 分箱统计关键实现为：

```python
bins = np.arange(0.0, 1.1, 0.1)
counts, _ = np.histogram(values, bins=bins)
percentage = counts / len(values) * 100
# Each displayed percentage is rounded to two decimal places.
```

本机来源入口：

- [七条修订版审稿建议](E:/ProjectCode/codePY/mesh_model_train/3d/IJNMF_审稿建议_7条.md)
- [投稿 PDF](E:/ProjectCode/codePY/mesh_model_train/3d/01_Main_Manuscript_IJNMF.pdf)
- [训练代码](E:/ProjectCode/codePY/mesh_model_train/3d/train_model_3d.py)
- [模型与算子](E:/ProjectCode/codePY/mesh_model_train/3d/utils.py)
- [推进代码](E:/ProjectCode/codePY/mesh_model_train/3d/generate_mesh_3d.py)
- [分箱脚本](E:/ProjectCode/codePY/mesh_model_train/3d/drawhistograms.py)
- [最终统计 Excel](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/data.xlsx)
- [表 4 HashGrid CSV](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/hashgrid/mesh_quality_stats.csv)
- [表 4 MLP CSV](E:/ProjectCode/codePY/mesh_model_train/3d/hash/Ablation_new/newinput/structure/pl002/mlp/mesh_quality_stats.csv)

本文中的章节与页码均以当前投稿 PDF 为定位基准；新插入公式后，以修订工程的自动编号为准。

## 8. 本方案的验证范围

- 七条修订版审稿建议的编号为连续的 1–7，四条修正范围与第 3–6 条对应。
- 表 4 完整十行逐项与两套配套 CSV 核对，CSV 又与现有逐单元质量数组分箱一致。
- 本文 21 个 LaTeX 代码块已放入独立 `article` 测试文档，在 TeX Live 2025 的 pdfLaTeX 下通过编译；最终日志无未定义引用或溢出警告。
- 已查看有限差分公式、纯 LaTeX 图 3 和完整表体的编译结果，未见截断或重叠。
- 这项验证覆盖片段语法及独立排版，不等于已经编译另一台电脑上的完整期刊工程。移入原模板后仍需按原工程流程编译，保留原标签并检查最终版式。
