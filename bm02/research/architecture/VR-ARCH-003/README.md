# VR-ARCH-003

[研究报告](REPORT.md) · [证据和解码规划](DECODE_PLANNING.md) · [来源锁](EXPERIMENT_LOCK.json) · [失败与反例](FAILURE_ANALYSIS.md) · [统计](PERFORMANCE_BREAKDOWN.json)

## 核验

本目录中的汇总可离线复算。需全量 Archive Git 历史用于逐文件审计。进入本目录后执行

```bash
python3 -B verify.py .
python3 -B audit.py
```

verify 检查规范索引与工具调用、原始分析 RGB 哈希、时钟、支持、故障断言和交付，重新生成三份主要汇总并比较字节。audit 核对已审阅 Git 文件和五类可重建文本包。两个脚本用途分开，归档核验无法替代从原始公开视频重新解码。

## 重跑

使用 Linux、Python 3.12、Node 和 FFmpeg，版本与 CPU 限额见来源锁。所需仓库、固定版本、公开工程素材均由脚本准备。在新的空目录里，设 ARCHIVE 指向已检出的本研究 Archive 仓库，运行

```bash
bash "$ARCHIVE/bm02/research/architecture/VR-ARCH-003/reproduce.sh"
```

脚本调用此前固定的工程 setup 和 VFR 生成器，不复跑旧基准。新片使用本目录 fixture.py，严格比对编码文件 SHA。跨工具链若无法生成同 SHA 文件，停止复现并登记环境差异。需有拉取研究分支的权限、足够的临时文件空间和串行实验时间。结果写到当前目录的 published。脚本保留初版定位误拒、修正重跑和不同策略的独立记录。时间、RSS、超读尾长和压缩字节可浮动。校准复测不会自动改写冻结系数。

## 文件

* DESIGN、ENGINEERING_PREFLIGHT、P2 和 STRESS 分别为初始设计、预算、校准后选择器和追加压力控制。EXPERIMENT_LOCK 保存来源、版本树与新片生成参数，RESEARCH_STATE 指向交付入口。
* raw 下每个 JSON 是一条轨迹，名称依次为素材或场景、实验臂、轮次。preflight 为首版诊断，profile 为前置剖析。reference 只有原时钟、关键帧、帧型、RGB 哈希和生成成本。types 展开为逐帧数组，verify 在核对二进制见证前恢复编码时的字符串。没有原片、帧图或可回放用户内容。
* run.py 经真实 MCP 入口回放。hooks/sitecustomize.py 仅作为统一测量和故障注入探针。collect.py 在实验机核对完整目录和查询并导出摘要。DECODE_TRACE.jsonl 每工具一行，requested 是新增执行请求的读取地址，并非 Agent 输出范围；missing 是扣除缓存后所需新像素。sessions 为解码后原 PTS 与实际处理帧。DECODE_PARITY 是与同轨迹 B 的核验清单。PERFORMANCE_BREAKDOWN 是逐次轨迹及关键轨迹分字段中位数。
* PLAIN 为移除站点钩子和逐帧日志的附加独立重放，仍用相同 MCP 工具计时和树 RSS 监测。INITIALIZATION 为进程启动与零/一输出对照，DELIVERY 为独立原图直取，CROSSOVER 为两目标成本试验。时间字段后缀 ns 为纳秒，wall 与 cpu 为秒，peak 与 rss 为字节。
* 报告及归档只在指定研究分支交付。代码与文档的逐文件来源见 reviewed.json，包摘要见 archive-index.json。
