不要直接优化参数。

请研究：
breakout lookback horizon 对市场行为的影响。

目标不是寻找"最佳K数"，
而是理解：

20K、50K、100K breakout
分别代表什么市场结构。

==================================================
研究对象
==================================================

breakout horizon：

- 5 bars
- 10 bars
- 20 bars
- 30 bars
- 50 bars
- 100 bars

统一使用：

- Bollinger Band breakout
- EMA200 filter
- identical execution model

不要改变其他条件。

==================================================
核心研究问题
==================================================

1. 不同horizon的 breakout 本质区别是什么？

研究：

- breakout frequency
- average trend age
- ATR expansion
- distance from EMA200
- wick size
- continuation probability

==================================================
2. 哪些horizon更接近：

A. trend continuation
B. exhaustion breakout
C. stop-run
D. mean reversion setup

==================================================
3. Forward Edge Decay

分别研究：

+1
+3
+5
+10
+20 bars

expectancy。

核心问题：

短周期 breakout 是否比长周期 breakout 更有 continuation？

==================================================
4. Overextension Study

研究不同horizon时：

distance from EMA200 的分布。

核心问题：

50K breakout 是否天然更过度延伸？

==================================================
5. Sequential Breakout Decay

研究：

第1次 breakout
第2次 breakout
第3次 breakout

不同horizon下的表现。

核心问题：

长周期 breakout 是否更容易成为"最后一冲"？

==================================================
6. Session Dependency

研究：

Asian
London
NY

不同horizon breakout 的表现。

==================================================
7. 输出结论

最终不要输出：

"20K最好"。

而是回答：

- 哪类 breakout 更像 continuation？
- 哪类 breakout 更像 exhaustion？
- breakout horizon 与市场行为之间是什么关系？
- 是否存在"太短=noise，太长=exhaustion"的中间区域？
- 哪种 breakout 可以进入下一阶段研究？
- 哪种 breakout 应直接放弃？

==================================================
输出文件
==================================================

1. breakout_horizon_study.md
2. horizon_comparison.csv
3. edge_decay_by_horizon.csv
4. overextension_by_horizon.csv
5. sequential_breakout_decay.csv
6. breakout_behavior_map.md

重要：
不要寻找最优参数。
研究目标是理解市场结构。

⚠️ 必须使用真实数据：C:\Users\86640\mt5_data\ 下的真实MT5 CSV数据。
