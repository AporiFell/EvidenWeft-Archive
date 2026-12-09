# BM02-02 · PLUGIN_ISOLATION_REPORT

**结论**：隔离在结构上成立，不是提示词约束。3/3 零付费预检场景通过，
`paid_model_requests = 0`，零通用工具泄漏、零跨产品工具泄漏。

预检原始记录：[`preflight/bm02_preflight_summary.json`](preflight/bm02_preflight_summary.json)
单场景明细：`preflight/<product>/probe_result.json`

---

## 1. 隔离机制（沿用 BM02-01 已实际验证的方式）

每一场实验 = **一个全新操作系统进程** = **一个新会话** = **一个被测产品**。

每场的 Cordis patch overlay 只插入该产品的插件行，另外两个产品的行在 composed tree 中
根本不存在。进程内 SDK JSON-RPC server 只创建一个观察 Agent，因此该 Agent 的面 =
该进程的面 = 该产品的原生面。

隔离在**构造上**成立：观察 Agent 不需要"遵守"任何隔离规则。

| 项目 | 实现 |
|---|---|
| 进程隔离 | 每场独立 `dsh --profile sdk --patch <run>/profile.yml` |
| 缓存隔离 | 每场自有 `cache/`、`data/`、`watch-data/`、`tmp/` |
| 会话隔离 | 新 session id、新进程、空会话 |
| 持久化重定向 | `attachment-local`、`session-persistence-jsonl`、`storage-json` 均指向本场目录 |
| 通用能力 | 24 行按 id 显式 `disabled` |
| 并发 | 严格串行，同一时刻只有一个观察进程 |

## 2. 通用能力禁用清单

| 类别 | 关闭的行 |
|---|---|
| Shell / 进程 | `tool-bash`, `tool-pwsh` |
| 文件系统 | `tool-fs`, `tool-fs-search` |
| 网络 | `tool-web` |
| 技能 / 跨任务经验注入 | `tool-skill`, `skill`, `skill-filesystem`, `skill-badge`, `agent-instructions` |
| 委派 / 编排 | `tool-subagent`, `tool-subagent-fork`, `tool-subagent-control`, `tool-subagent-list-agents`, `tool-workflow`, `tool-ralph` |
| 目标 / 计划 / 待办 | `tool-goal`, `command-goal`, `plan-mode`, `tool-todo` |
| 作业 | `tool-jobs` |
| MCP 资源清单（会暴露第二产品 surface） | `mcp-resources` |
| 会话外发镜像 / 遥测 | `session-log-deepseek`, `session-telemetry-otel` |
| 其他 | `command-feedback`, `skill-office`, `tool-plugin-manager`, `image-offload` |
| provider 自动重试（会静默重复付费调用） | `llm-retry` |

**PraxiFold / 记忆类插件**：本批次不加载任何记忆注入或经验迁移插件。
`agent-instructions` 与 `skill*` 系列关闭后，观察 Agent 无法继承此前实验的任何内容。

## 3. Watch-skill 纯视觉隔离

watch-skill 1.4.3 原生注册 **39** 个 MCP 工具，其中 23 个可执行外部命令、读写文件、
发起 HTTP、探测宿主或启动浏览器捕获。包装器 `bm02-01/tools/watch_pure_visual_mcp.py`
在 FastMCP 注册前剔除这 23 个，仅保留 16 个录像视觉工具。**不修改 watch-skill 源码**。

白名单与 BM02-01 **完全相同**，未放宽：

`watch_video`, `ask_video`, `get_moment`, `extract_chapters`, `extract_bug_report`,
`analyze_hook`, `list_videos`, `search_videos`, `library_overview`, `library_synthesize`,
`check_source`, `get_status`, `cancel_job`, `execution_plan`, `report_mistake`, `stats`

`verify_contract`、`loop_*`、`capture*`、`doctor`、`workspace_*`、`*_live` 等
**不在工具清单中**——不是"被拒绝"，而是"不存在"。

