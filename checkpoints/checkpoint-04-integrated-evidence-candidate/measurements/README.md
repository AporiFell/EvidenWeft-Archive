# 测量记录说明

- `windows_sdk_replay.json`：最终候选与 CP03 的六轨迹 SDK 对照，逐调用耗时、状态、
  候选摘要、源 PTS、原生及传输哈希、缓存和资源。它不包含历史模型原文。
- `windows_sdk_replay_pre_fallback_fix.json`：移除历史私人 Python 回退之前的完整探索性
  对照；该包 SHA-256 为 `dafe59ea4071c28c7db1331a3305d28e515fa8ab2adf6aea043e806892b4a5a3`。
  它不是最终版本的性能记录。
- `windows_sdk_replay_path_failure_partial.json` 和 `windows_path_failure_attempt.json`：
  初轮缓存路径过长的失败及截至中止时可公开的部分遥测；无效对照不纳入最终性能汇总。
- `windows_projection_controls.json`、`windows_mcp_contracts.json`：合成 VFR、静态片、
  不同编码及需求/导航合同的控制结果；无原片或原始帧。
- `windows_host_acceptance.json`、`windows_feature_write_failure.json`、
  `host_attachment_check.json`、`node_e2e_long_path.json`：实际宿主和安装验证。
- `pak_integrity.json`、`window_features_unittest.log`：缓存损坏及写入边界。
- `corpus_integrity.log`、`evidenweft_unittest.log`、`agent_guard_negative.log`：语料、
  原有回归与未结算在途请求拒绝检查。

历史 SDK 原始收据、模型文本、原片及机器绝对路径仅留在授权本地。T09/T11 使用
LittleT889 的 Wikimedia Commons `Water_bottle_flipping.webm`，许可 CC BY-SA 4.0；这里
只发布派生的数值、PTS 和摘要，不重新分发视频。

## 来源补充（checkpoint-04 收口）

- `windows_sdk_replay.json` 与 `windows_sdk_replay_pre_fallback_fix.json` 内容相同
  （SHA-256 `0b62ab730de157bce2819ab69f31c6268b9a4ae645f4f94296223a35fbac2d55`），
  对应 `pack-final`（SHA-256 `dafe59ea…a5a3`，提交 `3b7a52a`）。`ISI_PRODUCT_PERFORMANCE_REPORT.md`
  中的计时数字来自这一轮。
- `windows_sdk_replay_checkpoint04.json` 为最终安装包（SHA-256 `e44ecdcd…3d66`，提交 `6466eeb`）
  的重放导出；两轮语义结果逐项一致，计时为 361.70 → 235.77 秒（-34.8%）。细节见
  `checkpoints/checkpoint-04-integrated-evidence-candidate/MEASUREMENT_PROVENANCE.md`。
