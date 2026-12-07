# VisuReach-BM01 第三层错误与失败归因报告 (ERROR_ATTRIBUTION_REPORT)

依据 `BENCHMARK_PROTOCOL.md` 第 3.3 节 8 步核查链，对 Pilot Round 1（20 场）中出现的全部异常中止、答案瑕疵及 **23 次工具调用失败**（另含 1 类内部返回 `"status":"failed"` 的非异常契约缺陷与 1 类工具零发现现象）逐项归因。允许多因并存，不强行单一归因。

---

## 一、8 步归因明细表

### Case E1：`T06_pan_vs_local__A` — 整条观察轨迹异常中止（`incomplete`，无最终回答）
- **8 步链定位**：步骤 1–4 正常（已打开视频并获取 62 帧去重原图，覆盖 0–30s 核心区间）→ **步骤 8 前通信阶段被上游服务端 HTTP `502` 强制中断**（`DeepSeek Messages request failed (502)`）。
- **归因标签**：`runtime_or_provider_interruption`（与视觉插件或模型理解无关；严格遵守第 13 节协议未自动重试，保留为未完成控制槽位）。

### Case E2：`T03_micro_transient__P1` — 右侧底部蓝色滑块运动方向误判（`Refuted`）
- **错误内容**：最终报告第 IV.2 节断言`“底部蓝色滑块：在竖直方向上往复移动”`。对照原片源码 [generate_corpus.py](../tools/generate_corpus.py#L189-L190)，蓝块垂直坐标恒为 `y=[575, 615]`，仅水平坐标 `px = 920 + 210*sin(3.1t)` 往复移动；同期 `A / B / C / P2` 均正确识别为水平/横向往复运动。
- **8 步逐项核查**：
  1. 原片有足够证据？ **是**（`1280×720`, 25fps）。
  2. 算法提供调查入口？ **是**（`video_storyboard` 与 `video_zoom` 可抽样到该滑块）。
  3. Agent 发现入口？ **是**。
  4. Agent 实际请求？ **仅请求了默认 `798×462` 多宫格概览与围绕 S-03 的 2~4 格缩放，未专门针对蓝块轨迹放大/核对上下行列对齐**。
  5. 图片真实交付？ **是**（34 张 PNG 均 SHA-256 核验交付）。
  6. 已交付图片视觉支持度？ **受限**：`P1` 默认将 2–9 格拼接在同一纵向多行画布上，每格 `266×148` 到 `399×222`，上下相邻行中的水平位置变化易与跨行纵向排列产生视觉混淆。
  7. 模型识别正确？ **否**（错将左右位移读为上下往复）。
  8. 最终整合保留？ **否**（直接写入定稿结论）。
- **多因归因标签**：`delivered_image_quality_insufficient`（低分辨率多行拼格空间参照干扰） + `model_visual_recognition_failure`（跨格空间变化方向误读） + `agent_observation_decision_failure`（未对干扰部件复核独立单帧坐标）。
- **隔离诊断价值**：已列为 **Model Isolation Case I1 (`E1 + E2`)** 首选验证对象。

### Case E3：`T08_long_localization__P2` — `phash` 去重外推导致二次告警否定断言过强（`Overclaimed`）
- **错误/越界内容**：最终报告第 二 节断言`“依据这一性质（去重），全片中不存在持续 >= 1.2s 的第二次告警”`，但在第 四 节又写明 `“03:01–04:00 这 59 秒没有逐秒直读帧，仅凭无异常聚类判定，未逐帧确认”`。此外报告明确暴露 `frame_000X.jpg` 磁盘路径被后续调用覆写，无法按路径回溯早先帧。
- **8 步逐项核查**：
  1. 原片有足够证据？ **是**。
  2. 算法行为？ `watch_video` 使用灰度 `phash_distance=6` 将 240s 视频由 80 候选剧烈折叠至 **5 帧**（且未保证任意小目标均触发大 phash 跳变），同时 `watch_data/frames/<video_id>/` 在重复调用时覆写旧 `frame_XXXX.jpg`。
  3. Agent 发现/决策？ Agent 直接信赖了“异常必定不被 phash 吞并”的假设来证明全片阴性，未对 `03:01–04:00` 分段密集取图覆盖。
- **归因标签**：`algorithm_miss`（激进灰度 `phash` 折叠与非不可变帧路径设计） + `agent_observation_decision_failure` + `cross_frame_reasoning_failure`（将特定阈值去重外推为普遍存在性否定证明）。

---

## 二、全量工具调用失败与契约缺陷归因（23 次失败 + 2 项隐性契约问题）

### 2.1 VisuReach (`@local/dsh-video-observer` `c5e5ea8`) — 共 18 次工具报错 + 2 项隐性缺陷

| 问题工具 | 出现场次 / 次数 | 实际报错 / 现象 | 根因定位（已查代码实证） | 归因标签 | 是否列入首轮优化 |
|---|---|---|---|---|---|
| **`video_text_search`** | `T08__B` (1), `T08__C` (2) — **3 次** | `Error: tool "video_text_search" returned invalid output: value is not lossless JSON` | [integration.js:392](<EXTERNAL_PRIVATE_ASSET_EXCLUDED>#L392) 当视频无字幕/音轨返回 `status="unavailable"` 时，`result.items` 为 `undefined`，`unfiltered_items: result.items` 违反 DSH 无损 JSON 校验。 | **`tool_contract_failure`** | **是（P0 契约缺陷）** |
| **`evidence_crop`** | `T04__B` (1), `T06__B` (1) — **2 次** | `T04__B`: 传 `[80,430,1120,300]`（y=730 > 720）时 Python 直接 `ValueError` **未捕获堆栈退出码 1**；`T06__B`: 误传 64 位 sha 串伪造 ID。 | [evidence.py:189-217](<EXTERNAL_PRIVATE_ASSET_EXCLUDED>#L189-L217) 未捕获 `ValueError`，导致 JS 直接抛出冗长 Python Traceback 而非干净的参数越界提示。 | **`tool_contract_failure`** | **是（P0 契约缺陷）** |
| **`observation_record`** | `T06__B` (3), `T08__B` (1) — **4 次** | 混传 `ev-*` 与 `derived-*` 时以 `scope=visual` 被拒；传 `ev-*` 写 `scope=measurement` 被拒，提示含糊未点名哪个 ID 不合。 | [integration.js:416-418](<EXTERNAL_PRIVATE_ASSET_EXCLUDED>#L416-L418) `derived-*` 仅允许 `visual_region`，混用即整单拒绝且未回显违规 ID 及 `vo-*` 需求。 | **`tool_contract_failure`** + **`discovery_or_retrieval_failure`** | **是（P0 契约与提示优化）** |
| **`frame_ocr`** | `T03__B` (2, `isError=false`), `T08__C` | 传 Tesseract 代码 `"eng"` 时 `ocr_windows.ps1` 报 `No matching Windows OCR language is installed` (`status: failed`)；无参跑 Windows OCR 在暗红低对比卡面识别出乱码 `ON 工 TOR （`。 | [evidence.py:139](<EXTERNAL_PRIVATE_ASSET_EXCLUDED>#L139) 未将常见 3 字母码（`"eng"`/`"chi_sim"` 等）映射为 Windows BCP-47 标记（`"en-US"`/`"zh-CN"`）。 | **`tool_contract_failure`** + `delivered_image_quality_insufficient`（依赖侧 OCR 引擎） | **是（P1 语言码兼容修复）** |
| **`amr_scope` / `amr_refine`** | `T08__B` (2), `T08__C` (2) — **4 次** | `amr_scope` 传 `[0, 240000]`（10fps `last_pts=239900`）被拒；`amr_refine(mode="time")` 误传时间列表 `pts:[...]`。 | 对齐边界 `duration*1000` 与 `last_pts` 易错；报错未告知当前视频实际 `[first_pts, last_pts]`。 | **`tool_contract_failure`** + `agent_observation_decision_failure` | **是（P1 报错增强实际范围提示）** |
| **`source_resample`** | `T06__A` (1), `T08__C` (3) — **4 次** | 同时传 `fps` 与 `count`。 | 模型重复传参触发互斥约束（报错可恢复）。 | `agent_observation_decision_failure` | 保留正常互斥拦截 |
| **`evidence_reference`** | `T04__A` (1) — **1 次** | 15 个 ID 批中有 1 个前缀拼错 ID。 | 模型幻觉拼接单条 ID。 | `agent_observation_decision_failure` | 无需改工具 |
| **`requirement_query` / `requirement_expand` (PrediLoom)** | **Condition C 4 场全零使用 (0 / 162)** | 在没有强迫工具名的公平条件下，模型 4 场一次也未主动调用 PrediLoom 接口。 | `ic01_tools.js:84` 工具描述过于抽象（`Optional lookup of all compatible visual observation abilities...`），未在能力发现入口阐明何时能帮助减少盲扫或定位证据权重，且 40 工具并列在扁平列表中导致被常用工具淹没。 | **`discovery_or_retrieval_failure`** | **是（P0 能力说明优化，对照实验核验）** |
| **冷启动长片建索耗时** | `T08__A/B/C` | 240s 视频 `B/C` 仅首次 `video_open` 即耗 `327–338s`（总场耗 `758–893s`），磁盘缓存 ~`767 MB`。 | 全源时钟默认同时跑 SIFT/相位/多维全量特征分析并落盘多路分析图。 | 性能瓶颈 | 列入后续 P2 分析（需独立评估） |

### 2.2 竞争插件 (`P1` & `P2`) 原生缺陷与失败（共 5 次报错，按第 3 节原则不修改竞争插件算法）

- **`P1` (`dsh-video-storyboard` `0.8.3`) — 共 4 次报错**：
  - `video_index`（3 次：`T03__P1`, `T06__P1`, `T08__P1`）：Agent 反复尝试把本地 `.mp4` 路径传给 B 站专用接口 `video_index`，说明 `video_index` 的工具描述未足够前置拦截或被误当作通用建索工具；
  - `video_zoom`（1 次：`T03__P1`）：传字符串 `"from": "15.0"` 类型校验失败；
  - **采样策略固有缺陷**：在 `T03`（默认 9 格）与 `T08`（默认 16 格）初始总览均跳过目标瞬态，依赖强推理模型借助 `cutPoints` 或自主重采兜底。
- **`P2` (`watch-skill` `1.4.3`) — 共 1 次报错 + 3 项已曝光结构缺陷**：
  - `mcp__watch_skill__doctor`（1 次：`T06__P2`）：调用超时 `120s`（试图联网自检/拉取依赖）；
  - **结构缺陷**：`phash` 漏小局部事件/被大运动干扰吸引（`T03`, `T08`）；同一 `<video_id>` 帧目录覆盖旧图导致路径失效（`T03__P2`, `T08__P2` 自述）；512px JPEG 导致小数数字 `006.88s` 被 OCR 误识为 `086.88s`；以及 Windows Python 3.14 线程死锁与隔离目录 `.onnx` 缺失的启动环境障碍。
