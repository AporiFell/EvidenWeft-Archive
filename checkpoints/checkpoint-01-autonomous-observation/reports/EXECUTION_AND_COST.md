# VisuReach-BM01 执行进度与费用台账 (EXECUTION_AND_COST)

## 历史 IC-01 实测参考（不重复计费，不重新运行）

- 候选 `IC01-WIN-D-JSONFIX-R1`（`V02 siphon-sequence`，C/A/B 三臂）已于 2026-12-05 完成，自然完成 3/3，合计峰值费率折算 proxy **CNY 1.7718**（USD 0.2362，3,578,671 tokens，202 原图 + 20 裁图）。详情见 `<ic01-archive-ref>/EXECUTION_AND_COST.md`。

## VisuReach-BM01 当前费用统计

- 第一层（确定性工具验收、插件安装、任务封存）：**CNY 0.0000**（0 次付费模型请求）
- 第二层真实 Agent 观察已执行场次：**20**
- 第二层累计峰值代理费用（7.50 CNY/USD）：**CNY 8.6767**

| Run ID | Task | Cond | Input | CacheRead | Output | Total Tokens | Proxy CNY | Stop |
|---|---|---|---:|---:|---:|---:|---:|---|
| `T03_micro_transient__A` | `T03_micro_transient` | `A` | 84,350 | 707,328 | 28,144 | 819,822 | 0.4749 | `{'kind': 'completed'}` |
| `T03_micro_transient__B` | `T03_micro_transient` | `B` | 86,755 | 1,190,144 | 38,727 | 1,315,626 | 0.5973 | `{'kind': 'completed'}` |
| `T03_micro_transient__C` | `T03_micro_transient` | `C` | 73,926 | 1,207,808 | 28,004 | 1,309,738 | 0.4727 | `{'kind': 'completed'}` |
| `T03_micro_transient__P1` | `T03_micro_transient` | `P1` | 38,937 | 325,376 | 21,713 | 386,026 | 0.2977 | `{'kind': 'completed'}` |
| `T03_micro_transient__P2` | `T03_micro_transient` | `P2` | 47,048 | 388,096 | 17,910 | 453,054 | 0.2845 | `{'kind': 'completed'}` |
| `T04_before_after_occlusion__A` | `T04_before_after_occlusion` | `A` | 75,004 | 595,712 | 20,265 | 690,981 | 0.3780 | `{'kind': 'completed'}` |
| `T04_before_after_occlusion__B` | `T04_before_after_occlusion` | `B` | 75,299 | 900,352 | 49,925 | 1,025,576 | 0.6593 | `{'kind': 'completed'}` |
| `T04_before_after_occlusion__C` | `T04_before_after_occlusion` | `C` | 66,995 | 671,232 | 30,938 | 769,165 | 0.4594 | `{'kind': 'completed'}` |
| `T04_before_after_occlusion__P1` | `T04_before_after_occlusion` | `P1` | 25,088 | 127,488 | 36,777 | 189,353 | 0.3932 | `{'kind': 'completed'}` |
| `T04_before_after_occlusion__P2` | `T04_before_after_occlusion` | `P2` | 25,703 | 182,528 | 25,938 | 234,169 | 0.2995 | `{'kind': 'completed'}` |
| `T06_pan_vs_local__A` | `T06_pan_vs_local` | `A` | 50,528 | 184,704 | 10,832 | 246,064 | 0.2195 | `{'kind': 'error', 'error': {'message': 'DeepSeek Messages request failed (502)', 'code': 'SERVER', 'status': 502}}` |
| `T06_pan_vs_local__B` | `T06_pan_vs_local` | `B` | 96,059 | 1,332,864 | 52,497 | 1,481,420 | 0.7486 | `{'kind': 'completed'}` |
| `T06_pan_vs_local__C` | `T06_pan_vs_local` | `C` | 77,385 | 446,208 | 36,793 | 560,386 | 0.5253 | `{'kind': 'completed'}` |
| `T06_pan_vs_local__P1` | `T06_pan_vs_local` | `P1` | 41,589 | 402,688 | 47,217 | 491,494 | 0.5366 | `{'kind': 'completed'}` |
| `T06_pan_vs_local__P2` | `T06_pan_vs_local` | `P2` | 27,945 | 272,640 | 27,215 | 327,800 | 0.3201 | `{'kind': 'completed'}` |
| `T08_long_localization__A` | `T08_long_localization` | `A` | 99,900 | 1,020,032 | 26,315 | 1,146,247 | 0.5075 | `{'kind': 'completed'}` |
| `T08_long_localization__B` | `T08_long_localization` | `B` | 86,450 | 2,024,320 | 45,532 | 2,156,302 | 0.6954 | `{'kind': 'completed'}` |
| `T08_long_localization__C` | `T08_long_localization` | `C` | 83,779 | 1,193,216 | 20,388 | 1,297,383 | 0.4257 | `{'kind': 'completed'}` |
| `T08_long_localization__P1` | `T08_long_localization` | `P1` | 23,351 | 168,576 | 15,173 | 207,100 | 0.1967 | `{'kind': 'completed'}` |
| `T08_long_localization__P2` | `T08_long_localization` | `P2` | 23,194 | 222,080 | 13,638 | 258,912 | 0.1849 | `{'kind': 'completed'}` |
