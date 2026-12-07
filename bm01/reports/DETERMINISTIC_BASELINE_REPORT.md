# VisuReach-BM01 第一层确定性基线报告 (DETERMINISTIC_BASELINE_REPORT)

- **执行模式**: 零付费模型调用（`paid_model_requests = 0`），通过 `ctx.llm.prepareCall` / `ctx.llm.stream` fail-closed 拦截确认 `provider_start_intercepted = 1`，`usage = {}`。
- **宿主运行时**: `@deepseek-ai/dsh@0.2.0-rc.2`，Node.js `v24.21.0`（DSH CLI）/ `v24.19.0`，Python `3.14.5`（VisuReach 冻结环境与 `watch-skill` 独立虚拟环境 `<LOCAL_VBM01_RUNTIME>/watch-venv`），FFmpeg/FFprobe `9.0.2-full_build`。
- **账户与可用余额（仅只读查询）**: `status = "credential-stored"`，`wallet_status = "ready"`，`available_cny_approx = CNY 16.73`，`usable = true`。
- **完整机器可读汇总**: `layer1_summary.json`（工作区与 `<LOCAL_VBM01_RUNTIME>/layer1\layer1_summary.json` 同步保存）。

---

## 1. 五条件总览对比表

| 条件 | 插件 / 运行版本 | 第一层状态 | 注册工具数 | 工具 Schema 字节 | 交付图片验证 | 单次探针总墙钟 (s) | 磁盘缓存/索引写入 |
|---|---|---|---:|---:|---:|---:|---|
| **A** | VisuReach (`c5e5ea8`) `time` | `passed` | 7 | 5,026 B | 11 张 `1280×720` PNG | 134.376 s | `cache` 214,971,188 B (~205.0 MiB) / `data` 845,990 B |
| **B** | VisuReach (`c5e5ea8`) + EvidenWeft (`f00a4b3`) | `passed` | 38 | 28,251 B | 12 张 PNG（11 原图 + 1 张 `900×320` 裁切） | 428.910 s | `cache` 767,398,526 B (~731.8 MiB) / `data` 877,849 B |
| **C** | VisuReach + EvidenWeft + PrediLoom (`9e21208`) | `passed` | 40 | 30,014 B | 12 张 PNG（11 原图 + 1 张 `900×320` 裁切） | 440.806 s | `cache` 767,398,527 B (~731.8 MiB) / `data` 877,850 B |
| **P1** | `dsh-video-storyboard` (`0.8.3`, `7fa3d7b`) | `passed` | 8 | 14,508 B | 5 张 `798×462` PNG 宫格图 | 13.264 s | `cache` 0 B / `data` 262,843 B |
| **P2** | `watch-skill` (`1.4.3`, `f1317c8`) via `watch-skill serve` MCP | `passed` | 42* | 26,079 B | 20 张 `512×288` JPEG 帧图 | 65.609 s | `watch_data` 32,115,646 B (~30.6 MiB†) / `data` 223,221 B |

> \* `P2` 共暴露 42 个工具：39 个 `mcp__watch_skill__*` 工具与 3 个 `@deepseek-ai/dsh-mcp-client` 资源工具（`list_mcp_resources`、`list_mcp_resource_templates`、`read_mcp_resource`）。  
> † `P2` 的 `watch_data` 体积中约 31.7 MB 为随包预置到 `<WATCHSKILL_DATA_DIR>/models/ocr` 的 RapidOCR ONNX 权重。

---

## 2. 第 6 节十一项工具能力逐项核验

### 2.1 视频打开与源绑定

