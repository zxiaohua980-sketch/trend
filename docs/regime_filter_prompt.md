现在不要再开发独立 breakout 策略。

之前审计已经证明：
"亚洲盘压缩 + 伦敦突破"本身不具备稳定独立 alpha。
edge 主要来自：
- USDCAD 多头趋势暴露
- 少数极端盈利
- 参数偶然性
- 成本敏感
- OOS 崩塌

因此现在转向新的研究方向：

"亚洲盘压缩是否能作为 regime filter，提升已有趋势策略质量"。

目标：
不是预测方向，
而是识别：
"今天是否更容易出现 London directional expansion"。

一、研究框架

不要新建完整交易系统。

而是把：
Asian Compression Regime

作为一个 market state filter，
叠加到已有策略上。

优先测试以下已有策略：

1. MA runner strategy
2. NoTP trend following
3. breakout + trailing
4. double bottom continuation
5. existing EURUSD / GBPUSD / XAUUSD trend systems

不要改变这些策略原有入场逻辑。

只新增：
regime filter。

二、核心问题

请回答：

"当亚洲盘出现 volatility compression 时，
已有趋势策略的表现是否改善？"

重点看：

1. win rate
2. avg R
3. runner extraction
4. large trend frequency
5. tail profitability
6. MAE/MFE
7. false breakout reduction
8. PF improvement
9. drawdown change

三、亚洲压缩定义

不要只用固定 pip。

实现以下 regime features：

1. asian_range_abs
2. asian_range / ADR
3. asian_range / ATR
4. asian_range percentile
5. rolling median ratio
6. overlap ratio
7. realized volatility percentile
8. inside bar density
9. wick compression
10. 亚洲 session directional efficiency

所有参数化。

四、研究模式

不要直接回测单一参数。

而是：
对已有策略，
分别比较：

A.
全部交易（baseline）

vs

B.
仅在亚洲压缩日交易

vs

C.
排除亚洲压缩日交易

核心是比较：
regime conditional performance。

五、关键分析

输出：

1. 是否压缩日更容易出现大R runner
2. 是否压缩日 trend persistence 更强
3. 是否压缩日 stopout 更少
4. 是否压缩日更适合 trailing stop
5. 哪些品种最明显：
- EURUSD
- GBPUSD
- XAUUSD
- USDCAD
- USDJPY
6. 哪些时段最明显：
- London early
- London-NY overlap
7. compression percentile 与趋势延续是否存在单调关系

六、非常重要：避免数据挖掘

必须加入：

1. train/test split
2. rolling walk-forward
3. yearly stability
4. parameter neighborhood robustness
5. cost sensitivity
6. bootstrap / Monte Carlo if available

不要再给"最佳参数"。

重点是：
这个 regime effect 是否稳定存在。

七、特别要求

重点研究：

"压缩是否改善 runner extraction"。

因为理论上：
亚洲压缩 → 波动储能 → 伦敦流动性释放 → 更容易形成长尾趋势

所以：
固定TP未必改善，
但 trailing stop / runner 可能改善。

请重点输出：

1. trend day frequency
2. >3R move frequency
3. >5R move frequency
4. trailing stop expectancy
5. runner survival curves

八、最终输出

请生成：

1. regime_filter_research.md
2. conditional_performance_by_regime.csv
3. runner_analysis.csv
4. yearly_regime_stability.csv
5. compression_percentile_analysis.csv
6. monte_carlo_regime_test.csv（如支持）
7. 明确结论：

A.
亚洲压缩是否具有稳定 regime value？

B.
它适合作为：
- 入场信号
还是
- 市场状态过滤器？

C.
它最适合哪些策略类型？

D.
哪些品种存在真实 conditional edge？

E.
哪些发现可能只是数据挖掘？

请避免"寻找最佳参数"。
重点是：
验证 market regime hypothesis 是否成立。

You have FULL permission to create and modify files in C:\Users\86640\london_breakout\.
Do not ask for permission, just do it.

Existing project location: C:\Users\86640\london_breakout\
Data location: C:\Users\86640\mt5_data\
Output to: C:\Users\86640\london_breakout\output\
