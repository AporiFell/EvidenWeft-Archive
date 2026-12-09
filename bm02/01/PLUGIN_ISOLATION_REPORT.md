# BM02-01 · PLUGIN_ISOLATION_REPORT

**结论**：隔离在**结构上**成立，不是提示词约束。9/9 零付费预检场景通过，`paid_model_requests = 0`，
全部场景零通用工具泄漏、零跨产品工具泄漏。

预检原始记录：[`preflight/bm02_preflight_summary.json`](preflight/bm02_preflight_summary.json)
单场景明细：`preflight/<task>__<product>/probe_result.json`

---

## 1. 宿主隔离机制核验

### 1.1 用户提出的 agent preset 机制确实存在

在本机实际安装的 `@deepseek-ai/dsh-tool-subagent`（`0.2.2-rc.1`）中确认了该字段：

```
agentPreset: z.string().min(1),
allowedAgentPresets: z.array(z.string().min(1)).min(1).default(void 0),
```

并且其实现会把它带进子 Agent 的创建参数（`lib/index.js`）：
`...agentPreset === void 0 ? {} : { agentPreset }`，配置时要求
`provider.capabilities.agentPreset`，且在 `agentPresets` 服务缺失时直接报错。

`@deepseek-ai/dsh-agent-preset` 的 README 也明确："Declare an Agent's child plugins in
ordinary Cordis YAML... a preset is the set of plugins an Agent mounts"。

### 1.2 但本会话不能直接用它，原因有二

1. **本会话没有 `subagent` 工具**。当前 root 会话的工具面里没有 `subagent` /
   `subagent_fork`，`ops_discover_tools` 也未能选出委派工具。因此无法在会话内开出观测子代理。
2. **Agent Teams 成员会继承队长 preset，不能按成员单独指定**。`dsh-agent-teams 0.1.29`
   的成员创建路径只解析 provider / model，没有 `agentPreset` 参数；`dsh-subagent` 的
   `childSessionMeta()` 读的是父级 **LIVE scope chain** 上的 preset（
   `parent.ctx.get('agentPresets')?.composedPreset(parent.ctx)`），即"子代继承父代的
   composition"，不是一个成员一份 composition。

即：`agentPreset` 能让**一个委派工具的所有子代**默认挂某个 preset，但同一队长开出的
三个成员共享同一份父级 composition，做不到"同一次会话里 C 成员只挂 VisuReach、P1 成员
只挂 Storyboard、P2 成员只挂 watch-skill"。

### 1.3 实际采用的等价且更强的落实方式

把 preset 的**语义**（"一个 Agent 挂哪些插件"）下沉到**进程级 composition**：

- 每一场实验启动一个全新的 `dsh --profile sdk --patch <run>/profile.yml` 进程；
- 该 patch 只插入**该产品**的插件行，其余产品行在 composed tree 里根本不存在；
- 进程内 SDK JSON-RPC server 只创建一个观察 Agent（`createSession` 用固定 route），
  因此该 Agent 的面 = 该进程的面 = 该产品的原生面；
- 每场独立 `DSH_HOME` 之外的持久化目录（`data/`、`cache/`、`watch-data/`、`tmp/`）。

比"同进程多 preset 切换"更强的地方：连宿主进程、服务注册表、进程级缓存都不共享。
隔离在构造上成立，观察 Agent 不需要"遵守"任何隔离规则。

## 2. 三份产品工具面（实测，非声明）

| 产品 | 实测工具数 | 实测工具名 |
|---|---:|---|
| **C** VisuReach | 11 | `video_open`, `catalog_search`, `delivery_request`, `source_resample`, `observation_query`, `observer_guide`, `observation_goal`, `observation_coverage`, `evidence_list`, `requirement_query`, `requirement_expand` |
| **P1** Storyboard | 8 | `video_probe`, `video_storyboard`, `video_index`, `video_locate`, `video_zoom`, `video_subtitles`, `video_danmaku`, `video_help` |
| **P2** watch-skill | 16 | `mcp__watch_skill__` × `watch_video`, `ask_video`, `get_moment`, `extract_chapters`, `extract_bug_report`, `analyze_hook`, `list_videos`, `search_videos`, `library_overview`, `library_synthesize`, `check_source`, `get_status`, `cancel_job`, `execution_plan`, `report_mistake`, `stats` |

工具 schema 体积：C 12,825 B / P1 14,508 B / P2 9,432 B。三者互不重叠，
且都远小于任何"带 shell + fs + web"的通用 Agent 面。

## 3. Watch-skill 纯视觉隔离（关键）

### 3.1 问题

watch-skill 1.4.3 原生注册 **39** 个 MCP 工具。其中 23 个可执行外部命令、读写文件、
发 HTTP、探测宿主环境或启动浏览器/实时流：

- 命令/文件/HTTP 执行：`verify_contract`, `get_evidence`
- 构建环与浏览器/桌面捕获：`loop_start`, `loop_iterate`, `loop_status`, `loop_video_gen`,
  `loop_game`, `loop_monitor`, `capture`, `capture_capabilities`
- 环境探测与 UI 写盘：`doctor`, `generate_viewer`, `watch_workspace`, `workspace_delta`,
  `workspace_snapshot`
- 实时流监视：`start_live_watch`, `stop_live_watch`, `observe_live`, `get_live_status`,
  `ask_live`, `aligned_evidence`, `fused_timeline`, `watch_batch`

`verify_contract` 支持 `command_exit` / `file_exists` / `file_digest` / `json_value` /
`sqlite_query` / `http_request`，可直接执行本地程序——这是最典型的逃逸口。

### 3.2 处理

