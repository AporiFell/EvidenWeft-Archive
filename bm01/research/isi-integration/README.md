# ISI-01/02 集成与完整产品验收

- [集成与剩余限制](ISI_INTEGRATION_REPORT.md)
- [Windows SDK / MCP 宿主验收](ISI_HOST_ACCEPTANCE_REPORT.md)
- [语义回归](ISI_SEMANTIC_REGRESSION_REPORT.md)
- [完整轨迹性能](ISI_PRODUCT_PERFORMANCE_REPORT.md)
- [候选版本锁](ISI_RELEASE_CANDIDATE_LOCK.json)（`ready_for_approval`）
- [待审批真实 Agent 实验](ISI_AGENT_EXPERIMENT_PLAN.md)
- [安装包许可与扣留说明](artifacts/README.md)

首页与收尾核对文档见 [Checkpoint 04 归档目录](../../../checkpoints/checkpoint-04-integrated-evidence-candidate/README.md)。

`results/` 保存通过公开审查的测量记录；`tools/` 保存新增或针对 Windows 调整的验收工具。
不保存原始 Agent 对话、私人素材、账户信息或运行缓存。M09 只使用外部素材的来源和哈希，
不再分发其视频。

## 零付费复验

使用锁中的三个安装包及依赖，在真实 Windows DSH SDK 环境运行（其中两个包因历史绝对路径扣留本地）：

1. 用 `generate_windows_fixtures.py --out <新目录>` 生成局部合成 VFR 和静态控制片。
   `verify_corpus_windows.py` 兼容公开清单当前的 M09 占位符，同时保留冻结校验器原样。
2. 用 `windows_host_runner.py --mode acceptance --fixtures <控制片目录> ...` 指定历史 BM01
   Windows 脚本目录、候选安装入口、Python 和新输出目录。每个 SDK probe 都拦截 provider。
3. `windows_mcp_contracts.py` 调用同一安装包的静态 MCP 入口；
   `windows_projection_controls.py` 在 CP03 和候选两臂重放边界与故障控制。
4. `windows_host_runner.py --mode replay ...` 读取本地历史 SDK 收据，按原顺序逐条重放；
   `postprocess_replay.py` 在全部计时结束后校验持久化引用并生成候选摘要；
   `publish_replay_metrics.py` 只导出可公开的计时、哈希和结构化状态。
5. `agent_experiment_runner.py` 只做零付费预检（安装包 SHA-256、安装文件、依赖版本、SDK 主机、
   历史模型路由、素材哈希、未结算 dispatch），不发送模型请求。

Windows SDK 重放入口依赖用户现有的 BM01 Windows 宿主、历史协调器和本地原始收据；
它不会在 GitHub 克隆后凭空恢复私人素材或账户。公开清洗收据及 Linux 复验入口仍保留在
[ISI-02 复现指南](../isi-02/REPRODUCTION_GUIDE.md)。运行 `--help` 查看各参数；不要在
验收期间使用任何付费运行开关。
