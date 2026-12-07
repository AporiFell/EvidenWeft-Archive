# SO-01 · 阶段 1 确定性回归与隔离复核报告 (`SO01_REGRESSION_REPORT`)

- **测试性质**：**零付费模型调用 (`paid_model_requests = 0`)** 阶段 1 确定性回归验收
- **测试脚本**：[run_so01_stage1_accept.py](../tools/run_so01_stage1_accept.py)、[so01_windows_dsh_probe.mjs](../tools/so01_windows_dsh_probe.mjs)、[bm01_so01_runner.py](../tools/bm01_so01_runner.py)
- **结果文件**：[so01_stage1_verify.json](<LOCAL_VBM01_RUNTIME>/so01_accept/so01_stage1_verify.json)、[so01_task_preflight.json](<LOCAL_VBM01_RUNTIME>/so01_accept/so01_task_preflight.json)

---

## 1. 六大集成与边界回归场景结果 (`so01_stage1_verify.json`)

| 用例 ID | 覆盖能力与协议项 | 初始 / 结束工具数 | 墙钟 (s) | 付费调用 | 结论 |
|---|---|---:|---:|---:|---|
| `C_so01_full_accept` | `video_open` 零计算；`observation_query` 开放 intent 与边界透明；`delivery_request` 等距双侧候选 (`pts=20 -> [0,40]`) 与显式对齐；`observer_guide` 动态解锁；`evidence_crop` + `evidence_view_pack(scale=1, 2)` + 越界拒收；`observation_record` 引用作用域；`source_resample` 重叠复用 + `allow_duplicates=true` 强行重传 + 主动复查；`observation_coverage` 多层诚实输出 | 11 / 19 | 47.217s | 0 | **PASS** |
| `C_vfr_and_static_accept` | 真 VFR 非等距时间轴邻帧/双侧候选提示与最近对齐 (`snap_mode='nearest'`)；同片静止相同像素在不同时间点 (`pts=0, 1000, 2000`) 全量正常交付 (`3/3`) 并标示同像素指针 | 11 / 11 | 33.584s | 0 | **PASS** |
| `B_dynamic` | `B` 条件动态披露向后兼容（不含 PrediLoom）、`observation_query` (`D2`) 与直取原图 | 9 / 9 | 45.133s | 0 | **PASS** |
| `C_static` | `C` 全静态注册（含 `evidence_view_pack` + `observation_query` 共 42 工具）兼容 | 42 / 42 | 44.940s | 0 | **PASS** |
| `C_dynamic_fallback` | `supportsDynamicRegistration=false` 回退全量暴露（42 工具）兼容 | 42 / 42 | 45.078s | 0 | **PASS** |
| `P2_pure_visual_isolation` | `watch-skill` 通过 `mcp.local_provider.remove_tool(...)` 严格过滤：`16` 纯视觉工具 + `3` MCP 资源工具 (`total=19`)，`23` 项非纯视觉工具 `0` 泄漏 | 19 / 19 | 31.757s | 0 | **PASS** |

---

## 2. Option ② 五任务预检结果 (`so01_task_preflight.json`)

在目标回归语料（`T09, T11, T07a, T02, T12`）上逐片执行真实 DSH 预检 (`--preflight --conditions C`)：

| Run ID | Source Frames | Init / Final Tools | Schema (B) Init -> Final | `requirement_query` 理论态 | `observation_query(lookup_only)` | `observer_guide` 动态解锁 | Wall (s) | CPU (s) / Peak RSS (MB) | Paid |
|---|---:|---:|---|---:|---|---|---:|---|---:|
| `T09_real_bottle_flip__C` | 208 | 11 / 13 | 11,884 → 13,938 | `uncomputed` | `computed=[]` | `evidence_crop`, `evidence_view_pack` | 32.809s | 3.000s / 171.7 MB | **0** |
| `T11_m09_competing_trajectory__C` | 208 | 11 / 13 | 11,884 → 13,938 | `uncomputed` | `computed=[]` | `evidence_crop`, `evidence_view_pack` | 32.683s | 2.703s / 186.7 MB | **0** |
| `T07a_endpoints_active__C` | 500 | 11 / 13 | 11,884 → 13,938 | `uncomputed` | `computed=[]` | `evidence_crop`, `evidence_view_pack` | 33.058s | 3.109s / 195.7 MB | **0** |
| `T02_corner_indicator__C` | 600 | 11 / 13 | 11,884 → 13,938 | `uncomputed` | `computed=[]` | `evidence_crop`, `evidence_view_pack` | 33.112s | 3.156s / 195.6 MB | **0** |
| `T12_m01_open_observation__C` | 600 | 11 / 13 | 11,884 → 13,938 | `uncomputed` | `computed=[]` | `evidence_crop`, `evidence_view_pack` | 33.309s | 3.438s / 196.3 MB | **0** |

---

## 3. Watch-skill 纯视觉白名单实测审计 (`39 = 16 + 23`)

运行 `watch_skill_pure_visual_mcp.py --self-check` 与真实 DSH `P2_pure_visual_isolation` 均验证：
- **允许（16 个）**：`analyze_hook`, `ask_video`, `cancel_job`, `check_source`, `execution_plan`, `extract_bug_report`, `extract_chapters`, `get_moment`, `get_status`, `library_overview`, `library_synthesize`, `list_videos`, `report_mistake`, `search_videos`, `stats`, `watch_video`（全部经签名扫描确认无 shell 命令/网页 Playwright/桌面抓取参数）。
- **移除（23 个）**：`verify_contract`, `get_evidence`, `loop_start`, `loop_iterate`, `loop_status`, `loop_video_gen`, `loop_game`, `loop_monitor`, `capture`, `capture_capabilities`, `doctor`, `start_live_watch`, `stop_live_watch`, `observe_live`, `get_live_status`, `ask_live`, `aligned_evidence`, `fused_timeline`, `generate_viewer`, `watch_batch`, `watch_workspace`, `workspace_delta`, `workspace_snapshot`。
- **原插件零修改**：`candidates/watch-skill` 未作任何代码篡改。