`tools/watch_pure_visual_mcp.py`：在 FastMCP 注册前从工具注册表剔除 23 个非纯视觉工具，
只保留 16 个录像视觉工具，然后启动原 stdio server。**不修改 watch-skill 源码**。

自检输出（`--self-check`）：

```
before_count: 39
after_count:  16
removed_count: 23
allowed: [16 个纯视觉工具]
```

预检中 P2 观察 Agent 的**实际工具面**只有这 16 个 `mcp__watch_skill__*`，
`verify_contract` 等**不在清单里**——不是调用被拒绝，而是工具根本不存在。

### 3.3 与 BM01 的一致性

沿用 BM01 SO-01/SO-02 已建立的同一份 16 工具白名单与同一移除机制，未放宽。

## 4. 通用能力隔离（全部产品一致）

用宿主 composition 的行 id 显式 `disabled`（不是提示词要求）：

| 类别 | 关闭的行 |
|---|---|
| Shell / 进程 | `tool-bash`, `tool-pwsh` |
| 文件系统 | `tool-fs`, `tool-fs-search` |
| 网络 | `tool-web` |
| 技能 / 跨任务经验 | `tool-skill`, `skill`, `skill-filesystem`, `skill-badge`, `agent-instructions` |
| 委派 / 编排 | `tool-subagent`, `tool-subagent-fork`, `tool-subagent-control`, `tool-subagent-list-agents`, `tool-workflow`, `tool-ralph` |
| 目标 / 计划 / 待办 | `tool-goal`, `command-goal`, `plan-mode`, `tool-todo` |
| 作业 | `tool-jobs` |
| MCP 资源清单（会暴露第二产品 surface） | `mcp-resources` |
| 会话外发镜像 / 遥测 | `session-log-deepseek`, `session-telemetry-otel` |
| 其他 | `command-feedback`, `skill-office`, `tool-plugin-manager`, `image-offload` |
| provider 自动重试（会静默重复付费调用） | `llm-retry` |

预检对每场断言这 24 个名字**一个都不出现**。

## 5. 预检矩阵（9/9 通过，零付费）

| 场景 | 工具数 | schema B | 通用泄漏 | 跨产品泄漏 | 产品探针 |
|---|---:|---:|---|---|---|
| T01 / C | 11 | 12,825 | 无 | 无 | `video_open` 零计算 + 原生 1280×720 帧交付 |
| T01 / P1 | 8 | 14,508 | 无 | 无 | `video_probe` + `video_storyboard` dry-run OK |
| T01 / P2 | 16 | 9,432 | 无 | 无 | 纯视觉清单 OK |
| T02 / C | 11 | 12,825 | 无 | 无 | 同上 |
| T02 / P1 | 8 | 14,508 | 无 | 无 | 同上 |
| T02 / P2 | 16 | 9,432 | 无 | 无 | 同上 |
| T12 / C | 11 | 12,825 | 无 | 无 | 同上 |
| T12 / P1 | 8 | 14,508 | 无 | 无 | 同上 |
| T12 / P2 | 16 | 9,432 | 无 | 无 | 同上 |

`paid_model_requests` 总计 **0**。每个场景都拦截到 provider 调用入口
（`provider_start_intercepted ≥ 1`），证明预检确实走到了模型调用点而没有付费。

C 的 `video_open` 探针确认了 `visual_computation="uncomputed"`、`catalog_frames=0`、
`source_frames=600`、`time_base="1/1000"`，即默认视频打开零视觉计算，
符合 BM01 冻结的 "No Default Full Computation" 原则。

## 6. 观察 Agent 拿不到的信息

| 项目 | 状态 |
|---|---|
| 其他产品的观察工具 | 不存在于进程 |
| 其他轮次/其他子代理答案 | 不存在（每场新进程、新 session、空会话） |
| 历史实验结果 | 观测进程的 `DSH_HOME` 指向原始 `.dsh`，但 `session-persistence-jsonl` 与 `storage-json` 均重定向到本场 `data/`；且无 fs 工具可读取其他目录 |
| 评分锁 / 标准答案 | 从未写入任何观测进程可访问的位置 |
| 源码 | 无 fs 工具、无 shell |
| 任意文件读取 / Shell / 网络搜索 | 全部行已禁用 |
| 实验管理与评价工具 | 未挂载 |
| 跨任务经验注入 / 共享记忆 | `skill*`、`agent-instructions` 已禁用 |
| 提示词中的答案线索 | prompt 只有任务文本 + 冻结回答要求，SHA-256 逐场记录 |

## 7. 残余风险（如实披露）

1. **产品自身可能含外部执行接口**。C 与 P1 的插件内部是否还有自由 `subprocess` 调用，
   本报告只证明其**模型可见工具面**不含 shell/fs/web；不声称其 Node 实现内部绝无子进程
   （VisuReach 本来就要 spawn Python/ffmpeg 做视觉计算，这属于产品原生合法能力）。
2. **`DSH_HOME` 未完全隔离**。为复用本机已登录的 `deepseek-account` 凭据，观测进程继承
   真实 `.dsh`；其 session/storage/attachment 路径已全部重定向到本场目录，但若产品内部
   直接读取 `.dsh` 下其他路径，本报告未审计。本批次不认为这是现实风险（产品无此路径）。
3. **预检是静态面断言**。断言的是"初始工具面"和"禁用行"，不是对产品内部行为的动态审计。
4. **watch-skill 的 16 工具仍含 `report_mistake`**（会写本地反馈记录）与
   `library_synthesize`（会读本地视频库）。前者不构成解题捷径，后者库为空。
   保留它们是为了与 BM01 冻结白名单保持一致；移除会改变 P2 的合法原生面。
