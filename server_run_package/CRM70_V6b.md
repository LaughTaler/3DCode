# CRM70 V6b 后缘识别对照

在服务器上解压，进入 server_run_package，使用原来的训练环境执行

```bash
python run_case.py --case crm70 --variant optimized_v6b --seed 42 --device cuda --output runs/crm70_v6b
```

输出目录位于 server_run_package 的上一级。请使用新的空目录。默认从头训练 75000 步，生成 30 层，再自动统计与绘图。无需复制旧权重或重新运行 V6。

## 控制变量

- V6b 沿用 V6 的壁面锐边、凸棱互近匹配、窄面横向路径、展向连通性和凹角保护规则。移除输入方向总转角、转向路径长度比及投影张角对截面入选的限制。方向仍用于参考方向混合和角度统计。
- 继续使用输入 CRM_70in_spread.vtk、首层 0.001478、增长 1.2、30 层、HYBRID 0.25、第 15 层近似等权。训练与生成使用同一份 config_snapshot.py，覆盖值在文件末尾。保留原特征识别尺度。没有引入 V8 几何优化、反转损失或推进后修正。
- 本地预检在相同壁面的两份输入上均识别出 158 个截面。新输入预计日志为 V6b wall-only detection: strips=2, sections=158, guide turns <=35 deg=42。凸角核心 1422 列，过渡带 19422 列。

## 对照

- crm_summary.csv 汇总全机连续雅可比非正、负体积、首次出现层数、翼根局部前沿穿插以及后缘统计。crm_layers.csv 为逐层数据。局部穿插检查不覆盖所有跨层碰撞。
- crm_sections.csv 的 original 为原 V6 已识别的 116 个截面，added 为本次新增的 42 个截面。包内 crm70_v6_sections.csv 使用原 V6 服务器网格在同一组截面上重算。请分别比较相同组的 median_cv（越低越均匀）、median_spacing_ratio（越高越均匀）和 nonpositive_gaps（越少越好）。hash/fan_check.csv 统计全部 158 个截面。
- V6 原始 30 层网格有 1366 个局部反转、557 个负体积，首发层分别为 15 和 21。V6b 的正式结果需训练后验证。
- 如需重算报告，在 server_run_package 下运行 python crm_v6b_report.py ../runs/crm70_v6b。报告脚本仅读取网格并写出统计表，原 V6 检测器只用于分组。
