# IF-12 模块化与整机开发实测

本轮执行卡第 12–13 节是现行任务，第 8–9 节为历史资料。已把 IF-11 的运行拆成可独立启动、可关停的模块，并用旧 19 片逐记录重放。模块输出可沿源帧、PTS、time_base 和坐标换算回查。IF-12 的新臂只作为有明确开关的开发研究。

素材目录 5 个视频与 IF-11 的开发源内容相同。一次穿门与旧主片 SHA-256 相同，倒退穿门 F01 亦已见。因此本轮的新观测属于已见片重新取证，独立留出有效分母为 0。正式理解比较、双评及仲裁暂无分母。

## M-01～05 模块与依赖

| 模块 | 实际入口或工具 | 本轮运行方式 |
| --- | --- | --- |
| M0 源帧和原图 | `if12_research.modular.read_pool`、`if12_research.fresh.obtain` 和 `v05.engine.resample` | 旧粗池的冻结图或原源同 PTS 重解码；M0 可单独运行；本轮回查均从原视频实际取图。 |
| M1 视觉取证 | `if09_research.relations.ledger`、`if12_research.fresh.compare` | 旧 19 片取哈希验证的完整坐标缓存，另在已见 `local_object` 从源重新计算 465 对完整 SIFT、HSV、灰差，601 为单对最多内点，另有 30 对配准、光度和运动。三种成对观测独立保留。 |
| M2 身份证 | `if12_research.identity.recover` 与旧 `identity_*` 已有函数 | 两段已见片各实跑 LH-safe、G、F、Cmax、Cmin、Cadd，对应冻结输入，重放只在历史对照处使用。 |
| M3 空间关系 | `if12_research.modular.frozen_views`，祖先为 IF-09 T1 和 IF-10 自动参照 | 历史重放。登记实际引用、时间脚印和根。位姿、侧别缺标定，T1/空间记忆/物体反定位尚未在独立新片重算。 |
| M4 区域差异 | `if11_research.region.analyze` 与 `if12_research.regions.analyze` | I0 确定性重放，I1/I2/I3 实算；不依赖旧场景标签。 |
| M5 状态与关系 | `if12_research.modular.roles`、IF-11 状态账本、IF-09 S2 | 本轮重新生成受保护角色，已有 S2 作冻结输入；无独立双动/遮挡实例真值，S3 未正式跑。 |
| M6 独立判断 | `if12_research.modular.judgements` | 新读出；区分支持、无支持、冲突、不可评和预算未评。保留同源依赖、原始观测和弃权；物理修订与切分仍无适用真值。 |
| M7 关键帧 | `if11_research.state.role_trial`、`if12_research.selection.run` | 逐片同池、8 图，旧 V/均匀/S2/K/IF-11 K 都可追溯。新结构证据仅影子候选。 |
| M8 窗口提案与采样 | `if12_research.query`、`v05.engine.resample` | Q0 等价重放，Q1 改提案后用原排序并从源读取。独立指定范围可单独调用，无空间或选图依赖。 |
| M9 Agent | `if12_research.coverage` 与 `if12_research.agent` | IF-11 实际送达与答复档案历史重放，另有使用相同账号与 Flash 模型的真实开发烟测。 |

[模块注册表](registry.json) · [源码与协议锁](prediction_lock.json) · [模块逐段状态和等价比较](replay_diff.json)

```mermaid
flowchart LR
  M0["M0 源帧"] --> M1["M1 基础取证"]
  M1 --> M2["M2 身份"]
  M1 --> M3["M3 参考与空间"]
  M1 --> M4["M4 区域差异"]
  M3 --> M4
  M4 --> M5["M5 状态证据"]
  M4 --> M6["M6 证据判断"]
  M0 --> M7["M7 选图"]
  M5 --> M7
  M0 --> M8["M8 原源查询"]
  M4 --> M8
  M7 --> M9["M9 Agent"]
  M8 --> M9
```

