你是一个严谨的量化策略研究员。请在现有回测框架中研究一个新的伦敦/外汇突破策略方向：Bollinger Band Breakout + 50-bar High/Low Breakout。

⚠️ 重要：必须使用真实历史数据，不得自己生成合成数据。真实数据在以下目录：
C:\Users\86640\mt5_data\
文件名格式（示例）：
- EURUSD_M15.csv
- EURUSD_M30.csv
- GBPUSD_M15.csv
- XAUUSD_M15.csv
- USDJPY_M15.csv

这些CSV文件列格式：time,open,high,low,close,tick_volume,spread,real_volume
time 是 Unix 时间戳，OHLC 是价格。数据量约 95,000 根K线（约1.27年），足够统计。

核心假说：
当价格收盘价同时突破布林带上轨，并突破过去50根K线最高点时，代表"波动扩张 + 结构突破"同时发生，可能比单纯区间突破或单纯布林带突破更能过滤假突破。做空则相反：收盘价跌破布林带下轨，同时跌破过去50根K线最低点。

请不要直接优化出一个漂亮结果，而是按研究流程验证这个假说是否真实有效。

一、基础信号定义
1. 多头信号：
- close[t] > upper_band[t]
- close[t] > highest_high[t-lookback:t-1]
- 默认 lookback = 50
- 布林带默认 period=20, std=2
- 信号必须基于收盘确认，不能用未来数据。
2. 空头信号：
- close[t] < lower_band[t]
- close[t] < lowest_low[t-lookback:t-1]
3. 严格检查是否存在 lookahead：
- 50K高点不能包含当前K线。
- 布林带只能使用当前及过去数据。
- 入场应在下一根K线开盘，或按框架已有执行模型处理。

二、需要测试的策略版本
请至少测试以下版本：

Version A：裸信号
- close突破布林带 + 50K高低点
- 无其他过滤

Version B：加入 squeeze 过滤
- 信号前 N 根K线内布林带宽度处于过去 M 根K线的低分位
- 测试 percentile = 20%, 30%, 40%
- 测试 squeeze lookback = 50, 100, 200

Version C：加入趋势过滤
- 多头只在 close > EMA200 或 H1/H4趋势向上时做
- 空头只在 close < EMA200 或 H1/H4趋势向下时做
- 分别测试 M15、M30、H1 数据

Version D：加入 London session 过滤
- 只允许 London open 前后窗口交易
- 测试窗口：
1. London open 后 0-2小时
2. London open 后 0-4小时
3. London + NY overlap
- 注意使用正确时区和夏令时处理。

Version E：加入 breakout quality 过滤
- 突破K实体占比 body/range >= 0.5 或 0.6
- 突破距离 upper_band 或 50K high 至少达到 0.1ATR、0.2ATR
- 排除超大K线：signal candle range > 2.5ATR 时不追单

三、出场逻辑
请分别测试：
1. 固定 1R、1.5R、2R、3R 止盈，1R止损
2. 70%仓位在2R止盈，30%仓位用 MA60/MA120 trailing stop
3. 无固定TP，仅用中轨、MA20、MA60 或 ATR trailing stop
4. 时间止损：入场后 N 根K线未达到 0.5R 或 1R 则退出
5. 反向信号退出

四、风控与执行
- 每笔固定风险 1R
- spread、slippage、commission 必须纳入
- 入场价格必须 realistic，不允许用信号K收盘价直接成交，除非框架明确支持 close execution
- 同一品种同方向不能重复开仓
- 信号之间要有 cooldown，例如 5、10、20根K线

五、研究品种与周期
请优先测试：
- EURUSD M15/M30
- GBPUSD M15/M30
- XAUUSD M15/M30
- USDJPY M15/M30
- BTCUSD M15 如数据质量允许

六、评价指标
不要只看 Net R。必须输出：
- trades
- win rate
- net R
- profit factor
- expectancy per trade
- max drawdown R
- average R
- median R
- longest losing streak
- monthly PnL
- yearly PnL
- walk-forward / out-of-sample 表现
- 多空分别表现
- London session 内外分别表现

七、严禁事项
- 严禁用全样本分位数阈值直接定义 live filter。
- 所有 percentile、ATR、布林带宽度阈值必须 rolling 计算。
- 严禁用当前K线参与过去50K高点计算。
- 严禁只汇报最优参数，必须汇报参数稳定性。
- 如果策略只在少数品种或少数年份有效，要明确指出。

八、最终输出
请生成：
1. research_report.md
2. complete_stats.csv
3. parameter_grid_results.csv
4. walk_forward_results.csv
5. monthly_pnl.csv
6. failure_analysis.md

报告中请重点回答：
- "布林带突破 + 50K高点突破"是否比单纯50K突破更好？
- squeeze过滤是否真的提高胜率或PF？
- 趋势过滤是否改善回撤？
- London窗口是否增强该信号？
- 这个策略适合趋势延续，还是容易成为追高假突破？
- 有没有可进入下一轮研究的版本？

我建议先让 Code 跑 Version A、B、C，不要一开始就加太多过滤。这个方向最容易犯的错是"过滤越加越漂亮，但样本越来越少"。真正有价值的是：裸信号已有一点边际优势，然后 squeeze 或趋势过滤只是轻微增强，而不是靠过滤硬筛出来。
