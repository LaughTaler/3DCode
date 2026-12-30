# CRM_70in_spread 的 V6 / V8 对照

在已装好原训练依赖和 CUDA 版 PyTorch 的服务器上，进入解压后的 server_run_package，执行

```bash
python crm_pair.py --device cuda --output runs/crm70_pair
```

程序顺序运行 V6 和 V8。两组独立随机初始化，种子 42，各 75000 次 Adam 更新，生成 30 层并执行检查。默认不读取旧权重。相对输出路径从 server_run_package 的上级目录起算。请为新实验使用新的输出目录。

如果只想先验证 V6，可以单独运行第一条命令。后续两条命令可补齐 V8 和对比表。

```bash
python run_case.py --case crm70 --variant optimized_v6 --seed 42 --device cuda --output runs/crm70_pair/v6
python run_case.py --case crm70 --variant optimized_v8 --seed 42 --device cuda --output runs/crm70_pair/v8
python crm_pair.py --stage compare --output runs/crm70_pair
```

## 实验设置

- 输入为 inputs/CRM_70in_spread.vtk。首层为输入坐标的 0.001478，每层增长 1.2 倍，30 层累计路径 1.746821。第 15 层开始时以前 14 步累计长度标定等权位置。距壁距离沿用最近三角面距离，斜向推进时实测比例会有偏差。
- crm_settings.py 在训练前将同一组设置写入各自的 config_snapshot.py 末尾。HYBRID = 0.25，输入尺度 3398.14388553，归一化首层 4.34943325e-7，EXP_DECAY_RATE 约 11173.47677。生成时读取同一配置。原始配置文件中的旧值只适用于其他算例。
- 两组共用原 V6 凹凸角自适应范围（原 25 层累计长度约 36.155），保持后缘识别和翼根统计区域一致。训练域内近壁采样范围使用新 30 层累计路径。新参数只用于 crm70。保留四项损失、原 HashGrid 和推进算法，关闭推进修补，不做生成后几何优化。生成的 VTK 使用归一化坐标，采用二进制存储。
- V6 不做额外的几何方向优化。V8 按原版在翼根凹交线附近对单层输入方向做直推筛查，优化有风险的方向并替换对应的监督。没有加入其他全壁面优化。检查 v8/train.log 中的 changed 和 labels replaced。本地 3 步验证为 0，表示筛查未触发修正。若 identical_directions 为 True，不能将结果差异解释为优化收益。

## 查看结果

- comparison.csv 为两组对照，v6 和 v8 下的 crm_layers.csv 为逐层检查。bad 为连续雅可比行列式最小值非正的三棱柱数，negative_volume 为负体积数，zero_volume 为零体积数。两类检查的失效单元可能重叠。翼根按距凹交线的壁面顶点筛选，翼尖按壁面三角形重心的 |Y| 大于 1100 筛选。
- ratio15、ratio30 是网络项与参考项模长比的中位数。outer_cv 越低代表后缘角间距越均匀，outer_spacing 越接近 1 代表最小和最大间距越接近。root_front_pairs 只统计翼根区同层前沿严格穿插，不能排除其他碰撞。
- 如果只做训练和标签核对可加 --stage train。之后用相同输出目录加 --stage generate。若两个版本已生成，--stage compare 可重算指标。短测可用 --steps 3 --stage train 并指定独立输出目录。