图中 M4 到 M5/M8 和 M5 到 M7 是可选依赖。实际步骤可在收据中看到选用的输入、代码及配置指纹、状态、根、候选、预算与耗时。补强缓存键的适配器另行验证，没有变动算法参数。7 项失效范围检查通过，改 M4 键影响 Q0，直接范围查询保持自身键。改坐标空间使相应 M1 和 M8 键失效。F01 的 11 个版本升级复测产物仍和历史相同。 [新版模块表](contract_v2_smoke/registry.json) · [缓存键验证](contract_v2_smoke/validation.json)
M-04 共比对 109 个 JSON，差异 0。包括 55 个区域参照文件、19 个选图文件、5 个查询文件和 10 次实际原视频重读各 3 份记录。分别核对候选顺序、状态、原帧号、PTS、根、图选择和请求参数。浮点容差在预测前定为绝对/相对 `1e-9`。仅归一化新旧结果根路径。IF-11 的旧算法和默认值保持冻结。M9 历史重放核对三份已发拼图哈希和请求返回，不用模型文本逐字比较证明等价。 [F01 的历史会话契约](replay/cases/F01/M9_historical_contract.json)

独立故障实验在 F01 注入 M1 异常并关闭 M5/M9，M2/M3/M4 明确 `dependency_missing`，M7 以明确声明的无切分 V/均匀模式继续，M8 仍可读原视频。另单独运行 M8 指定窗 20.0–21.1 秒，仅启动 M0 和 M8。 [故障实验](fault/statuses.json) · [独立指定范围](direct/cases/F01/query.json)

M-05 在溶解和主片上复跑 6×2 通道，全部与各自的历史输出一致，没有额外身份证提升。溶解的 G/F 均分解 1 个父组，LH-safe 保住 2 个缺颜色模板的局部赢家。主片 Cmax/Cmin/Cadd 分别归属 65/69/73 个帧，属历史行为复现；未把这些 ID 当成 IF-12 区域判断输入。没有兼容目录的源会报依赖缺失。Cmin/Cadd 几何成本、合格视图、剔除与裁决留档。 [溶解 M2](M2_dissolve/cases/dissolve/M2_identity/summary.json) · [主片 M2](M2_room/cases/room_corridor_dev/M2_identity/summary.json) · [原源 M1](M1_fresh_development/acquisition.json)

## IF-12 局部准入与小结构分解

I0 使用等价重放。I1 只加局部调查资格。直接对应需要通过冻结匹配强度、在近邻集中且用留出点通过局部变换校验，再由不同原始帧对、同参照邻域复核。I2 只把差异搜索候选改为不限方向的短边，保持原投影和独立复核做法。I3 合并两项，B 只影响搜索排序。各臂最多选 48 个已经存在的源图观察位置，候选上限每帧 7、全局 7、复核预算 16。没有重配底层 SIFT 或新增源读，截断候选和形状记录随逐片 JSON 留存。

| 自动开发 19 片，54 路 | A 搜索帧次 | 入榜候选 | 独立复核候选 | 变换尝试 |
| --- | ---: | ---: | ---: | ---: |
| I0 | 1,414 | 370 | 222 | 5,443 |
| I1 | 1,417 | 370 | 222 | 5,443 |
| I2 | 1,414 | 336 | 48 | 4,849 |
| I3 | 1,417 | 336 | 48 | 4,849 |

