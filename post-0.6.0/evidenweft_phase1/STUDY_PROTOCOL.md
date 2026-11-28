# EvidenWeft 离线证据保留 · 阶段一

## 冻结对象和输入

正式任务、比较规则、20 个正证据角色、11 项跨帧组合以及 5 项逐帧端点在任何候选生成和 DSH 运行前封存。评分只能使用原片、预封存判断和实际送达的原图收据。未知包括遮挡内身份、隐含因果和缺真实位姿的物理跨越。源片半秒总览和局部密集原图来自独立顺序解码，无提名器、Agent 或参考输出参与。两段均为开发素材，过门片是自然实拍且已用于历史工程或候选研究，不作盲测新来源。历史分拣反例用于检查归因，模型收到的通用问题没有点名 CLOSED 或具体时间。

使用实际 VisuReach 0.6.0 安装包中的 5 FPS 通用导入、D1–D6 和无损合并。与独立仓库 EvidenWeft 的核心提名、目录及协议逐字节对照。冻结了后者当前 main 与 IF‑30 tag，并保留 Git bundle。IF‑30 的旧实验专用自动发图策略不进入三个 Agent 条件。

[冻结协议](protocol_lock.json) · [公开任务与运行规则](public_protocol.json) · [原片独立评分标准](evaluation_only/rubric.json) · [算法来源核对](evaluation_only/equal_count/algorithm_linkage.json)

## 离线候选与等量实际交付

- 粗池等量均匀与源时间均匀都使用目标时刻、最近可用源 PTS、前后端点和唯一帧。遇到冲突时从尚可用的位置选择，保留时间顺序。多维库少于整库时按已有 overview 的等秩方法展开。在整库数量对照中实际重解码全部候选。
- 每个条件分别按 8、16、24、32 与该片完整多维库大小输出原生 PNG 和日志。完整源视频提供可审角色的评价上界，不参与模型送图。未落入正证据窗的原图保持未评价，重复分别报告完全相同的像素与重复角色签名。
- 一个组合需要锁定的所有可见状态和不同时间的原图。逐帧端点要求相邻两张原片都在对照中。室内实拍无可靠物理穿越时间真值。

## 原生 DSH 控制

每个视频在 A0、A1、A2 各做两次独立会话，每次包含首次观察和一次自主复查。种子生成交错排队，最多三个原生 SDK 会话并发。模型、图片分辨率、公开任务、共同工具和取图权一致。

| 条件 | 默认目录及工具 |
|---|---|
| A0 | 从共同粗池按时间均匀抽取，与同片多维库存等量。六项共同工具。 |
| A1 | 共同粗池中的全部多维提名帧。六项共同工具。 |
| A2 | A1 同一目录和六项共同工具，另接入 0.6.0 实际的波形、图、证据、文本、分析、记忆及指南。 |

共同目录输出仅有时间、PTS 和唯一 ID。通用工具允许在任何合法时间以自选密度回源。所有条件每次图片分页用相同产品能力，没有累计上限。每个进程的工作目录和证据记录独立，系统库工具禁用，视频入口只可绑定本条件批准的源。评分文件既不在工作目录，也不通过模型工具公开。复查轮没有固定取图数量、工具顺序或公共答案提示。

工具依赖注入的技术失败留在首次尝试。技术补记增加了包装器的 Cordis 注入声明及启动登记检查，封存的源片、评价、目录、工具定义、模型和随机计划一致。只有技术失败按协议重新启动，首次成本照计。 [注册实测](transport-preflight.log) · [技术失败与复跑记录](transport_amendment.json)

## 复现命令

从项目根目录执行。已经存在的冻结及实测目录可直接复核。新的完整实验需要独立副本以保留旧运行。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.prepare
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.inventory
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.measure offline evidenweft_phase1/evaluation_only/equal_count
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.run_native
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.retry_native --preflight
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.retry_native
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.measure native evidenweft_phase1/evaluation_only/native_final_inputs
.venv/Scripts/python.exe -B -X utf8 -m evidenweft_phase1.adjudicate evidenweft_phase1/evaluation_only/native_final_inputs evidenweft_phase1/evaluation_only/manual_review.json evidenweft_phase1/evaluation_only/scored
```

原生 DSH 命令会产生实际模型费用。半秒和密集原帧可用 `source_review.py` 重建，密集选择点在独立案例的 reviewed_pts 文件。型号和推理等级按运行回执核验。成本来自 SDK 和真实工具回执。
