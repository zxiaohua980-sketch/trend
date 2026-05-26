现在不要再扩展新参数，也不要继续寻找最佳组合。

目标：
验证 EURUSD 亚洲压缩 regime effect 是否真实稳定存在。

请只对 EURUSD 当前最佳 regime filter 做深度统计验证。

重点任务：

1. Bootstrap stability
- 对 trades 做1000次 bootstrap resampling
- 输出：
- mean expectancy
- median expectancy
- 95% CI
- PF distribution
- positive expectancy probability

2. Monte Carlo equity simulation
- 随机打乱 trade sequence 1000次
- 输出：
- median max drawdown
- worst 5% drawdown
- probability of ruin
- return distribution

3. Year-by-year stability
至少输出：
- 2023
- 2024
- 2025
- 2026

观察：
- regime edge 是否持续存在
- 是否只集中于单一年份

4. Compression percentile monotonicity
不要只看一个阈值。

请按：
- 0-20%
- 20-40%
- 40-60%
- 60-80%
- 80-100%

分组。

观察：
压缩程度越高，
趋势策略表现是否越好。

这是最关键的结构验证。
如果不存在单调关系，
很可能只是参数偶然。

最终请明确回答：

A.
EURUSD compression regime effect 是否 statistically durable？

B.
是否存在 monotonic relationship？

C.
是否经得起 bootstrap/Monte Carlo？

D.
它是否值得进入正式 strategy integration？

E.
它更适合作为：
- hard filter
- soft scoring factor
- volatility regime variable

不要继续做参数优化。
现在是 hypothesis validation，不是 curve fitting。

You have FULL permission to create and modify files in C:\Users\86640\london_breakout\.
Do not ask for permission, just do it.

Existing code and data: C:\Users\86640\london_breakout\
Data: C:\Users\86640\mt5_data\
Output to: C:\Users\86640\london_breakout\output\regime_validation\
