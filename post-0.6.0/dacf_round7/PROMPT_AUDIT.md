# 提供方请求中的实际说明

Round 7 冻结了 Round 6 修复后的 A3、本地算法包、源视频与计划。两组 DSH 观察者用 `deepseek-account/deepseek-flash`、推理 `max`。单独的提供方 `prepare` 审计在本机记下 HTTP 请求体即将发送时的 `system`、工具名称/description/输入 schema、后继请求里的 tool_result 文字、图像类型与编码长度。授权头和图片字节不进入审计。提供方内部处理、截断策略和词元细分不可见。 [冻结哈希](freeze.json) · [原版全量注册面](original_surface.json) · [实际请求对照](prompt_audit.json)

| 层次 | 实测结果 |
|---|---|
| 本地文档 | `guide.js`、项目文档和历史说明均有内容。它们不会因文件存在而变成模型输入。 |
| 宿主注册 | 两组都注册了相同的 34 个插件工具。另有 1 个 DSH 内置 `exit_plan_mode`。工程实测删除 description 注释后参数校验形状和输出 schema 完全相同。 |
| 首次实际请求 | 顶层 `system` 含 DSH 角色、模型和隔离工作目录。旧版标签、description、参数字段都在工具定义里。新版改变了 34 个工具的 description，补了参数的单位与依赖注释。完整总览不附加到 system。 |
| 后继实际请求 | 原版定向审计共 6 个提供方请求，先有原总览和 A/B 帮助，再有目录、波形、AMR 指南与真实节点返回。新版架构会话实际请求过新版总览及示例，其结果进入后继请求。 |
| 结果与关联提示 | 默认目录、波形和节点返回是宿主工具结果。A3 可选关联实际出现在请求中的已渲染 note。两组沿用相同 A3 关联条件；有条件时才显示。独立测试证明无效节点、无效 PTS 和混用媒体/计算 ID 有恢复信息。 |
| 模型理解 | 须看回答和具体场景。原版已有停止作用域说明，理解测试仍出现附图与按范围/节点查询的误解。新版有正确触达和个别内容改善，不从请求文本反推所有 Agent 都懂。 |

原版 35 工具的序列哈希是 `48fe5a3f91a839e7e5c76baed9589ea143d7a36617299bde73d8e823f4f470c1`。新版是 `bf78e16ee73e8a6e922fce95d633a2d8eb00793dbef8db967031ca9e894c6f75`。两版均保留本地和提供方请求表示。系统字段的不同工作目录属于独立会话隔离，其通用宿主说明未改。首请求没有后继工具结果是预期行为。定向审计中的一次错误示例误带 `detail=guide`，合法指南分支先返回，未触发未知节点。后续真实操作使用普通节点详情成功触发并恢复。 [原版 wire 日志](audit/73cb1-01/provider.jsonl.effective) · [新版架构 wire 日志](transfer-retry/8eb32-02/provider.jsonl.effective) · [真实错误恢复](operations/interior-evidence/result.json)
