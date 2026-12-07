# VisuReach-BM01 第五项能力发现对照与 PrediLoom 连接报告 (CAPABILITY_DISCOVERY_REPORT)

本报告依据 §3 要求，在不改动竞争插件（`P1`/`P2`）与 PrediLoom 核心算法（`9e21208`）的前提下，在**零付费模型请求（`paid_model_requests = 0`）**下通过真实 DSH 会话 (`JournalTransport`) 验证 VisuReach 优化候选分支 `bm01/post-r1-opt`（`20e586f`）在 **`B-static`、`C-static`、`B-dynamic`、`C-dynamic`、`C-dynamic-fallback`** 五种披露与退化模式下的行为。

- **核验范围与先后说明**：`B_static`、`C_static`、`B_dynamic` 与 `C_dynamic_fallback` 运行于最后一次 [ic01_tools.js](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/ic01_tools.js) `TOOL_CAPABILITY` 路由修复前；该次修复仅影响 Condition C `requirement_query` 的 `activate_via` 映射，随后重打包并重跑完整 [verify_ic01.mjs](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/verify_ic01.mjs) 单测与真实 DSH **`C_dynamic`** 会话均 `passed`。

---

## 一、五模式能力面与演化总览

| 检验模式 | `condition` | `disclosureMode` | `supportsDynamicRegistration` | 初始工具数 | 初始 Schema 字节 | 发现路径与动作 | 后继解锁工具 (`newly_exposed_tools`) | 终态工具数 (Schema 字节) | `amr_scope` 可执行 | `disclosure_mode` 返回值 |
|---|---|---|---:|---:|---:|---|---|---:|---:|---|
| **`B_static`** | `B` | `static` | `true` | `38` | `28,251` | `observer_guide({})` → `observer_guide({capability:"scope_refinement"})` | `[]` *(全量已在面)* | `38` (`28,251`) | `true` | `static` *(且 `requirement_discovery` `unavailable`)* |
| **`C_static`** | `C` | `static` | `true` | `40` | `30,299` | `observer_guide({})` → `requirement_query({})` (`29` 项) → 按需检索 (`6` 兼容选项) | `[]` *(全量已在面)* | `40` (`30,299`) | `true` | `static` |
| **`B_dynamic`** | `B` | `dynamic` | `true` | **`8`** | **`6,738`** *(`-76.1%`)* | `observer_guide({})` 见 6 个顶级能力域（`status="partial"/"on_demand"`）→ `observer_guide({capability:"scope_refinement"})` | `["change_triggers", "change_recheck", "change_search", "amr_scope", "amr_query", "amr_refine", "evidence_detail"]` (**`+7`**) | `15` (`10,806`) | **`true`** | `dynamic_session_registration` *(且 `overview.requirement_discovery` 保持 `unavailable`)* |
| **`C_dynamic`** | `C` | `dynamic` | `true` | **`10`** | **`8,786`** *(`-71.0%`)* | `observer_guide({})` → `requirement_query({})` (`29` 项) → 信息需求查询 → `observer_guide({capability:"multidimensional_evidence.wave"})` → `observer_guide({capability:"scope_refinement.amr_tree_query"})` | 第 1 步：`["wave_query"]` (`+1`)；<br>第 2 步：`["amr_query", "amr_scope"]` (`+2`) | `13` (`11,624`) | **`true`** | `dynamic_session_registration` |
| **`C_dynamic_fallback`** | `C` | `dynamic` | `false` *(无动态支持)* | **`40`** | `30,299` | 宿主不宣布动态工具注册支持，自动回退全量注册 | `[]` | `40` (`30,299`) | **`true`** | `static_fallback` |

---

## 二、PrediLoom (`C` 条件) 需求检索 ↔ 能力发现连接设计验证

在保持 **不强制调用 PrediLoom（`mandatory: false`）** 且 **不修改 PrediLoom 数学核（`9e21208`）** 的前提下，完成了以下三项改造与实测验证：

1. **目录可见性桥接 ([capability_catalog.json](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/capability_catalog.json))**：
   - 新增 `overview.requirement_discovery`（绑定 `requirement_query` / `requirement_expand`），并在 `observer_guide({})` 根节点中仅在 `C` 条件下透出 `requirement_discovery_note`，提示 Agent 可选地用自然信息需求条款检索全部适配观察能力，**无需预先背诵内部工具或算法名称**；在 `B` 条件下因 `required_tools_any: ["requirement_query"]` 不满足，保持 `unavailable` 隔离边界。
2. **工具描述清晰化 ([ic01_tools.js](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/ic01_tools.js))**：
   - 将 `requirement_query` 的 7 个核心需求属性（`local_change_detection`, `spatial_context_support`, `temporal_evolution_tracking`, `hierarchical_refinement`, `separated_reference_candidates`, `ordered_retrieval_views`, `pixel_level_verification`）直接写入参数级简介。
3. **`requirement_query` → 能力树 + 动态按需解锁闭环 ([ic01_tools.js](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/ic01_tools.js), [capability_catalog.js](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/capability_catalog.js))**：
   - 当 Agent 询问 `{terms: ['local_change_detection', 'hierarchical_refinement'], operator: 'any', answer: 'yes'}` 时，PrediLoom 返回 6 组适配方法（`catalog_search`, `evidence_views`, `evidence_routes_local`, `context_resample`, `reference_sample`, `amr_scope`），每条同时给出 `capability_ids`、`tools` 与 `activation`：
     - **实测抓出的耦合缺陷并已修复**：初版 `activate_via` 错取 `capIds[0]`，导致 `catalog_search`（`wave_query` 延迟、`catalog_search` 已激活）指导调用 `multidimensional_evidence.catalog` 时未能解锁 `wave_query`（`0` 新增）。经 `TOOL_CAPABILITY` 按实际延迟工具精准映射后，按 `activate_via` 自动依次解锁 **`wave_query`**（`10→11`）与 **`amr_query` / `amr_scope`**（`11→13`），并紧接着真实执行 `amr_scope` 成功。

---

## 三、原始能力可达性与静态回退结论

- **初始基础面（8 / 10 工具）始终包含**：`video_open`, `observation_goal`, `observation_coverage`, `observer_guide`, `catalog_search`, `evidence_list`, `delivery_request`, `source_resample`（`C` 另加 `requirement_query`, `requirement_expand`）。原片按时间取帧、重采样与观察台账入口在首回合即直接可用。
- **动态可达性**：在支持 `session` 级动态注册的 DSH 宿主的 `B_dynamic` 与 `C_dynamic` 下，原本多达 `30` 个高维/检索/精细比对工具保持为 `status: "on_demand"`，Agent 通过 `observer_guide` 按领域或工具名（或经 `requirement_query` 指引）即可当场注册并执行，无须一次性吞入 `~30 KB` Schema。
- **静态回退**：在不支持动态工具变更的场景或显式 `static` / `supportsDynamicRegistration=false` 配置下，`C_dynamic_fallback` 与 `B_static`/`C_static` 无缝回退为完整 `38/40` 工具暴露，`disclosure_mode` 诚实标注为 `static_fallback`。
