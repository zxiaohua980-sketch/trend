请整理 bb_breakout 研究项目的输出文件到以下目录结构：

bb_breakout/
├── raw_results/              # 原始回测数据CSV
├── walk_forward/             # Walk-forward验证结果
├── parameter_sweeps/         # 参数扫描结果
├── reports/                  # 研究报告MD
├── charts/                   # 图表（如有）
├── failed_variants/          # 失败的版本记录
└── production_candidates/    # 值得进入下一轮的候选版本

文件来源：
1. C:\Users\86640\london_breakout\output\ 下所有与bb_breakout研究相关的文件
2. C:\Users\86640\london_breakout\output\bb_breakout\ 下已有文件
3. 这次研究新生成的脚本 (如 real_data_research.py, real_data_backtest.py 等)

请执行以下操作：
1. 扫描 C:\Users\86640\london_breakout\ 下所有新生成的 .py, .csv, .md, .txt, .json 文件
2. 按逻辑分类移动到对应子目录
3. 在 bb_breakout/ 根目录生成一个 INDEX.md 说明每个文件的位置和用途
4. 清理重复文件

只整理文件，不要重新跑回测。
