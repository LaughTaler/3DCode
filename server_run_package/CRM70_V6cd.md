# CRM70 V6b 单变量实验

解压后进入 server_run_package，沿用 V6b 服务器环境。两条命令分别从头训练 75000 步，生成 30 层并统计。输出目录在包的上一级，须为空或尚未创建。

```bash
python run_case.py --case crm70 --variant optimized_v6c --seed 42 --device cuda --output runs/crm70_v6c
python run_case.py --case crm70 --variant optimized_v6d --seed 42 --device cuda --output runs/crm70_v6d
```

- V6c 单独将 FEATURE_DIR_WEIGHT 从 0.1 提至 1.0。特征点域内方向损失系数由 0.025 提高到 0.25。
- V6d 保持 FEATURE_DIR_WEIGHT 为 0.1。仅把全局 HashGrid 第 16 级从 512 提至 2048，前 15 级保持原值。HASH_SCHEDULE_MAX 固定在 512 以保持原层级序列和训练、验证平滑步长 2/512。未启用局部自适应。
- 两组均沿用 V6b 的 CRM_70in_spread.vtk、首层 0.001478、增长率 1.2、原混合公式、凹凸角检测及推进流程。各自与 V6b 比较。
- 对照 V6b 的 72 个非正 Jacobian、56 个负体积及第 27 层首次负体积，查看 crm_summary.csv、crm_layers.csv。用 crm_sections.csv 分别核对原 116 个和新增 42 个截面的圆弧间距与角度。保留整个结果目录以便回溯。