- **人工参照首失效在 M1。** 8 处封存位置与 3 个 A 参照的 24 个根全都质量合格，但无一有经验证的几何对应。有 6 条根有未通过几何验证的匹配线索，不能作为可靠局部点。I1 在其它时间多准入 1 帧，目标范围仍为 0/8。
- **自动第 2 路分开记录预算与漏检。** 8 处有 5 处进池，18.828 和 20.413 秒均有宽视野支持但受预算未评，23.207 秒对这三个 A 都没有已验证几何。目标位覆盖在 I0–I3 相同，I1 无帮助。进入池但最终没有同独立复核短边命中的位置仍逐项保留。
- **出现可重复定位的短边，覆盖下降。** I0 的大框覆盖图面约 40.6%–44.4%，碰到 3/8 个稀疏条带观察。I2/I3 在 21.206667 秒圈出画面左侧开口边缘，框占 2.7%、宽占 5.3%，在 20.828 和 21.413 秒可复查。2 个候选是同一个短边附近的重复起点，封存位置只命中 1/8。床、衣物不再在这个候选框里。这个结果支持图像中的局部边缘可以单独复查；边缘是否固定、是否为物理门框或越面仍未知。
- **反例继续阻止空间过度推理。** N01 全臂 6→0 个复核候选，N02 为 6→1，N03 为 15→18，普通平摇为 0→0，合成硬切为 21→0。旧主片为 2→12，说明候选变化也发生在同室与剪辑对照，不能视作对固定结构的精度。I3 没有新增可验证分离收益，保留 I2 作为局部证据工具试验。

[所有 I0–I3 逐位置与选图评分](IF12_evaluation.json) · [F01 短边叠图](regions/cases/F01/auto_2_I2_D2.png) · [F01 短边候选、根与截断项](regions/cases/F01/auto_2_IF12.json) · [全批运行记录](regions/run_manifest.json)

## P2-07 同八图选帧

旧 15 段按 V、均匀、S2、S2+角色、K、IF-11 K 逐片保留。在 IF-11 K 上对独立的短边复核关系做一次可逆的边际替换，共改变 3/15 片，各 1 张。参与变动的片是旧主片、`13619933` 和 `17015260`，相应可追溯根由 1→18、0→1、1→6。同一源帧关系跨候选去重，保护旧角色、原有关系根及四等分时间覆盖。根数不等于 18 条独立事实。主片新增 1.206667 秒早期图，换出 5.620 秒图，近景仍缺。四段封存开发片的角色类别覆盖无变化，主片初态图片从 1 张增至 2 张。其余 4 段缺旧 S2 对照，保留同预算诊断。当前未见 Agent 使用这些新图的证据。 [旧主片新关键帧对照](regions/cases/room_corridor_dev/P2_07.json) · [旧主片新 8 图](regions/cases/room_corridor_dev/p2_if12/IF12_structure_shadow_contact.png)
## P2-07 回查 · 先诊断提案，再动排序

IF-11 报告把新旧两种情况混在一起了。IF-10 的候选清单确实没有近景窗。IF-11 的 Q0 候选清单有一条 **9.450–10.550 秒**的低优先级时间兜底，覆盖旧主片探针；预算分给 A 尾迹和 B 起始窗，没有实际读取。历史宽窗确实读到了门区却没有选中。P0 实际返回了 10.413 和 10.517 秒。这三种状态分开计。

Q1 只换提案生成。在 A 支持断续、A 尾迹到 B 起始间，用配准后的局部灰差证据构造不重叠窗口，至多 2 条，替换原有时间兜底，提案数量不增加。原分路、优先级、同路比较和窗口重叠规则不变。5 个重点片均从源实际执行 2×1.1 秒、10 fps、每窗最多 8 图。主片改出的证据窗为 4.863–5.963 和 6.863–7.963 秒，没覆盖门区，并把原覆盖兜底挤出。实际读窗仍为 4.278–5.378 和 13.657–14.757 秒。生成臂退步，协议规定 Q1 先覆盖才能考虑测试 Q2，因此本轮停在 Q1。 [Q0、Q1、宽窗和 P0 的分阶段评分](Q1_development_score.json) · [主片 Q1 生成与执行](Q1/cases/room_corridor_dev/Q1.json)

## P3-03 · DeepSeek Harness 验证

继续用本机 SDK 的 `deepseek-account/deepseek-flash`，思考模式关闭、1,800 输出 token、每轮源读最多两窗，实际会话请求头核实路由。覆盖账本按实际返送的时间点列源帧号、PTS、time_base、所请求范围、实读候选数、返图数及两采样间的空档。Agent 保留自主选择窗和作不确定推断能力。