- **A / B / C**: `video_open` 对 `M02_micro_transient`（30s, 750 帧, `1280×720`, `time_base=1/1000`）与 `M08_long_monitor`（240s, 2400 帧）均正确绑定 `video_sha256`、`time_base` 与 `source_frames`（`750/750`、`2400/2400`），冷启动报告 `sampling: "all real source PTS"`、`reused_index: false`。`B` 与 `C` 完成 `D1:1792 D2:1389 D3:1792 D5:12 D6:8` 提名构建。
- **P1**: 无独立持久化 `video_open` 状态机；通过 `video_probe`（`41 ms`）只读容器元信息（`1280x720`, `fps=25.00`, `audio="no"`）并以 `video_storyboard(dryRun: true)`（`1,500 ms`）完成首轮切点与预算预演。
- **P2**: `watch_video` 在 `M02` 完成抽取、去重、OCR 与 SQLite/FTS5 索引（`9,182 ms`），返回稳定短 ID `video_id: 11a457bf0d9cef37`。

### 2.2 原始时间定位与精确回查

- **A / B / C**: `delivery_request({pts: [0, 14200, 14400, 14640, 29960]})` 按精确整数 PTS 直接返回对应原帧（`frame_0.png`, `frame_355.png`, `frame_360.png`, `frame_366.png`, `frame_749.png`），耗时 `1,642–2,101 ms`。
- **P1**: 不暴露整数 PTS 随机提取接口；通过 `video_storyboard({from, to, segment})` 与 `video_zoom({from, to})`（支持秒/时间码字符串）重采样区间，默认在 `cell` 中点抓帧并标注 `MM:SS.ss-MM:SS.ss`。
- **P2**: 不暴露精确 PTS 接口；`get_moment(video, timestamp, window)` 在已有/密集重采样帧中按秒检索，`watch_video(source, start, end)` 支持时间段重看。受全局 `max_fps = 2.0` 与向下取整秒标约束，细粒度定位受限于约 `0.5 s` 步长。

### 2.3 实际图像获取、尺寸与编码质量

- **A / B / C**: 所有全帧附件均为**原片原生分辨率 `1280×720` 无损 PNG**（`74,239–102,130 B`），SHA-256 与 DSH `attachments/v1/objects` 落盘字节完全一致。`B / C` `evidence_crop` 输出真实 `900×320` PNG 裁切（`31,860 B`）。
- **P1**: `video_storyboard` 与 `video_zoom` 输出 `798×462`（含编号角标与边缘对齐）拼接 **PNG**（`45,503–73,380 B`）。在 default `budget=360000` 下：`M02` 9 格单格为 `266×148`（"shot" 档），`video_zoom` 4 格单格为 `399×222`（"scene" 档），`M08`（240s）15 格单格最小至 `200×111`；非原片 `1280×720` 全分辨率，需显式传入 `maxFrames: 1` 或调高 `budget` 方可放大单格。
- **P2**: MCP `Image` 块由 `@deepseek-ai/dsh-mcp-client` 真实投影为 DSH `image` 附件，全部为 **`512×288` JPEG**（约 `8,663–12,848 B`）。受 512px 降采样与 JPEG 压缩影响，Layer 1 已观测到 RapidOCR 将小字时间数字 `006.88s`（`M02`）与 `006.68` / `008.60`（`M06`）误读为 `086.88s` / `086.68` / `088.60`；但较大字号徽章 `BADGE S-03` / `E09` / `TANK: 22%` / `48%` OCR 识别正确。

### 2.4 未进入初始目录/摘要帧的可访问性

