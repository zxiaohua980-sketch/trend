你是一个机构级量化研究员。当前已有一个初步验证通过的 breakout 策略：

核心信号：
- close > Bollinger Upper Band
- close > previous 50-bar high
- EMA200 trend filter 有效
- 裸信号 WR≈60%、PF≈1.9
- EMA200过滤后 PF≈2.0
- Walk-forward 已通过

现在不要继续参数优化。

进入"edge validation / production research phase"。

目标不是把回测做漂亮，而是回答：

这个 edge 到底来自哪里？
什么情况下会失效？
是否能 survive live trading？

==================================================
阶段1：Edge Decay Analysis（最高优先级）
==================================================

研究 breakout 后 alpha 如何衰减。

请分析：

1. Forward Return Curve
统计：
- +1 bar
- +2 bars
- +3 bars
- +5 bars
- +10 bars
- +20 bars
- +50 bars

forward expectancy。

输出：
- mean return
- median return
- expectancy in R
- win probability

要求：
- long / short 分开
- 不同品种分开
- M15 / M30 分开

核心问题：
edge 是否集中在前几根K？
是否属于 short-term momentum？

--------------------------------------------------

2. MFE / MAE 分布
统计：

- Maximum Favorable Excursion
- Maximum Adverse Excursion

分析：
- 盈利单 typical MFE
- 亏损单 typical MAE
- 是否存在：
 "先浮亏后盈利"
 或
 "立即延续"

输出：
- MFE histogram
- MAE histogram
- MFE vs final outcome
- MAE vs final outcome

核心问题：
最佳止损结构是什么？
是否适合 tight stop？

--------------------------------------------------

3. Holding Time Distribution
统计：

- 持仓1 bar
- 2~3 bars
- 4~5 bars
- 6~10 bars
- 11~20 bars
- >20 bars

分别贡献多少 Net R。

核心问题：
edge 是否主要来自短期 impulsive move？

==================================================
阶段2：Failure Pattern Analysis
==================================================

不要研究赚钱交易。

重点研究失败交易。

目标：
识别"假突破 archetype"。

--------------------------------------------------

1. Wick Analysis
研究 breakout candle：

- upper wick %
- lower wick %
- body/range
- close location value

比较：
- 盈利单 vs 亏损单

核心问题：
长上影是否意味着 exhaustion breakout？

--------------------------------------------------

2. Overextension Analysis
研究：

breakout时距离 EMA200：

- 0~0.5 ATR
- 0.5~1 ATR
- 1~2 ATR
- >2 ATR

比较不同距离的：
- WR
- PF
- expectancy

核心问题：
是否存在"离均线太远的情绪高潮突破"？

--------------------------------------------------

3. ATR Regime Analysis
按 ATR percentile 分层：

- low vol
- normal vol
- high vol
- extreme vol

分析策略表现。

核心问题：
edge 来自正常波动扩张，
还是 extreme volatility？

--------------------------------------------------

4. Sequential Breakout Analysis
研究：

连续第N次 breakout：

- 第1次
- 第2次
- 第3次
- 第4次+

比较表现。

核心问题：
后期 breakout 是否容易 exhaustion？

--------------------------------------------------

5. Session Analysis
研究：

- Asian
- London
- NY
- overlap

分别表现。

核心问题：
哪个 session 才是真正 alpha 来源？

==================================================
阶段3：Monte Carlo & Robustness
==================================================

目标：
验证该策略是否真实可交易。

--------------------------------------------------

1. Monte Carlo Simulation
执行：

- random reshuffle
- bootstrap resampling
- randomized sequence

至少1000次。

输出：
- median equity curve
- worst 5% DD
- worst losing streak
- risk of ruin

--------------------------------------------------

2. Parameter Stability
不要寻找最优参数。

请测试：

BB period:
- 10
- 20
- 30

BB std:
- 1.5
- 2.0
- 2.5

breakout lookback:
- 20
- 50
- 100

EMA:
- 100
- 200
- 300

输出 heatmap。

核心问题：
edge 是否稳定存在？
还是只有单一点有效？

--------------------------------------------------

3. Cross-Asset Robustness
测试：

FX：
- EURUSD
- GBPUSD
- USDJPY

Metals：
- XAUUSD

Crypto：
- BTCUSD

如果数据允许：
- indices
- oil

核心问题：
是否属于普适行为学 edge？

==================================================
阶段4：Production Readiness
==================================================

--------------------------------------------------

1. Execution Audit
检查：

- signal bar close execution
- next bar open execution
- slippage sensitivity
- spread widening sensitivity

输出：
- realistic expectancy
- execution drift

--------------------------------------------------

2. Live Simulation
模拟：

- delayed entry
- missed trade
- partial fill

观察策略鲁棒性。

==================================================
输出文件
==================================================

请生成：

1. edge_decay_report.md
2. failure_pattern_analysis.md
3. monte_carlo_results.csv
4. parameter_stability_heatmap.csv
5. mfe_mae_analysis.csv
6. holding_time_distribution.csv
7. session_analysis.csv
8. production_readiness_report.md
9. final_research_conclusion.md

==================================================
最终必须回答的问题
==================================================

1. 这个策略真正的 edge 来源是什么？
2. 属于：
 - volatility expansion
 - trend continuation
 - stop-run
 - behavioral momentum
 哪一种？
3. alpha 生命周期有多长？
4. 最大死亡场景是什么？
5. 哪类 breakout 最危险？
6. 是否适合实盘？
7. 推荐：
 - discard
 - continue research
 - paper trading
 - micro live
 哪一个阶段？
8. 这个策略最像：
 - Donchian breakout
 - trend following
 - momentum ignition
 - volatility expansion
 哪类 archetype？
9. 是否存在明显过拟合迹象？
10. 是否值得纳入 portfolio layer？

注意：
不要为了漂亮结果做优化。
研究重点是"理解 edge"，不是"制造高PF"。

⚠️ 必须使用真实数据：
C:\Users\86640\mt5_data\ 目录下的真实 MT5 历史 CSV 数据。
文件格式：time,open,high,low,close,tick_volume,spread,real_volume
不要生成合成数据。