首尝试走完模型首轮并读源，宿主调用旧提示模板传错字段名，未送出第二轮。修好接口后用同一配置再做一次独立开发烟测，实际发出两轮。它自主查询 21.800–22.620 和 2.000–2.600 秒，收到 8+6 张图，末轮将卧室视图可见证据提前到 21.828 秒，并明确保留 2.517–21.828 秒的大段未观察和物理越面的未知。它仍误称早期桌面与卧室同图，并用该误认暗示连续性，最终复述保留了这个错断言。旧 A 参考段 14.20–16.41 秒仍未读。首轮/后轮分别约 7.58/20.83 秒，770/1491 输出 tokens。此处 A 是历史实际会话，B 是本轮已见片烟测，分不开随机取窗和加入覆盖信息的因果效果。正式 Agent 理解优劣仍未知。 [首次失败](P3.log) · [实际送达与答复](P3_coverage_retry/result.json) · [人工逐项核对](P3_assessment.json)

## 待验证边界

完整三维、实时、OCR/ASR 和新模型没有本轮需求或适用的独立输入。T1、跨时桥和旧空间记忆在新片的联调需要同源完整几何和可复核的重现片段；真实侧别需要独立相机标定或同步侧别记录。独立有效测试应先有同室倒退不穿门、真实倒退出门、相似物件遮挡与换位三个相异素材，按内容哈希分开发/留出。正式评估仍保留相同模型与多臂同预算，双评和必要的仲裁。


## 验证、停止点与复现

来源审计共复核 19 个源、525 张实际关键帧和返图，全部 PTS、time_base、SHA-256 和原视频逐像素对照通过。历史 31,969 个文件无变化；扩展回归 136 项通过，旧测试的迁移源按原 SHA-256 解析。重放启动初次有括号错误，已修正后全量执行并保留日志。当前停止在第一轮开发、等价重放和烟测。

接下来优先验证两处明确缺口。对 F01 另找跨视角可保留的真实直接局部根，并让短边同时保留宽候选对照；对 M8 保留能覆盖中段的兜底独立槽，再在新素材上验证证据提案是否真正获分配。这轮 Q1 的结果不支持单纯用变化得分替掉兜底。 [来源审计](native_source_audit.json) · [历史哈希检查](history_audit.json) · [回归日志](regression.log) · [首次重放失败](replay_initial_failure.log)

在 PowerShell 从工程目录运行，`$out` 需为唯一新目录。DeepSeek Harness 烟测使用本机已登录账号和已安装 SDK。

```powershell
Set-Location '[local path]
$py = '.venv/Scripts/python.exe'
$out = 'if12_repro_new'
& $py -B -m if12_research.freeze --out $out
& $py -B -m if12_research.replay --out $out
& $py -B -m if12_research.replay --out $out --case F01 --name fault --fail M1 --off M5 M9
& $py -B -m if12_research.replay --out $out --case F01 --name direct --module M8 --direct 20 21.1
& $py -B -m if12_research.replay --out $out --case dissolve --name M2_dissolve --module M2
& $py -B -m if12_research.replay --out $out --case room_corridor_dev --name M2_room --module M2
& $py -B -m if12_research.check_contract --out $out
& $py -B -m if12_research.study --out $out --track regions
& $py -B -m if12_research.study --out $out --track Q1
& $py -B -m if12_research.agent --out $out --name P3_coverage_retry
& $py -B -m if12_research.evaluation --out $out
& $py -B -m if12_research.evaluation --out $out --audit
& $py -B -m if11_research.replay_legacy --out $out
```

独立新源进入 M0/M1 可用 `python -B -m if12_research.fresh --source <原视频> --out <新目录>`。本轮只以已见片验证实际解码和完整证据，不用旧片模拟独立新片。

