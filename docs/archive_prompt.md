请将 breakout_horizon_study 研究正式归档进：

C:\Users\86640\london_breakout\output\bb_breakout\

==================================================
目录结构
==================================================

bb_breakout/
├── 00_executive_summary/
├── 01_raw_results/
├── 02_edge_decay/
├── 03_failure_analysis/
├── 04_horizon_study/
│   └── csv/
├── 05_execution_audit/
├── 06_market_structure_framework/
├── 07_scripts/
├── 08_archive_do_not_trade/
└── README.md

==================================================
需要归档的文件
==================================================

1.
C:\Users\86640\london_breakout\breakout_horizon_study.md
→ 04_horizon_study/

2.
C:\Users\86640\london_breakout\breakout_behavior_map.md
→ 06_market_structure_framework/

3.
C:\Users\86640\london_breakout\breakout_classification.csv
C:\Users\86640\london_breakout\edge_decay_by_horizon.csv
C:\Users\86640\london_breakout\overextension_by_horizon.csv
C:\Users\86640\london_breakout\sequential_breakout_decay.csv
C:\Users\86640\london_breakout\horizon_comparison.csv
→ 04_horizon_study/csv/

4.
C:\Users\86640\london_breakout\EXECUTIVE_BRIEF.txt
→ 00_executive_summary/

5.
C:\Users\86640\london_breakout\research_output\*.csv
→ 01_raw_results/

6.
C:\Users\86640\london_breakout\edge_research_v2.py
C:\Users\86640\london_breakout\output\bb_breakout\scripts\*.py
→ 07_scripts/

7.
C:\Users\86640\london_breakout\output\bb_breakout\failed_variants\*
→ 08_archive_do_not_trade/

8.
C:\Users\86640\london_breakout\output\bb_breakout\reports\*.md
→ 00_executive_summary/

9.
C:\Users\86640\london_breakout\output\bb_breakout\walk_forward\*
→ 02_edge_decay/

10.
C:\Users\86640\london_breakout\output\bb_breakout\parameter_sweeps\*
→ 01_raw_results/

==================================================
新增生成文件
==================================================

1. MARKET_STRUCTURE_NOTES.md → 06_market_structure_framework/

总结：

- 5-bar breakout 的行为特征
- 20-bar breakout 的行为特征
- 50-bar breakout 的行为特征
- 100-bar breakout 的行为特征

重点：
这些不是"参数"，而是不同市场结构层级。

--------------------------------------------------

2. BREAKOUT_ARCHETYPE_MAP.md → 06_market_structure_framework/

建立 breakout 分类：

A. Noise breakout（5-10K）
B. Local structure breakout（20-30K）
C. Session breakout（50K）
D. Exhaustion breakout（100K）

并总结：

- typical behavior
- continuation probability
- overextension tendency
- regime dependency
- mean reversion tendency

--------------------------------------------------

3. FINAL_PROJECT_STATUS.md → 根目录

明确记录：

当前已完成哪些研究：
- BB + 50K突破初步验证
- 4阶段edge validation（已证伪）
- Breakout horizon市场结构研究
- 亚洲盘compression regime验证

哪些方向已证伪：
- BB+50K突破做多（edge为负，追高买入均值回归）
- BB+50K突破做空（WR 36-45%，上影线衰竭）
- Squeeze过滤（不提高胜率）
- 寻找最优lookback horizon（所有horizon WR 45-47%）
- Asian compression硬性入场过滤（live implementation失败）

哪些方向值得研究：
- 均值回归（反向信号——布林带超涨后做空）
- 不同market regime下的conditional interaction
- 多horizon交汇过滤
- Stop-run识别

已归档结论：
- "不存在最优breakout lookback参数"
- "市场不存在简单breakout parameter edge"
- "Breakout horizon改变的是市场结构含义，不是策略edge"

注意：
不要删除原始文件。
不要重新优化 breakout 参数。
不要生成新的策略版本。
