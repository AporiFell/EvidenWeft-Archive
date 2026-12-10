# VR-ENG-001 · T08 全片 D2 换 ROI

研究窗口始于 2026-12-10 14:40 UTC，第 1 轮。中期记录：已定位可重复的全局相邻帧运动计算，候选在独立研究分支。最终判定待两臂完成。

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
