# ISI-01/02 · Windows 宿主验收

最终统一候选在 Windows DeepSeek Harness SDK `0.2.0-rc.2` 实际宿主通过 **9/9**
场景，所有场景均在 provider 入口拦截，`paid_model_requests=0`。记录：
[SDK 原始摘要](results/windows_host_acceptance.json)、
[写入故障注入](results/windows_feature_write_failure.json)、
[MCP 合同结果](results/windows_mcp_contracts.json)、
[长路径 E2E](results/node_e2e_long_path.json)。

| 场景 | 实际检查 |
|---|---|
| C 完整 SDK | 零计算开片、局部/全局作用域、显式关系、错误参数、原图、动态披露、组合图和回源 |
| VFR / 静态 | 真 PTS 对齐、相同像素不同 PTS 的独立证据 |
| B 动态、C 静态、C 动态回退 | 工具面、请求与原图交付 |
| P2 隔离 | 仅纯视觉工具，无 `verify_contract` 等非视觉逃逸工具 |
| C ISI 合同 | 显式空、禁用、未计算、无源帧和已计算零候选；错误请求在计算前拒绝；ROI 过滤；AMR、原图、Figure 2 和 A/B 导航；损坏特征恢复 |
| C 静态 fallback | 静态触发器回查返回 `remains_unknown` 与 12 个真实源 PTS |
| C 特征写入失败 | 宿主明确收到文件系统错误；未发布完成收据；解除故障后重试成功 |

真实宿主动态初始 11 个工具；静态回退 42 个。标准 MCP 暴露 42 个且与静态回退工具名
一致。新合成 VFR 控制片以 2 秒非零 PTS 开始，在无真实源帧的 5.4 秒点窗仍保留 5 个
跨界端点候选，只物化 5 张所需分析 PNG。数据来自同一实际候选安装包，不是 Linux
原型的测量。

原图独立重解码哈希与台账原生 PNG 哈希一致；实际传输附件 SHA-256 单独记录，本控制
中两者分别为 `74a878867b95d4f92f1b432bbc4136d59b1e6ab2e8e20e523c7e76c3399701d2`
和 `8de972bf9e3f7e1ffdbe113d2a2ab9b74636ca0618b3ee384354b1a57ae240cf`。
不同哈希不被错误地当成原图验证失败；另对宿主实际保存的 586,128 字节附件独立计算
SHA-256，与传输收据相符。见[附件校验](results/host_attachment_check.json)。

EvidenWeft 原有确定性回归 9/9、附加特征缓存可靠性检查 2/2，PrediLoom 39/39；独立
Node E2E 检查通过。M01–M09 共 9/9 源 SHA、13 个任务及 M06/M07 同首尾校验通过。
首次旧宿主脚本有两条断言依赖旧作用域说明及旧越界错误文字；修订为核查实际语义字段
与前置拒绝后重跑通过。早期长路径故障及修复见[集成报告](ISI_INTEGRATION_REPORT.md)。