## 4. 预检矩阵（3/3 通过，零付费）

### 4.1 初始工具面

| 产品 | 工具数 | schema B | 通用泄漏 | 跨产品泄漏 | 产品探针 |
|---|---:|---:|---|---|---|
| C | 11 | 12,825 | 无 | 无 | `video_open` 零计算（750 帧）+ 原生 1280×720 帧交付 |
| P1 | 8 | 14,508 | 无 | 无 | `video_probe` + `video_storyboard` dry-run OK |
| P2 | 16 | 9,432 | 无 | 无 | 纯视觉清单 OK + `watch_video` 可调用 |

### 4.2 激活后工具面（本批次新增检查）

BM02-01 的预检只检查初始工具面。VisuReach 使用动态披露，工具面在运行中会**合法增长**，
因此本批次在**每个产品激活后**再次检查。

| 产品 | 初始 | 激活后 | 新增工具 | 每个阶段泄漏检查 |
|---|---:|---:|---|---|
| C | 11 | **18** | `amr_query`, `amr_refine`, `amr_scope`, `change_recheck`, `change_search`, `change_triggers`, `evidence_detail` | 3 个阶段全部通过 |
| P1 | 8 | 8 | — | 2 个阶段全部通过 |
| P2 | 16 | 16 | — | 2 个阶段全部通过 |

**关键判定**：工具面增长本身是动态披露的合法行为；只有增长出**通用能力**或
**其他产品的工具**才算隔离违规。C 新增的 7 个工具全部是 VisuReach 自身的视觉查询
与证据工具（`amr_*`、`change_*`、`evidence_detail`），属于产品原生能力。

`paid_model_requests` 总计 **0**。每个场景都拦截到 provider 调用入口
（`provider_start_intercepted ≥ 1`），证明预检确实走到了模型调用点而没有付费。

## 5. 观察 Agent 拿不到的信息

| 项目 | 状态 |
|---|---|
| 其他产品的观察工具 | 不存在于进程 |
| 其他轮次/其他子代理答案 | 不存在（每场新进程、新 session、空会话） |
| 历史实验结果 | 无 fs 工具；持久化路径全部重定向到本场目录 |
| 评分锁 / 标准答案 | 从未写入任何观测进程可访问的位置 |
| 源码 | 无 fs 工具、无 shell |
| 任意文件读取 / Shell / 网络搜索 | 全部行已禁用 |
| 实验管理与评价工具 | 未挂载 |
| 跨任务经验注入 / 共享记忆 | `skill*`、`agent-instructions` 禁用；未加载 PraxiFold |
| 提示词中的答案线索 | prompt 仅含冻结任务文本 + 冻结回答要求；SHA-256 逐场记录 |

## 6. 模型路由核验

每场逐次核对 `request/header` 的 `provider` / `model` / `reasoningEffort` / `maxTokens`。
9 场全部 `route_verified = true`，无不一致。

| 项 | 值 |
|---|---|
| provider | `deepseek-account` |
| model | `deepseek-flash` |
| reasoningEffort | `max` |
| maxTokens | 32768 |

## 7. 残余风险（如实披露）

1. **预检是模型可见工具面断言**，不是操作系统沙箱认证。本报告**不声称**对产品内部
   子进程行为做了动态安全审计。
2. **`DSH_HOME` 未完全隔离**。为复用本机已登录凭据，观测进程继承真实 `.dsh`；
   session/storage/attachment 路径已全部重定向，但没有审计产品是否直接读取 `.dsh`
   下的其他路径。
3. **动态披露的后续增长**。预检覆盖了三个产品各自的代表性激活路径，但没有穷举所有
   可能触发的工具。若某产品在特定调用序列下暴露新工具，本预检不保证发现。
4. **C 的 `amr_*` 工具**是产品原生视觉查询能力，保留是必要的（否则不是完整产品），
   但它们确实扩大了模型可见面。这是完整产品评测的固有代价，不是隔离缺陷。
