# Checkpoint 04 Candidate · ISI-01/02 Integrated Evidence

本目录封存 **ISI-01/02 完整产品集成候选**（`checkpoint-04-integrated-evidence-candidate`），
状态为 **`ready_for_approval`**：工程集成、Windows SDK 9/9 宿主验收与六条历史轨迹离线重放
已完成，零付费预检通过，**真实 Agent 实验尚未执行、付费模型调用为 0**。

- 仅提交至独立归档分支 `integration/isi-01-02-candidate`，未合并 `main`，未发布 GitHub Release。
- 冻结的 Checkpoint 01/02/03 保持未动，仍由各自原提交引用。
- 候选版本锁：[locks/ISI_RELEASE_CANDIDATE_LOCK.json](locks/ISI_RELEASE_CANDIDATE_LOCK.json)（`status: ready_for_approval`）。

## 六份交付文档

| 文档 | 内容 |
|---|---|
| [ISI_INTEGRATION_REPORT.md](reports/ISI_INTEGRATION_REPORT.md) | 集成、继承、Windows 路径故障与剩余限制 |
| [ISI_HOST_ACCEPTANCE_REPORT.md](reports/ISI_HOST_ACCEPTANCE_REPORT.md) | Windows DSH SDK `0.2.0-rc.2` 宿主 9/9 场景验收 |
| [ISI_SEMANTIC_REGRESSION_REPORT.md](reports/ISI_SEMANTIC_REGRESSION_REPORT.md) | CP03 与候选项六轨迹逐调用语义/证据回归 |
| [ISI_PRODUCT_PERFORMANCE_REPORT.md](reports/ISI_PRODUCT_PERFORMANCE_REPORT.md) | 完整产品离线性能对照（来源见[测量来源说明](MEASUREMENT_PROVENANCE.md)） |
| [ISI_AGENT_EXPERIMENT_PLAN.md](reports/ISI_AGENT_EXPERIMENT_PLAN.md) | 待审批真实 Agent 实验计划与预算守卫限制 |
| [ISI_RELEASE_CANDIDATE_LOCK.json](locks/ISI_RELEASE_CANDIDATE_LOCK.json) | 提交、安装包哈希、依赖、SDK 身份、运行配置、预检与风险 |

## 收尾核对文档

| 文档 | 内容 |
|---|---|
| [CLOSEOUT_VERIFICATION.md](CLOSEOUT_VERIFICATION.md) | 本地提交/工作树/安装包/验收记录逐项核对与零付费预检结果 |
| [CLOSEOUT_BUDGET_GUARD_AUDIT.md](CLOSEOUT_BUDGET_GUARD_AUDIT.md) | 预算守卫实现、在途请求费用风险与负向测试证据审计 |
| [CLOSEOUT_EVIDENCE_CONSISTENCY.md](CLOSEOUT_EVIDENCE_CONSISTENCY.md) | 验收证据一致性审计（宿主归档、性能数据来源、语义声明） |
| [CLOSEOUT_RESIDUAL_LIMITATIONS.md](CLOSEOUT_RESIDUAL_LIMITATIONS.md) | 剩余限制汇总（PAK 等长损坏、路径长度、测量口径、扣留包） |
| [MEASUREMENT_PROVENANCE.md](MEASUREMENT_PROVENANCE.md) | 两轮重放的来源差异与语义一致性对照 |

## 版本锁

| 仓库 | 分支 | 提交 |
|---|---|---|
| [AporiFell/dsh-visureach](https://github.com/AporiFell/dsh-visureach) | `integration/isi-01-02-rc` | `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe` |
| [AporiFell/EvidenWeft](https://github.com/AporiFell/EvidenWeft) | `integration/isi-01-02-candidate` | `323df669bb806984e18c25b3a75756504d646491` |
| [AporiFell/PrediLoom](https://github.com/AporiFell/PrediLoom) | `integration/isi-01-02-candidate` | `9e212088c930bce2e02d24ef74dbc337ab0a0726` |

VisuReach 的 `integration/isi-01-02-candidate`（`c1bb9fb`）与 `integration/isi-01-02-rc`
（`6466eeb`）树对象相同（`4360846c41b3fbbaf839786045c5e784185e417e`）；验收包由 rc 提交构建。

## 安装包

| 文件 | 版本 | SHA-256 | 公开 |
|---|---|---|---|
| `local-dsh-video-observer-0.7.0-rc.3.tgz` | 0.7.0-rc.3 | `e44ecdcdcd8b1dcf57a4f68c44ae2dcfaf94d3579eb26ba5ae32b6478c4c3d66` | 否（本机扣留） |
| `evidenweft_runtime-0.7.0rc3-py3-none-any.whl` | 0.7.0rc3 | `11555c6321a99e096491e4e30d62b0b068cd896ff3dd075ef38ed26813d3ffc5` | 否（本机扣留） |
| [prediloom-0.4.0rc1-py3-none-any.whl](artifacts/prediloom-0.4.0rc1-py3-none-any.whl) | 0.4.0rc1 | `4c94947e993976c902f5d042b2691cc2ff1fab55b47451f643fd401e37989c4c` | 是（MIT） |

VisuReach 与 EvidenWeft 的验收包继承了历史源码中的本机绝对路径，按归档隐私规则扣留本地；
不以修改后的包冒充验收包。理由见[安装包说明](artifacts/README.md)。

## 目录

- `reports/`：六份交付文档。
- `locks/`：候选版本锁（`status: ready_for_approval`）。
- `measurements/`：通过公开审查的原始测量与日志（SDK 宿主验收、MCP 合同、投影控制、六轨迹重放、
  缓存/PAK 完整性、零付费预检）。`windows_sdk_replay.json` 为性能报告所用重放（pack-final），
  `windows_sdk_replay_checkpoint04.json` 为最终安装包（rc 提交）重放；二者语义结果逐项一致、计时略有差异。
- `tools/`：新增或针对 Windows 调整的验收、重放与预检工具。
- `artifacts/`：唯一可公开的 PrediLoom 安装包及其许可说明。

不保存原始 Agent 对话、私有素材、账户信息或可再生缓存。M09 只发布来源、哈希与派生数值，
不再分发其视频。

## 零付费复验

用 `tools/agent_experiment_runner.py` 指定候选安装入口、Python、三个安装包、版本锁与**新的空运行目录**
即可复验安装、版本、模型路由、素材哈希、评分锁与隔离目录，不发送任何模型请求。只有版本锁标记为
`ready_for_approval`、用户明确批准预算与在途风险、并显式传入 `--run-approved` 与
`--accept-inflight-overshoot-risk` 时才进入付费路径。运行 `--help` 查看参数。
