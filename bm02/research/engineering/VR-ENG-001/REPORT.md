# VR-ENG-001 · T08 全片 D2 换 ROI

研究窗口始于 2026-12-10 14:40 UTC，第 1 轮。2026-12-10 15:01 UTC 按用户指令暂停。运行与队列已停止，未作最终评级。

## 冻结来源和已有工作

BM02 Preview 覆盖 63 次正式运行。其 Pareto 行给出 T08 C 的 R2/R3 工具时间并集 42.095 / 103.766 秒，模型等待 110.466 / 142.654 秒。公开调用序号和参数可以重放，正式收据没有这里所需的逐调用内部跨度。以上历史数字只用于标识输入。 [Preview 与 Pareto](https://github.com/AporiFell/EvidenWeft-Archive/tree/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark) · [九场正式收据与运行前锁](https://github.com/AporiFell/EvidenWeft-Archive/tree/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/07)

锁定 VisuReach 6466eebe、EvidenWeft 323df669、PrediLoom 9e212088。BM02-07 实验锁与 CP04 集成锁的三仓 SHA 一致。素材是原始公开 M08，SHA-256 为 02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799。Linux 从对应源码运行，数值依赖匹配，Python、Node、FFmpeg 与 Windows 锁不同。输入、软件及散列见 [provenance.json](provenance.json)。[CP04 锁与 Windows 验收](https://github.com/AporiFell/EvidenWeft-Archive/tree/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration)

SO-02 已测 ROI→ROI 重用栅格与配准。ISI-01 已通过静态 MCP 重放 BM01 旧 T08；ISI-02 已实现按需 zlib 全局窗口特征、跨维度复用、延迟触发器 PNG 与 ROI 语义回归。CP04 在 Windows SDK 对照中保留 316 个附件和 303 条原图记录。这些对应旧 BM01 轨迹。本轮的缺口是 BM02-07 先全局 D2、再守护 ROI D2 的同一运动特征是否跨两个缓存复用。基线的全局 nominate/charts 与 ROI 路径均对相同原片、时钟、分辨率和 30 秒窗内相邻灰度帧调用同一个 pair_metrics、同一组默认参数。八窗输出有磁盘级交叉检验。 [SO-02 测试](https://github.com/AporiFell/EvidenWeft/blob/323df669bb806984e18c25b3a75756504d646491/tests/test_so02_spatial_demand.py) · [ISI-01](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/research/isi-01/EXPERIMENT_RESULTS.md) · [ISI-02](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/research/isi-02/EXPERIMENT_RESULTS.md)

## 测量语义与重放

每次重放新建应用缓存、新启一个 Node MCP 产品进程，调用 initialize、tools/list，再依序发送原始工具调用；文件系统页缓存保持自然状态。采用冻结 C 配置的全源索引、scope、frameLimit=0、5 fps、purposeGate、zlib、惰性触发器栅格及未知轴。产品 MCP 强制静态注册，未运行 Windows DSH 的动态注册、模型循环或计费通路。离线驱动程序指定历史调用序列，仅作为测量客户端。无模型请求、无观察评分。

R2 的 31→36 是全局 D2→局部 D2。R3 的 30、35、37、42、59、61、75 也保留在历史位置，其中 30/37 是目录调用，不能把它们记入 35/42 的内部时间。历史 R2 两个裁图的原因和面板标签给出唯一 PTS，将旧会话 ID 换成本次已交付的同 PTS 证据。R3 两个裁图缺少父帧 PTS，保留真实恢复错误；独立正向裁图控制使用已经交付的原图。记录每个返回附件的 SHA、每个原生 PNG 的帧序和 SHA 与响应中的 PTS。探测新增的对照均置于历史序列之后。

对照以每轮第一条带 ROI 的查询为模板：精确复查（保留中间交付历史）、仅变 ROI、仅变维度至 D4。无剖析模式额外在仅变 ROI 后立即精确复查。工具墙钟是串行 MCP 请求至 JSON 响应解析完毕，含实现、图像读取与传输；不计根进程初始化、离线哈希和工具间隔。离线全路径分母为整条历史序列工具墙钟之和，排除追加控制。CPU 是 Linux /proc 树的活进程与已等待子进程 ticks 差；RSS 是约 50 ms 采样的进程树 RSS 总和，可能漏短峰、重复共享页。cProfile 只测 demand_compute Python 桥，阶段为含子调用时间，嵌套项不能相加。raster_emitted_by_decoder 统计输出分析栅格，不等价于编解码器内部读取的压缩帧。无剖析模式另行核验原生 RGB 像素。

从干净 Linux 目录串行重放，传入本目录的绝对路径。需要 git、Python ≥3.12、Node、FFmpeg 和 ffprobe。

```bash
bash "$STUDY/reproduce.sh" "$STUDY" 2 baseline first
bash "$STUDY/reproduce.sh" "$STUDY" 2 candidate first
bash "$STUDY/reproduce.sh" "$STUDY" 3 baseline first
bash "$STUDY/reproduce.sh" "$STUDY" 3 candidate first
# 替换 first 为 second 重复，或使用独立的无剖析测量
bash "$STUDY/reproduce.sh" "$STUDY" 2 baseline check unprofiled
python3 "$STUDY/summarize.py"
```

## 定位与单项改动

在 2 次独立应用冷启动中，R2 首个全局 D2 输出 2,400 张分析栅格；切换至首个 ROI 的 8 个支撑窗口，读取已有栅格，解码器新增输出均为 0。R3 首个全局 D2 的工作发生在第 30 号目录请求，第 35 号查询已经命中。两轮的首个守护 ROI 都重新计算了 2,392 对全帧配准，即 2,400 帧减去 8 个独立窗口的首帧。基线现场比较，8 份带校验和的 motion 窗文件与 8 份 ROI 注册文件解析后所有字段、所有帧对一致。R3 再换 ROI 的 59、61 号本来就各有 2,392 次配准命中；新增 ROI 确实需要重新计算局部变化及排序。

候选使守护 ROI 可按现有窗口键读取全局 motion，原有 ROI 缓存在全局特征缺失或校验失败时继续处理请求。读取沿用源/运行时缓存、分析尺寸和实际支撑时钟；不跨视频、窗口或不同输入尺寸复用。未生成全局 motion 的素材也能直接执行 ROI 请求。候选没有更改 ROI 护栏、提名阈值、排序、查询路由、交付、工具可见性或停止策略。全帧质量计算仍为每次新 ROI 2,400 次，栅格读取仍要发生。代码变更只在 [EvidenWeft 候选](https://github.com/AporiFell/EvidenWeft/commit/87f41cc242458f422821e18de9f971d0205e07cc)。

| 两次带剖析测量，秒 | R2 基线 | R2 候选 | R3 基线 | R3 候选 |
|---|---:|---:|---:|---:|
| 首个 ROI 查询 | 11.25–13.06 | 5.49–5.71 | 10.63–13.03 | 5.09–6.22 |
| 其中重复 pair_metrics | 6.00–6.71 | 0 | 5.61–6.82 | 0 |
| 完整历史调用序列工具墙钟 | 49.80–56.12 | 46.70–51.42 | 104.89–107.69 | 103.88–106.98 |
| 历史序列进程树 CPU 秒 | 60.65–67.51 | 57.84–62.82 | 112.66–115.78 | 111.60–114.73 |
| 历史序列采样峰值 RSS，MiB | 648.59–650.18 | 654.47–661.54 | 881.52–918.82 | 879.24–879.46 |

R2 基线的重复计算占该查询的 51.4%–53.3%，占 19 个历史调用的 11.96%–12.05%。R3 分别为 52.4%–52.8%、5.35%–6.33%；分母包含两次未解析裁图的短错误响应。R3 第 37 号全片 D5 目录调用在基线实测 55.41–56.64 秒，在候选实测 59.53–61.78 秒。该调用未走改动逻辑，它的浮动足以影响整段比较。原始每步记录保留 CPU、RSS、栅格/配准计数、阶段调用次数与包含子调用的时长。没有把目录构建、区域排序或原帧交付的时间归给配准。

额外的独立小片来自冻结 SO-02 的竞争与守护边界夹具；预定的补充对照尚未执行，设计涵盖全局优先、ROI 优先、全局特征等长损坏，覆盖 off/json/zlib 的适用组合。可在上述重放工作目录执行：

```bash
.venv/bin/python "$STUDY/fallback_check.py" "$PWD/ew-baseline" "$PWD/visureach/video_observer_offline060"
.venv/bin/python "$STUDY/fallback_check.py" "$PWD/ew-candidate" "$PWD/visureach/video_observer_offline060"
(cd ew-candidate && EVIDENWEFT_VISUREACH_RUNTIME="$PWD/../visureach/video_observer_offline060" ../.venv/bin/python -m unittest discover -s tests -v)
```

## 暂停断点

带剖析的 R2/R3 两臂各两次已完成。无剖析的 R3 两臂已完成，逐调用结果和独立源像素核验保存在 results/u3b.json、results/u3c.json。R2 无剖析候选中断，最后持久化的事件为 31，保存在 diagnostics/u2c-partial.json。R2 无剖析基线、额外小片对照和最终汇总尚未执行。summarize.py 的完整输入尚缺，部分记录不得并入完整轨迹分母。首轮探索 diagnostics/pilot.json 保留了旧会话引用的错误与原始计时，未纳入重复区间。候选算法单元回归 12/12 通过。等待新指令。
