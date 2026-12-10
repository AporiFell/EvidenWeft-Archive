# BM02 · 完整视觉观察产品重复实验

BM02 的长期目标是「每类视频 × 八类观察需求 × 三个完整产品 × 三轮独立重复实验」。
本目录按批次归档；每个批次是独立研究单元，有自己冻结的协议、版本锁与运行索引，
批次之间不共享结果、不合并统计。

| 批次 | 素材 | 时长 | 来源 | 任务 | 正式场次 | 状态 |
|---|---|---:|---|---|---:|---|
| [01](01/) | `M01_static_board` | 24 s | 合成 | T01, T02, T12 | 27 | 完成 |
| [01 统计修正](01-audit/) | — | — | — | — | 0（只读审计） | 完成 |
| [02](02/) | `M02_micro_transient` | 30 s | 合成 | T03 | 9 | 完成 |
| [07](07/) | `M08_long_monitor` | 240 s | 合成 | T08 | 9 | 完成 |
| [08](08/) | `M09_real_bottle_flip` | 6.91 s | **公开真实拍摄** | T09, T11 | 18 | 完成 |

**累计：63 场正式运行**，2 次无效尝试，65 次全部尝试。
已覆盖 **4 段素材**、**7 个冻结任务**，时长跨度 **6.91–240.0 秒**。

## 四个批次的分工

- **BM02-01**（静态看板）：三个产品理解都饱和，批次主要区分速度、费用与资源。
- **BM02-02**（瞬态事件）：恢复冻结四项事实后，`P1/R3` 的 F03.2 因结束边界错误未获支持；
  P2 三场的 F03.3 因采样不足未获支持。
- **BM02-07**（长视频）：陈述层面九场全部正确；差异只在 F08.3 全片否定——
  C 与 P1 依靠全片测量支持，P2 的采样间隔 25–50 s 无法排除同为 4.6 s 的第二次事件。
- **BM02-08**（真实短视频）：T09 九场全部 3/3；T11 六场 3/3，三场例外全在 P2——
  R1 在 1.40–1.70 s 释放窗口内没有任何交付帧，R2 在该窗口只有 1 帧，
  R3 有帧但把 3.4–3.95 s 说成瓶体倒立，而标签朝向测量显示其一直是直立。

## 观察需求覆盖

已覆盖：competing_hypotheses、distractor_rejection、localization、long_video_localization、occlusion_unobservable、open_observation、process_tracing、real_video、reverse_localization、same_video_multi_goal、static_information、transient_micro_change。

尚未覆盖：关系演化、独立排除验证、运镜变化。

## 统计口径

BM02-01 首版发布后做过一次系统性统计修正，见
[01-audit/BM02_01_STATISTICAL_AUDIT.md](01-audit/BM02_01_STATISTICAL_AUDIT.md)。要点：

1. **时间用区间并集**，不用累加求和。
2. **Z 前沿同时要求反驳与越界断言双零**。
3. **逐任务前沿为主**，跨任务合并前沿仅作辅助。
4. **图片统计分开四个口径**：附件数、唯一附件、原始帧附件、拼图内嵌帧数。
5. **一张窗口内图像只证明该事件存在视觉覆盖**，不自动证明其他事实均有充分证据。
6. **规则初评与待仲裁状态显式标注**，不伪造双评。
7. **CZ-tool0 是独立可靠性诊断**，不替换 CZ，不用于否定竞争产品在原始前沿中的优势。

## 阶段性 Benchmark 入口

见 [benchmark/](benchmark/)：[BENCHMARK.md](benchmark/BENCHMARK.md)（英文公开展示版）、
[BENCHMARK_OVERVIEW.md](benchmark/BENCHMARK_OVERVIEW.md)、
[BENCHMARK_COVERAGE_MATRIX.json](benchmark/BENCHMARK_COVERAGE_MATRIX.json)、
[BENCHMARK_AGGREGATE_RESULTS.json](benchmark/BENCHMARK_AGGREGATE_RESULTS.json)、
[BENCHMARK_LIMITATIONS.md](benchmark/BENCHMARK_LIMITATIONS.md)、
[PARETO_DIAGNOSTICS.json](benchmark/PARETO_DIAGNOSTICS.json)。

## 模型与费用

四个批次观察路由完全相同：`deepseek-account / deepseek-flash`，
`reasoningEffort=max`，`maxTokens=32768`，因此不是独立模型批次。
代理费用合计 **CNY 22.888254**。实际支付费用 **unknown**（未获取服务方账单）。
