请对 London Asian Range Breakout 做第二轮稳健性审计，不新增复杂过滤器，先验证最佳结果是否真实稳健。

项目位置：C:\Users\86640\london_breakout\
现有策略代码：strategy_london_asian_range_breakout.py
现有回测引擎：run_london_asian_range_breakout.py
现有分析模块：analysis_london_asian_range_breakout.py
现有输出目录：C:\Users\86640\london_breakout\output\
数据位置：C:\Users\86640\mt5_data\

重点任务：

1. 输出 USDCAD 最佳组合的逐年表现、逐月表现、long/short 分解、weekday 分解、breakout hour 分解。
2. 检查 +10.77R 是否由少数几笔大盈利贡献。输出：
- top 5 winning trades
- worst 5 losing trades
- 去掉最大1笔、最大3笔盈利后的 net R
- median R
- R 分布分位数
3. 做时间切片稳定性：
- 前50%数据 vs 后50%数据
- 训练期/验证期 70/30
- 每年单独统计
4. 做参数邻域稳定性：
- USDCAD 30pip 附近：25/30/35/40pip
- London end：09:00/10:00/11:00
- TP：1.5R/2R/2.5R/3R
- 要看邻近参数是否也正收益，不能只看孤岛最优。
5. 做执行成本敏感性：
- spread/slippage 当前值
- 成本 +0.2 pip
- 成本 +0.5 pip
- 成本 +1.0 pip
6. 做假突破定义复核：
- 入场后 1/2/3/4 根K线内回到亚洲盘区间，分别统计 false breakout rate。
7. 检查无未来函数：
- 亚洲盘 high/low 只能使用 07:00 前完成K线
- rolling median/ATR 不能包含当日伦敦后的数据
- entry close 模式不得用突破K线收盘价以外的未来信息
8. 输出审计报告：
london_breakout_usdcad_audit.md
usdcad_best_trades.csv
usdcad_yearly_stats.csv
usdcad_param_neighborhood.csv
usdcad_cost_sensitivity.csv
usdcad_false_breakout.csv

最后请明确回答：
A. 这个 edge 是否来自少数极端交易？
B. 是否存在参数孤岛？
C. 是否经得起成本上调？
D. 是否值得进入第三轮开发？

You have FULL permission to create and modify files in C:\Users\86640\london_breakout\.
Do not ask for permission, just do it.