- **A / B / C**: `source_resample({start: 14.0, end: 15.0, fps: 5})` 直接重解码返回 6 帧原图（`resample_14.000.png` 至 `resample_15.000.png`），与是否进入初始提名目录无关，耗时 `270–352 ms`。
- **P1**:
  - `video_storyboard`（默认 `cutFloor=80`, 实际自适应阈值 `150`）在 `M02_micro_transient` 仅依赖 9 个时间分箱中点（`1.67s, 5.00s, ..., 15.00s, ...`），**初始总览错过 `14.20–14.68s`（480 ms）的徽章翻转**（`cell 5` 取中点 `15.00s` 时徽章已恢复正常）。
  - 但通过合法窄窗调用 `video_zoom({from: 13.5, to: 15.5, maxFrames: 9})`，2 秒窗口被细分为 4 格（`13.50-14.00`, `14.00-14.50`, `14.50-15.00`, `15.00-15.50`），`cell 2` 中点 `14.25s` 命中 `E09` 瞬态（耗时 `1,189 ms`）。说明能力可行，但高度依赖 Agent 是否对未产生切点的静帧长镜主动缩小窗口。
  - 在 `M06_same_endpoints_a`（20s）上，`video_storyboard` 默认生成 4 格均分（`0–5, 5–10, 10–15, 15–20s`），可命中中间过程；但在 `M08`（240s）上准确识别出两条异常卡片切点 `02:42.40` 与 `02:47.10`（15 格全览仅 `2,947 ms`）。
- **P2**:
  - `watch_video` 全片抽取经灰度 `phash_distance<=6` 去重：`M02` 从 30 候选降至 8 帧，`M06` 从 20 候选降至 3 帧（仅留 `00:01, 00:07, 00:09`），`M08`（240s）从 80 候选骤降至 **5 帧**（大量静帧被去重丢弃）。
  - 在 `M02` 中，由于均分网格第 5 帧恰好落在 `014.52s`，`get_moment('00:14', window=4.0)` 成功返回含 `E09` 的 `frame_0005.jpg`；随后 `watch_video(start='00:13', end='00:16')`（`3,058 ms`）保留 `3/3` 候选帧（含 `014.32s`）。
  - 需要注意 `ask_video(..., include_frames=true)` 在该测试查询上返回了 **0 张图片**（仅返回文本估算节省 token，且 `verified: false`）。

### 2.5 局部时间与空间再观察

- **A**: 支持时间局部 `source_resample`；不支持空间裁切。
- **B / C**: 同时支持时间局部（`source_resample`, `change_recheck`, `amr_refine`）与空间局部（`evidence_crop` 对已收原图按 `[x,y,w,h]` 裁切）。`amr_scope` 与 `visual_compare` 均在纯本地通过。
- **P1**: 支持时间局部 `video_zoom`；除 `video_subtitles` 针对底部条带外，不提供通用 `[x,y,w,h]` 空间局部放大工具。
- **P2**: 支持 `get_moment` 与 `watch_video(start, end)` 时间局部回看（`max_fps=2.0` 封顶）；不向 Agent 暴露通用空间 ROI 裁切工具。

### 2.6 计算工具与证据引用可追溯性

- **A / B / C**: 元数据检索（`catalog_search` `4–5 ms`）严格零自动附图；`B / C` 中 `visual_compare`（`c5e5ea8` 修复版）对 `M02` 两帧返回结构化 SIFT/phase/HSV/edge 测量，零 `undefined` 序列化错误，绑定 `source_sha256`、`pts`、`source_frame` 与 `png_sha256`，支持经 `evidence_detail` 追溯。`C` 额外开放 `requirement_query`（成功枚举 `29` 个 `evidence_attr`）与 `requirement_expand`。
- **P1**: 每个宫格同时输出文本时间表与视觉 `cell N` 水印编号，并提供 `coverage` 明确警示未抽帧空窗（例如 `"largest gap 19.0s at 01:59.90–02:18.95 (no frame inside that gap — it does not mean nothing happened there)"`）。
- **P2**: 输出基于秒级的帧路径与 RapidOCR 文本；`get_moment` 返回 `frame_0005.jpg`（`sha256:76ab23b...`），但报告时间戳取整至整秒（`t=00:15`），而 OCR 行内显示源画面时间戳为 `014.52s`，存在约 0.5 秒四舍五入口径差。

### 2.7 缓存一致性

