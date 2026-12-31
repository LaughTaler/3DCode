# CRM70 V6e 与 V6f

解压后进入 server_run_package，在原 V6c、V6d 环境依次运行。两次都从头训练 75000 步，生成 30 层，自动统计和绘图。输出目录位于包的上一级，须为空或尚未创建。

```bash
python run_case.py --case crm70 --variant optimized_v6e --seed 42 --device cuda --output runs/crm70_v6e
python run_case.py --case crm70 --variant optimized_v6f --seed 42 --device cuda --output runs/crm70_v6f
```

| 版本 | 特征区域相对权重 | 特征区域域内方向损失系数 | 最细级分辨率 |
|---|---:|---:|---:|
| V6b | 0.1 | 0.025 | 512 |
| V6c | 1.0 | 0.25 | 512 |
| V6d | 0.1 | 0.025 | 2048 |
| V6e | 2.0 | 0.50 | 512 |
| V6f | 1.0 | 0.25 | 2048 |

V6e 与 V6c 比较，V6f 与 V6d 比较，分别考察特征区域方向监督权重。V6f 与 V6c 比较可单独考察最细级分辨率。前 15 级及平滑步长 2/512 均保持一致。V6e 允许有限非负的特征权重超过 1。

保留完整输出目录。用 crm_summary.csv 和 crm_layers.csv 比较反转、负体积、翼根与首次异常层数，用 crm_sections.csv 比较原 116 个与新增 42 个后缘截面。
