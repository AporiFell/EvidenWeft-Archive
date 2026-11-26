# IF‑30 执行与复现

## 本机环境与锁定顺序

- 工程目录 `[local path]`，Python `.venv/Scripts/python.exe`，FFmpeg 和 FFprobe 使用本机命令。独立实现 `p224_research`，本轮目录 `p224_navigation_20261121`。P2‑23 平级目录保留，历史收据按哈希引用。
- 先冻结候选、回查权限、既有特征和离散波形。正式 `protocol_lock.json` 锁定宿主 SDK 通道及完整解码条件，保留技术恢复前的锁。没有按预测结果改分组、阈值或 E0。准备、导航和询问路径都只读公开目标与公开提案。E0 只用于后验读取与审核。
- O2 的开放任务按源时间 3 个区间分别调查，候选要先通过同视角色网格差 `0.075` 门，再在已有局部区域找到实际 RGB 平均绝对差 `≥18` 的对照。每个有效区间按已观测局部差竞争，波形只开启调查。O3 对目标需要的不同时间/视角从合法回源候选核对局部变化 `≥12`，并要求视角差 `≥0.048` 或局部变化 `≥36`，保留局部差、对照 PTS 和候选根。互补同视图去冗余用 `<0.85 s` 且视角差 `<0.048`。这是一套开发试验规则，阶段数和门限与已记录的实测一起保留。
- DSH 为 `@deepseek-ai/dsh` `0.2.0-rc.2`，入口 `[local path]`，SDK profile `sdk`，模型 `deepseek-account/deepseek-flash`，`reasoningEffort=max`，`maxTokens=32768`。通过 DSH 本机登录使用账号。认证凭据未写入实验交付物。各会话中同一模型根据公开问题提出查询，接收 PNG，复述看见的图中事实。先验探针的模型读出了截图中的紫色三角形及 `V7K4`。MCP 工具发现失败单列。正式宿主通道设置单轮 420 秒 watchdog，并在传输异常、空输出或重复同一请求的技术条件下留档。
- 新源在 `assets/road.mp4` 和 `assets/notebook.mp4`。准备入口先对完整源执行 `ffmpeg -v error -xerror` 解码，核对新源 SHA 不在既有库及排除名单中，再按既有 C4 接口建立新片批次。两支新源的示例时间由独立原图复核封存。`prepare --phase fresh` 会建立新输出和索引，复现用空目录。无须重新下载本次已验证的素材。

## 实际调用和执行次序

命令在 `[local path]` 运行。以下将本轮先后执行的主入口列在一起。DSH 使用 `--retry` 保留失败首轮并重开独立会话；旋转 A0 的第三次另列。

```powershell
$studyOut = 'p224_navigation_20261121'
$studyCard = '[local path]
$studyPython = '.venv/Scripts/python.exe'
& $studyPython -B -X utf8 -m p224_research.prepare --out $studyOut --phase historical --card $studyCard
& $studyPython -B -X utf8 -m p224_research.prepare --out $studyOut --phase fresh
& $studyPython -B -X utf8 -m p224_research.prepare --out $studyOut --phase manifest
& $studyPython -B -X utf8 -m p224_research.reference --out $studyOut
& $studyPython -B -X utf8 -m p224_research.offline --out $studyOut
& $studyPython -B -X utf8 -m p224_research.score --out $studyOut --mode offline
& $studyPython -B -X utf8 -m p224_research.agent --out $studyOut --cohort historical --workers 4
& $studyPython -B -X utf8 -m p224_research.agent --out $studyOut --cohort historical --workers 4 --retry
& $studyPython -B -X utf8 -m p224_research.agent --out $studyOut --cohort fresh --workers 4 --retry
& $studyPython -B -X utf8 -m p224_research.score --out $studyOut --mode agent
& $studyPython -B -X utf8 -m p224_research.audit --out $studyOut
& $studyPython -B -X utf8 -m p224_research.visuals --out $studyOut
& $studyPython -B -X utf8 -m p215_research.regression --out p217_triggered_20261121
```

旋转 A0 的额外恢复使用 `p224_research.agent.host_session`。此次会话成功后写入 `DSH_AGENT_SESSIONS/extra_provider_recovery.json`。相同输入重放的入口如下。仅当第三次实际完成时方可在复现目录更新采纳索引。原始已采纳收据及回归可用上方 `score`、`audit`、`visuals` 重验而无需再调用模型。重新发起 DSH 时工具行为和模型回答可能变化。

```powershell
@'
from pathlib import Path
from if17_research.catalog import read
from p224_research.agent import host_session

run = Path('p224_navigation_20261121').resolve()
packets = read(run / 'historical_packets.json')
goal = next(g for g in packets['goals'] if g['id'] == 'turn_scene')
host_session(run / 'DSH_AGENT_SESSIONS', goal, 'A0', packets['packets']['turn_scene'], attempt=3)
'@ | & $studyPython -B -X utf8 -
```

## 查证入口

| 关注内容 | 文件 |
| --- | --- |
| 锁和所有工作文件 | [锁定协议](protocol_lock.json) · [新源 SHA](fresh_input_lock.json) · [E0 封存](E0_reference_lock.json) · [运行产物索引](run_manifest.json) |
| 分离后的接口 | [导航索引](navigation_index.jsonl) · [查询](navigation_query_receipts.jsonl) · [交付决定](independent_delivery_decisions.jsonl) · [离线局部回源](offline_source_revisit_receipts.jsonl) |
| 离线计数 | [可见流](visible_stream_receipts.jsonl) · [配对全局](paired_uniform_global.json) · [配对公开范围](paired_uniform_public_scope.json) · [首次角色位置](offline_role_acquisition.jsonl) |
| DSH provider、会话、接收和回答 | [预检记录](dsh_preflight.log) · [模型审计及会话索引](model_use_audit.json) · [DSH 查询](agent_navigation_query_receipts.jsonl) · [DSH 原图接收](agent_visible_stream_receipts.jsonl) · [逐条模型回答](agent_e0_review.json) |
| 失败与正常性 | [失败回放](failure_replay_notes.md) · [历史和 RGB 审计](source_and_history_audit.json) · [回归结果](regression.log) |