- **A / B / C**: 第二次打开 `M02`（`open_warm_m02`）分别仅耗时 **`428 ms`（A） / `721 ms`（B） / `661 ms`（C）**，均返回 `reused_index: true` 且 `video_sha256` 一致；`A` 与 `B/C` 通过不同 `runtimeKey` 隔离索引。
- **P1**: 热复调 `video_storyboard`（`1,608 ms` vs 冷 `1,896 ms`）返回**完全相同的 `attachmentId` (`sha256:6408545...`)**；切点扫描复用缓存。
- **P2**: `watch_video` 将帧与 SQLite 索引持久化至 `WATCHSKILL_DATA_DIR`，供同一会话后续 `ask_video`（`24–72 ms`）与 `get_moment`（`25 ms`）零重编码复用；对同视频换用 `start`/`end` 窗口则会覆盖生成 Focused 新报告与新局部帧。

### 2.8 异常输入、工具契约与错误恢复

- **A / B / C**: 未打开视频调 `observation_goal`、缺失文件 `video_open`、打开后未设目标调 `delivery_request`（`purposeGate`）、越界 PTS、越界 `evidence_crop`、`visual_compare` 传入相同 `pts`（已校验拒绝）均返回结构化 `isError=true` 且不崩溃。
- **P1**: 缺失文件返回 `isError=true`；非法 `cellId=9999` 返回 `isError=true`；在无音轨视频上调 `video_locate` 返回可读说明文本（`isError=false`，指导先运行 `video_storyboard` 或提供 `transcriptFile`）。
- **P2**: `list_videos` 空库正常；缺失文件返回结构化 `acquire.file_not_found` 错误 JSON；`get_moment` 传入不存在的 `video_id` 返回 `index.video_not_found` 错误 JSON。

### 2.9 工程稳定性与部署观察（关键基线发现）

- **VisuReach 冷索引长视频延迟与内存峰值（重点风险）**:
  - 在 `240s` / `2400` 帧的 `M08_long_monitor` 上，`open_cold` 耗时高达 **`338.159 s`（C）/ `327.290 s`（B）/ `98.255 s`（A）**（即便 30s 的 `M02` 在 `B/C` 冷开也需 `91–94 s`）。
  - 与 `P1`（`2.95 s`）和 `P2`（`13.64 s`）形成显著反差。在第二层 `1200 s` 单会话看门狗与长视频高推理消耗叠加下，冷启动开销与 `767 MB` 磁盘缓存写入是 VisuReach 最突出的工程瓶颈。
- **P2 (`watch-skill 1.4.3`) 原生运行与包装发现（已零算法侵入绕过并记录）**:
  1. **环境代理兼容**: 宿主环境变量 `NO_PROXY=localhost,127.0.0.1,[::1]` 中的 `[::1]` 会触发 `httpx.Client` `InvalidURL` 崩溃（影响 `fastmcp` 与 `fastembed`），需在子进程 `env` 显式收窄为 `localhost,127.0.0.1` 并关闭 `FASTMCP_CHECK_FOR_UPDATES` 与 `HF_HUB_OFFLINE=1`（无外网或 HF 镜像阻塞时自动安全退化为 FTS5 关键词检索）。
  2. **OCR 权重目录隔离**: `watch-skill` 将 RapidOCR `Global.model_root_dir` 指向 `<WATCHSKILL_DATA_DIR>/models/ocr`，忽略虚拟环境随包 `.onnx` 模型；实验协调器需在建立隔离 `watch-data` 时预置随包 3 个 `.onnx` 文件。
  3. **Python 3.14 工作线程 C 扩展导入死锁**: `watch-skill serve` 仅在主线程预热 `fastembed`/`numpy`/`onnxruntime`，未预热 `imagehash`/`scipy.linalg.blas`；首次 `watch_video` 在守护线程延迟导入 `scipy.linalg.blas` 时会在 `create_module` 永久挂起（`faulthandler` 已复现并实测超时 120s）。在不改动 `candidates/watch-skill` 源码的前提下，通过启动参数 `-c "import scipy.linalg.blas, imagehash, cv2, scenedetect, rapidocr; from watch_skill.surfaces.mcp.server import main; main()"` 于主线程预热后彻底解决（`9.18 s` 完成 `M02`）。

