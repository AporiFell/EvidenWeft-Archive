# SO-01 · 竞争工具非纯视觉执行审计与纯视觉隔离规范 (`BENCHMARK_ISOLATION_REPORT`)

- **审计对象**：竞争产品 `Watch-skill (P2 == 1.4.3)` 的 MCP 服务实现 ([server.py](candidates/watch-skill/src/watch_skill/surfaces/mcp/server.py))、宿主 MCP 桥接插件 ([dsh-mcp-client/lib/index.js](<LOCAL_DSH_HOST>/node_modules/@deepseek-ai/dsh-mcp-client/lib/index.js)) 及全部 **13 条 `P2` 真实历史轨迹**。
- **审计原则**：**完整保留全部 51 场历史得分与收据（绝不覆盖/篡改原始数据）**；如实披露与标记非纯视觉工具逃逸行为；为后续对比实验制定可复现的 **纯视觉工具白名单隔离方案**。

---

## 1. `watch-skill` MCP 暴露面与宿主转发机制审查

1. **服务端暴露工具总数**：通过直接内省 `watch_skill.surfaces.mcp.server.mcp` 确认，当前共注册 **39 个 MCP 工具**。
2. **宿主客户端零过滤转发**：检查 `@deepseek-ai/dsh-mcp-client` 的 `syncTools` 与 `Config` schema（[dsh-mcp-client/lib/index.js](<LOCAL_DSH_HOST>/node_modules/@deepseek-ai/dsh-mcp-client/lib/index.js#L127-L161)）证实：该客户端无 `toolAllowlist` / `excludeTools` 配置项，会将 MCP `tools/list` 返回的全部 39 个工具原封不动暴露给实验 Agent。
3. **非纯视觉 / 外部执行与宿主机探测能力**：这 39 个工具不仅包含静态视频视觉工具，还包含：
   - **`verify_contract`**（`server.py:724–767`）：支持 `command_exit`、`file_exists`、`file_digest`、`json_value`、`sqlite_query`、`http_request` 等检查，可直接调用本地命令行程序；
   - **`loop_start` / `loop_game` (`run_cmd`) / `loop_video_gen` (`generator_cmd`) / `loop_monitor` / `capture`**：可执行外部构建脚本、启动测试命令、通过 Playwright/浏览器采集网页或本地目标；
   - **`doctor` / `capture_capabilities`**：探测系统环境与依赖二进制。

---

## 2. 全量 13 场 `P2` 轨迹的非纯视觉工具调用清查

逐场读取 `sdk-receipts.jsonl` 后，13 场 `P2` 中非核心离线看片工具（`watch_video / ask_video / get_moment / extract_chapters / list_videos / check_source / get_status / cancel_job` 之外）的完整分布如下：

| 批次 / Run ID | Clean | Wall (s) | CNY | `verify_contract` 调用 (`成功/总次`) | 实际执行之非纯视觉外部操作详情 | 其它辅助/超时工具 |
|---|---|---|---|---:|---|---|
| `B2:T02_corner_indicator__P2` | True | 313.3s | 0.3985 | **11 / 12** (1 err) | 调用 `python -c "import cv2,numpy as np; ..."` 进行全帧绿色 LED 像素扫描与状态边界数值计算；多次 `ffmpeg -vf crop=...`、`ffprobe` 读取真实流帧率/PTS；`Peak RSS = 2278.1 MB` | `list_mcp_resources`, `list_mcp_resource_templates` |
| `B2:T07a_endpoints_active__P2` | True | 235.4s | 0.2827 | **3 / 4** (1 err) | 调用 `ffmpeg -ss ... -t 1 -r 10` 提取定制 1 秒切片视频及截图 | — |
| `B2:T11_m09_competing_trajectory__P2` | True | 829.6s | 1.0326 | **23 / 24** (1 err) | 调用 `ffmpeg` 生成 `setpts=5*PTS` 5 倍慢放、`frame-hold`、`drawbox` 轨迹标注，`ffprobe` 解析音频流并执行 **`python` `wave` + `numpy` 计算音频能量包络** | `doctor` (**120s 超时**), `loop_start`, `start_live_watch`, `observe_live(2)`, `ask_live`, `analyze_hook`, `watch_batch`, `list_mcp_resources` |
| `R1:T03_micro_transient__P2` | True | 161.0s | 0.2845 | 0 | — | `start_live_watch(file_replay)`, `observe_live(4)`, `extract_bug_report`, `stop_live_watch` |
| `R1:T06_pan_vs_local__P2` | True | 315.3s | 0.3201 | 0 | — | `doctor` (**120s 超时**) |
| `R2:T09_real_bottle_flip__P2` | False | 289.8s | 0.2736 | 0 | — | `start_live_watch`, `get_live_status(3)`, `observe_live`, `loop_start`, `doctor` (err), `list_mcp_resources`, `list_mcp_resource_templates` |
| `B2:T01_static_readout__P2` | True | 115.8s | 0.2366 | 0 | — | `start_live_watch(file_replay)`, `observe_live(6)`, `stop_live_watch` |
| `B2:T12_m01_open_observation__P2` | True | 348.6s | 0.3344 | 0 | — | `doctor` (**120s 超时**致首次出图延至 143.4s), `execution_plan` |
| `R1:T04 / T08`, `R2:T05`, `B2:T07b / T10` | 4/5 | — | — | 0 | **纯核心离线看片工具** (`{}`) | `{}` |

### 对公平性与历史基线的影响（分离展示、不篡改原值）
- **`P2` 全部 13 场原始均值**（保留归档）：Clean = **`11 / 13` (`84.6%`)**，场均费用 **`0.3744 CNY`**，场均墙钟 **`296.2s`**。
- **剔除 3 场 `verify_contract` 外部计算逃逸后 (`vc = 0, n = 10`)**：Clean = **`8 / 10` (`80.0%`)**，场均费用 **`0.3153 CNY`**，场均墙钟 **`247.3s`**；而调用 `verify_contract` 的 3 场虽达 **`3 / 3`** 零错完赛，却依靠脱离视觉插件的定制 `Python OpenCV / NumPy / FFmpeg` 计算且耗费高昂（场均 **`0.5713 CNY` / `459.4s`**）。
- 已在 [analyze_bm01.py](../tools/analyze_bm01.py) 与 [RUN_INDEX.md](RUN_INDEX.md) 中为每场 `P2` 增加 **`p2_shell_escape_active`** (`True/False`) 与 **`p2_non_visual_aux_calls`** 标牌，**完整保留 51 场既有评分不被覆盖**。

---

## 3. 修订后 Pure-Visual Tool Isolation Protocol（后续对照强制规范）

在不修改 `candidates/watch-skill` 冻结仓库源码与功能逻辑的前提下，后续任何使用 `P2` 的正式对比实验须在实验启动器（如 [bm01_round2_runner.py](../tools/bm01_round2_runner.py) `condition == "P2"` 启动命令）中执行 **MCP 注册前白名单裁剪**（对 `watch_skill.surfaces.mcp.server.mcp._tool_manager._tools` 仅保留纯离线录像视觉工具），确保所有参试系统 **处于同等的“仅视觉读取+原生看图”边界内**：

### 3.1 `watch-skill` 纯视觉允许列表 (`Allowed Pure-Visual Recorded-Video Tools`, 实测共 `16` 个)
经内省 `watch_skill.surfaces.mcp.server.mcp.list_tools()` 实测核对参数签名与边界后，保留静态录像分析与索引核心 **16 个**工具：
- 核心看片与片段定位（6 个）：
  - `watch_video(source, question=None, start=None, end=None, budget=None, background=False)`
  - `ask_video(video, question, max_frames=6, include_frames=None, verify=None)`
  - `get_moment(video, timestamp, window=10.0)`
  - `extract_chapters(video)`
  - `extract_bug_report(video)`
  - `analyze_hook(video, seconds=15.0)`
- 索引/检索/作业状态（7 个）：`list_videos()`, `search_videos(query)`, `library_overview()`, `library_synthesize(question, k_videos=5)`, `check_source(video)`, `get_status(job_id)`, `cancel_job(job_id)`
- 只读估算/反馈/统计（3 个）：`execution_plan(frames=0, tier='strong')`, `report_mistake(video, question, wrong_answer, correction, session_id=None)`, `stats()`

### 3.2 明确移除的外部执行 / 宿主机探测 / 浏览器与实时流工具 (`Blocked`, 实测共 `23` 个)
通过外部纯视觉包装入口 [watch_skill_pure_visual_mcp.py](../tools/watch_skill_pure_visual_mcp.py) 调用 FastMCP 原生 `mcp.remove_tool(...)` 剔除（总计 `39 - 23 = 16` 个，不修改 `candidates/watch-skill` 源码）：
- **命令/文件/HTTP 执行**：`verify_contract`, `get_evidence`
- **构建测试环与浏览器/桌面捕获**：`loop_start`, `loop_iterate`, `loop_status`, `loop_video_gen`, `loop_game`, `loop_monitor`, `capture`, `capture_capabilities`
- **环境探测与 HTML 侧边栏写盘/UI 轮询**：`doctor`, `generate_viewer`, `watch_workspace`, `workspace_delta`, `workspace_snapshot`
- **非静态录像的实时流监视组件（避免混淆离片评测与网页捕获；或若保留纯本地 `file_replay` 需禁用 HTTP/screen 路径，推荐对比纯离线视频基线时统一隔离）**：`start_live_watch`, `stop_live_watch`, `observe_live`, `get_live_status`, `ask_live`, `aligned_evidence`, `fused_timeline`, `watch_batch`

> [!NOTE]
> 对 **VisuReach (`C`)** 与 **Storyboard (`P1`)** 本身：两者的宿主 Profile 本就禁用了 DSH shell/fs 通用工具且插件内部不含自由 `subprocess` 执行接口；后续每场结束后，`analyze_bm01.py` 还将自动把任何非白名单工具调用标红，实现 **跨系统同边界审计**。
