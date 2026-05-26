IMPORTANT CONTEXT:
- Existing OHLC data at: C:\Users\86640\mt5_data\ (EURUSD_M30.csv, USDJPY_M30.csv, GBPUSD_M30.csv etc, H1 also available)
- Data format: columns = time,open,high,low,close,tick_volume,spread,real_volume (time is numeric unix timestamp)
- Broker timezone: UTC+2 (Server time, Asia=00:00-06:59 UTC+2, London=07:00-10:00 UTC+2)
- Start with EURUSD only, add symbols later
- Implement Mode A (Fixed R) first
- Use existing CSV files, do NOT generate synthetic data
- Create output in: C:\Users\86640\london_breakout\output\
- You have FULL permission to create and modify files in C:\Users\86640\london_breakout\
- Do not ask for permission, just do it

你现在在现有 MT5/外汇回测项目中，新增一个独立策略：London Open Asian Range Compression Breakout，不要改动原有策略逻辑，只新增独立模块、独立参数、独立输出。

策略目标：
验证"亚洲盘形成窄幅整理后，伦敦开盘突破更容易产生方向性延续"是否具有统计优势。

一、请先审计项目结构
1. 找到现有 OHLC 数据读取、bar 处理、回测引擎、交易记录、统计输出、walk-forward 或参数优化模块。
2. 不要重构全项目，只复用必要的数据读取和统计工具。
3. 新增文件建议命名：
strategy_london_asian_range_breakout.py
run_london_asian_range_breakout.py
analysis_london_asian_range_breakout.py

二、定义交易时段
请使用 broker time，并把时段参数化，不要写死。
默认参数：
- Asia session: 00:00-06:59 (UTC+2)
- London breakout window: 07:00-10:00 (UTC+2)
- Force exit: 16:00 (UTC+2)
- Timeframe: M15，必要时兼容 M30/H1
- 每个交易日最多 1 笔交易
- 只交易周一至周五，排除数据不足日

三、亚洲盘压缩条件
对每个交易日，计算亚洲盘 high、low、range。
新增以下过滤项，全部参数化：

1. asian_range_pips <= X
2. asian_range / ATR_N <= Y
3. asian_range / rolling_median_asian_range_M <= Z
4. 亚洲盘 bar overlap ratio >= O
5. 亚洲盘方向性效率 abs(close_last - open_first) / range <= E

先实现基础版本：
- range_abs_filter
- range_atr_ratio_filter
- range_median_ratio_filter

后面 overlap 和 efficiency 可作为扩展开关。

四、突破入场逻辑
伦敦窗口内，如果 M15 bar 收盘价突破亚洲盘 high，则做多；如果收盘价跌破亚洲盘 low，则做空。
要求：
1. 必须用收盘确认，不能用 high/low 瞬间刺破。
2. 入场价格用突破 bar close 或下一根 bar open，两种模式参数化。
3. 若同一日先上破后下破，只执行第一个有效信号。
4. 可选过滤：
- breakout candle close location：多头 close 位于本 bar 上部 P%，空头 close 位于本 bar 下部 P%
- breakout distance 不得超过亚洲 range 的 D 倍，避免追极端大阳/大阴
- 突破后不能立即回到亚洲区间内，可做 confirm_n_bars 参数

五、止损止盈
先实现 4 种出场模式，全部参数化：

模式 A：固定 R
- SL 放在亚洲盘另一侧，或 breakout bar opposite side，二选一
- TP = 1.5R / 2R / 3R 参数化

模式 B：70/30 runner
- 70% 仓位在 2R 止盈
- 30% runner 使用 MA trailing stop
- runner 达到 2R 后移动到 breakeven
- MA length 参数化：20/60/120

模式 C：time exit
- 无 TP，只用 SL + force exit

模式 D：hybrid
- 50% at 1.5R 或 2R
- 剩余仓位在 London/NY continuation 中用 MA trailing

六、手续费、点差、滑点
必须加入 execution cost。
参数：
- spread_pips
- slippage_pips
- commission_per_lot 或 commission_per_trade
如果现有项目已有成本模型，优先复用。

七、输出统计
至少输出：
1. total trades
2. win rate
3. net R
4. avg R
5. median R
6. max drawdown R
7. profit factor
8. expectancy
9. monthly PnL in R
10. by weekday
11. by symbol
12. by asia_range_percentile bucket
13. long vs short
14. breakout hour
15. MAE / MFE
16. false breakout rate：入场后 N 根 bar 内重新回到亚洲区间的比例

八、稳健性测试
请做参数网格，不要只跑单一参数。
优先测试：
- asian_range / ATR_N: 0.3, 0.4, 0.5, 0.6
- rolling median ratio: 0.5, 0.7, 0.9
- breakout window end: 09:00, 10:00, 11:00
- TP R: 1.5, 2.0, 3.0
- SL mode: asia_opposite_side, breakout_bar_opposite
- entry mode: close, next_open
- symbols: EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, XAUUSD, BTCUSD

九、关键防错要求
1. 严禁未来函数。
2. 亚洲盘 range 只能使用伦敦开盘前已经完成的 bars。
3. ATR 和 rolling median 只能使用当前交易日前已知数据，不能包含未来日期。
4. 若使用 MA trailing，MA 只能用当前及历史 bar。
5. 日切分必须稳定，避免跨日数据错位。
6. 输出实际使用参数到 actual_params_used_london_breakout.md。
7. 每个交易都记录 signal_time、entry_time、entry_price、SL、TP、exit_time、exit_reason、R_multiple、asian_high、asian_low、asian_range、ATR、range_ratio、breakout_direction。

十、最终交付
请输出：
1. 新增/修改文件清单
2. 回测运行命令
3. 参数说明
4. top 20 参数组合 csv
5. 完整交易明细 csv
6. 月度表现 csv
7. 稳健性总结 md
8. 明确说明是否发现统计优势，而不是只报告最高收益组合

请先实现最小可运行版本，然后再扩展过滤器。任何报错都要修复后再给最终结果。