---

## 3. 第一轮付费真实 Agent 观察计划（待用户审批）

遵循第 13 节成本控制原则：在**零自动扩跑**前提下，提出第一轮代表性匹配试点（Pilot Round 1），覆盖 4 个最具区分度的留出任务与全部 5 个条件，随后立即生成全套对照、归因与 E1–E3 隔离需求分析。

### 3.1 拟选代表性任务（已从 `TASK_MANIFEST.json` 标记 `round1_pilot: true`）

1. **`T03_micro_transient`**（`M02_micro_transient`, 30s）：检验大尺度右侧干扰下对 `S-03` 480ms 瞬态变化的自主发现与回查能力（对 `A/B/C` vs `P1` 默认切点漏检 vs `P2` 512px OCR 与去重极有区分度）。
2. **`T04_before_after_occlusion`**（`M03_occluded_swap`, 28s）：检验遮挡前/后状态对比与"物体物理同一性/遮挡内过程保留未知"边界。
3. **`T06_pan_vs_local`**（`M05_camera_pan_local`, 30s）：检验全局运镜位移与局部站点状态变化识别、以及入画前/出画后未知保留。
4. **`T08_long_localization`**（`M08_long_monitor`, 240s）：检验长视频持续背景干扰下异常区间定位（对比 VisuReach 索引检索 vs `P1` 切点感知 vs `P2` 激进 `phash` 去重后的回补行为）。

### 3.2 规模与预算估算（基于历史 `<EXTERNAL_HISTORICAL_IC01_V02_EXCLUDED>` 实测费率代理）

- **参考基点**：历史 IC-01 `V02`（含密集调图，约 13s 实拍视频）单条轨迹均价为 **CNY 0.59**（`C=0.4706`, `A=0.5877`, `B=0.7135`，见 `EXECUTION_AND_COST.md`）。
- **计划场次**: `4 任务 × 5 条件 (A, B, C, P1, P2) = 20 条独立观察轨迹`。
- **单轨迹硬熔断**: `240s` 看门狗或可配上限维持 `1200s` + 单次运行时成本预警；分两步执行更稳妥：
  - **方案 1（完整 4 任务 × 5 条件 = 20 场）**：按单场预估 `CNY 0.45–0.75`（`B/C` 略高，`P1/P2` 略低），合计预估 **CNY 9.0 – 14.0**，可完全容纳于当前账户余额 **CNY 16.73** 内（建议总硬预算上限 **CNY 14.50**）。
  - **方案 2（先试跑 2 任务 × 5 条件 = 10 场：`T03_micro_transient` + `T08_long_localization`）**：先以约 **CNY 4.5 – 7.0**（硬上限 **CNY 7.50**）验证五条链路在真模型上的行为差异、长视频冷/热耗时与工具失败形态，立即产出一轮中期归因报告，再决定是否补跑 `T04`/`T06` 及后续 E1–E3 隔离诊断（预留 ~CNY 9.0 余额给第二批与模型隔离实验）。

### 3.3 待用户确认决策点

1. **预算范围选择**：批准 **方案 2（推荐，10 场试点，硬上限 CNY 7.50，留足余量给后续任务与 E1–E3 隔离试验）**，还是直接批准 **方案 1（20 场完整第一轮，硬上限 CNY 14.50）**？
2. **长视频 `M08` 索引缓存策略**：第二层正式跑 `T08_long_localization` 时，VisuReach (`A/B/C`) 是保持**完全冷启动**（每条会话独立承担 ~98–338s `video_open` 索引耗时，真实反映冷启动工程代价），还是允许各插件在测量阶段前做一次受控预索引并用独立字段分别记录冷/热耗时？
