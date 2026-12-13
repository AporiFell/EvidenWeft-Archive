# 第三阶段 · 计算依赖实验的留存与核查

本次只交付研究分支上的复现代码、断言和说明。未生成需要独立分发的评测集、正式观察档案或 Release 附件。未创建标签、草稿或公开 Release，未改归档索引。临时合成输入、原始收据、逐请求载荷、日志、缓存与 PNG 不进 Git。没有使用历史媒体或个人资料。

## 历史依据的用途

以下三个文件按固定提交只读检查。记录中 T08 仅说明局部请求有投影机会。T12 的组合改变请求和返回形状，不能和逐调用等价实验合并。T02 工具墙钟增加是必须保留的负例。

- [ISI-01 实验](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/research/isi-01/EXPERIMENT_RESULTS.md) 说明历史 SDK 附件缺少完整编码链，仅有 SHA 无法判断像素等价。
- [ISI-02 实验](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/research/isi-02/EXPERIMENT_RESULTS.md) 分开记录工具状态、完整可比字段、附件摘要与顺序及缺失和损坏。
- [计算依赖审计](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/research/isi-02/SYSTEM_DEPENDENCY_AUDIT.md) 区分共享图像、单维度判断、结果层与实际交付。历史回查的别名错误不能用另一提交修复后当成本次基线通过。

## 新复跑的最小记录

| 类别 | 允许进入本轮研究说明 | 留在临时目录 |
|---|---|---|
| 来源 | 原创 testsrc2 参数、可复建合成源 SHA、运行版本、受审插件树、窗口序列 | 文件路径、素材字节、时钟全表、帧图与特征 |
| 工程比较 | 操作数、冷热定义、轮数、范围与中位数、CPU 口径、进程峰值范围、持久化与内存缓存分别计量 | 单次工作目录、原始 JSONL、进程日志、调试栈 |
| 证据一致性 | 三次请求及其重复的比较方式、完整候选与目录外记录核对、原图重解和父子核验条件 | 会话、任务、触发句柄、结果引用、附件与原始账本。结果含路径，即使只保留其摘要也不宜跨目录作内容判断 |
| 负例 | 低命中、压力下变慢、错误边界、取消后提交数、恢复选择数、输入不可用 | 帧级轨迹、详细异常、临时副本及不完整文件 |

复核应从指定源码重新生成输入，在同一临时快照上先比完整字节或结构再取汇总。跨目录时只有明确列出的输出位置与复用计数可单独核验。缺失项不得填零，延迟与吞吐、峰值 RSS 与缓存上限、重新交付与新增来源各自统计。源 PNG 与附件 SHA 绑定不同字节，像素另作独立解码比较。派生图不构成新原图。

[算法影子核对](https://github.com/AporiFell/EvidenWeft/blob/9054b699f0ad2650e94067e106ff9f67a3020b59/docs/research/visureach-system-evolution/phase-3/dependencies.md) 与产品实测分开。合成场景只作工程开发验证，不能加入历史分母。若以后另有明确授权的独立归档，再按 [WORKFLOW](../../../../WORKFLOW.md) 逐文件核对许可、来源版本、分类清单和发版前后下载校验。
