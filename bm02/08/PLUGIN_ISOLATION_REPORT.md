# BM02-08 · PLUGIN_ISOLATION_REPORT

**结论**：6/6 零付费预检场景通过，`paid_model_requests = 0`，
零通用工具泄漏、零跨产品工具泄漏。

预检原始记录：`preflight/bm02_preflight_summary.json`；单场景明细：`preflight/<task>__<product>/probe_result.json`

## 1. 隔离机制

每场实验 = 一个全新操作系统进程 = 一个新会话 = 一个被测产品。
每场的 Cordis patch overlay 只插入该产品的插件行，另外两个产品的行在 composed tree 中不存在。

| 项目 | 实现 |
|---|---|
| 进程隔离 | 每场独立 `dsh --profile sdk --patch <run>/profile.yml` |
| 缓存隔离 | 每场自有 `cache/`、`data/`、`watch-data/`、`tmp/` |
| 会话隔离 | 新 session id、新进程、空会话 |
| 持久化重定向 | attachment / session-persistence / storage 均指向本场目录 |
| 通用能力 | 24 行按 id 显式 `disabled` |
| 并发 | 严格串行，同一时刻只有一个观察进程 |

## 2. 同视频双任务的额外防护

T09 与 T11 使用**完全相同的视频文件**，因此本次单独核查了跨任务污染：

1. 每场是独立进程，索引、附件库、会话历史都在本场独立目录下——**不存在可被复用的缓存**。
2. 每场运行前清空本场 `cache/`、`data/`、`watch-data/`、`tmp/`。
3. 每场新 session id，空会话启动。
4. **T09 九场全部完成并写入 `RUN_INDEX_T09_CHECKPOINT.json` 之后，T11 才启动。**
5. 语料核查：两个任务的 `ev-` 标识空间无任何重叠，T11 答案中未出现 T09 特有的表述。

结论：**未发现跨任务污染。**

## 3. 通用能力禁用清单

| 类别 | 关闭的行 |
|---|---|
| Shell / 进程 | `tool-bash`, `tool-pwsh` |
| 文件系统 | `tool-fs`, `tool-fs-search` |
| 网络 | `tool-web` |
| 技能 / 经验注入 | `tool-skill`, `skill`, `skill-filesystem`, `skill-badge`, `agent-instructions` |
| 委派 / 编排 | `tool-subagent*`, `tool-workflow`, `tool-ralph` |
| 目标 / 计划 / 待办 | `tool-goal`, `command-goal`, `plan-mode`, `tool-todo` |
| 作业 | `tool-jobs` |
| MCP 资源清单 | `mcp-resources` |
| 遥测 / 外发 | `session-log-deepseek`, `session-telemetry-otel` |
| 其他 | `command-feedback`, `skill-office`, `tool-plugin-manager`, `image-offload` |
| provider 自动重试 | `llm-retry` |

本批次不加载任何记忆注入或经验迁移插件。

## 4. Watch-skill 纯视觉隔离

watch-skill 1.4.3 原生注册 39 个 MCP 工具，其中 23 个可执行外部命令、读写文件、
发起 HTTP、探测宿主或启动浏览器捕获。包装器在 FastMCP 注册前剔除这 23 个，仅保留 16 个录像视觉工具。
**不修改 watch-skill 源码。** 白名单与前几批完全相同，未放宽。

## 5. 预检矩阵

| 任务 | 产品 | 初始工具数 | 激活后工具数 | 泄漏 | 结果 |
|---|---|---:|---:|---|---|
| T09 | C | 11 | 18 | 无 | passed |
| T09 | P1 | 8 | 8 | 无 | passed |
| T09 | P2 | 16 | 16 | 无 | passed |
| T11 | C | 11 | 18 | 无 | passed |
| T11 | P1 | 8 | 8 | 无 | passed |
| T11 | P2 | 16 | 16 | 无 | passed |

**关键判定**：C 的工具面由 11 增至 18，新增的全部是 VisuReach 自身的视觉查询与证据工具，
属于动态披露的合法行为。P1 与 P2 持平。三个产品在**每一个阶段**都通过泄漏检查。

## 6. 观察 Agent 拿不到的信息

| 项目 | 状态 |
|---|---|
| 其他产品的观察工具 | 不存在于进程 |
| 其他轮次 / 其他产品的答案 | 不存在（每场新进程、新会话、空会话） |
| 历史实验结果 | 无 fs 工具；持久化路径全部重定向到本场目录 |
| 评分锁 / 标准答案 | 从未写入任何观测进程可访问的位置 |
| 源码 / 任意文件 / Shell / 网络 | 全部行已禁用 |
| 实验管理与评价工具 | 未挂载 |
| 跨任务经验注入 / 共享记忆 | `skill*`、`agent-instructions` 禁用；未加载 PraxiFold |
| 提示词中的答案线索 | 仅冻结任务文本 + 冻结回答要求；未提示异常时间、位置或路线 |

## 7. 模型路由核验

每场逐次核对 `request/header`。18 场全部 `route_verified = true`。

| 项 | 值 |
|---|---|
| provider | `deepseek-account` |
| model | `deepseek-flash` |
| reasoningEffort | `max` |
| maxTokens | `32768` |

## 8. 残余风险

1. **预检是模型可见工具面断言**，不是操作系统沙箱认证。本报告不声称对产品内部子进程
   行为做了动态安全审计。
2. **`DSH_HOME` 未完全隔离**。为复用已登录凭据，观测进程继承真实 `.dsh`；
   session / storage / attachment 路径已重定向，但未审计产品是否直接读取其他路径。
3. **动态披露的后续增长**未穷举。
4. **同视频双任务**的隔离依赖进程与缓存的结构性分离，本次已核查语料无重叠，
   但不能排除未来批次在同一进程内复用会话的情况——本批次没有这样做。
