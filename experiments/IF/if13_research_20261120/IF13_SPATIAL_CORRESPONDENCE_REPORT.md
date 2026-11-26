# IF-13 跨视角对应与整机开发实测

F01 的人工 A 参照原有 24 对，旧几何通过 0 对。**换成局部几何后，2 对床品纹理通过了留出检验，但都缺独立第三视角复核。** 固定 XFeat 对照对这 24 对只提出 1 个互选点，也没有通过项。门框和统一的空间地标身份证仍未建立，物理越面时间 Y 留空。

**回查有独立收益。** 保留旧时间兜底的一个预算槽后，旧主片实际返回 10.413333 和 10.516667 秒的两张门区近景。19 段的 8 图选择没有因本轮对应结果换图。两次 DeepSeek Harness 烟测保留了未观察区间和越面的未知，但仍出现可由原图证伪的细节断言。

## 实验边界

执行卡第 16–18 节用于本轮，第 8–9、12–13 节属于历史。19 段仍是已见开发材料。素材目录五个文件的 SHA-256 都能定位旧素材，未改变样本角色。

自动路线只用旧自动参照的中间 A 原型、均匀分配的粗帧和其相邻独立视图，未读取人工区间、旧场景 ID 或门框坐标。每种匹配方法走完全相同的 **1,217 个自动根**，另有 F01 人工 A 与自动 A2 各 **24 对目标诊断根、3 对内部参照根**。诊断点对的身份和人工对照各自隔离，自动 M4/M7/M8 从未使用它们。合成边缘溶解没有合格自动参照，记录 0 个匹配请求。E0 的复算和旧几何缓存逐项相等。粗帧、PTS、原图坐标换算、源码、参数和运行状态均有锁。 [传统臂协议与实现](traditional/lock.json) · [学习臂协议与实现](learned/lock.json) · [同池、预算和来源验证](verification.json)

## E0–E3 · 匹配提案、几何与独立复核

| 实验臂 | 实际改动 | 自动根互选点 | 自动根几何通过 | 第三视角留出通过的局部图表 |
| --- | --- | ---: | ---: | ---: |
| E0 | SIFT 及冻结的全局单应性 | 304,241 | 822 | 513 |
| E1 | 原 SIFT 点不变，局部仿射且留出 | 304,241 | 844 | 374 |
| E2 | 固定 XFeat 稀疏特征替换候选，保留 E0 几何 | 221,725 | 467 | 288 |
| E3 | XFeat 候选加 E1 局部仿射 | 221,725 | 445 | 251 |

E1 以互选点的局部邻域拟合仿射变换，留出点须有足够空间分布、通过双向重投影误差，退化变换单列。第三视角验证从前两边各移除该轨迹的留出点，第三边的实际点只作验证。至少 3 条且达到 75% 留出通过、无第三根冲突才保存可回溯的局部图像图表。每个图表保留来源帧、拟合根、独立验证根、坐标和误差。共享根和相反方向没有再算一票。局部图表有临时图像坐标及 ID，跨窗冲突、真实静止性、尺度、位姿和统一三维坐标各自保留未知。认识到室内静态地标与运动主体需要分别核验，本轮没有对象级静止真值，也没有将局部运动直接当物体身份。

E1 对 E0 新增通过 38 个自动根，同时失去 16 个。累计通过图表由 513 降到 374，局部适配的新增和原覆盖损失并存。E2/E3 的自动通过根都落在 E0 已覆盖的根内，分别失去 355 和 377 个。N01/N02 同室、N03 往返、平摇、硬切、局部物件和 PPT 都在批次里。硬切素材同侧可以得到重复图像图表，局部物件背景也可以重复，这类对照不能给出固定物理地标的精度。可信范围限于实际留出点与局部图像对齐。 [传统实测](traditional/manifest.json) · [学习型实测](learned/manifest.json) · [传统留出](traditional/heldout_chart_manifest.json) · [学习型留出](learned/heldout_chart_manifest.json)

SIFT 与 XFeat 共用旧宽 320 的灰度取证、互选 L2 比率 0.75、相同根清单及校验机会。两类候选来自不同检测器，绝对数量直接记账。自动部分两臂组的实际计算约 31.53 秒和 19.32 秒，进程峰值约 370 MiB 和 395 MiB，分别含特征计算约 13.37 和 6.34 秒；这些计时不含下载、原图重读、配对账本加载和图表导出。XFeat 采用固定 V1.0.0 稀疏 ONNX 导出、ONNX Runtime 1.23.2 CPU、最多 600 点。官方 PyTorch CPU 包 619 MB 的传输在限时探测中不可行，转用独立目录里的第三方公开导出。保留环境未就绪、平坦启动图零点广播错误和恢复日志。正式视频配对计算没有特征输入报错。没有做 PyTorch 数值等价验证，也没有用本结果概括 MASt3R、DINOv2 或其他学习型方案。 [实际模型哈希与配置](model_backend_locked.json) · [XFeat 原始项目](http[local path]) · [本轮固定 ONNX 导出](http[local path])

### F01 首失效定位与原图核对

| 审查范围 | 复算阶段及证据 |
| --- | --- |
| 人工 A 的 24 对 | E0 的 18 对在候选阶段不足 8 个互选点；其余 6 对有 RANSAC 内点，其中 4 对空间分布不足、2 对内点不足。E1 仍有 19 对达不到局部起算所需的 9 点，3 对无可靠局部拟合，2 对通过。 |
| E1 实际变化 | 参照都是 16.206667 秒，两张新通过的查询帧是 18.828333 和 19.620000 秒。原单应性较窄侧的覆盖约 3.12% 和 1.57%。回看原图主要是黄、粉床品的对应，开口边缘在人工参照图中没有直接对应证据。两条边都未取得独立第三视角图表。 |
| 自动参照 2 的 24 对 | E0 21 对通过，覆盖 7 个查询帧。其中 5 帧在旧分析预算内，18.828 和 20.413 秒已有根但旧预算未评，23.207 秒的三对互选候选不足。E1 为 20 对，未补出该缺口。自动参照池和人工参照池分别计数。 |
| 固定学习型对照 | 人工 24 对共 1 个互选点，自动 24 对共 5 个；E2/E3 均无目标通过项。对于已见 F01，这个实现的首失效同样在互选候选稀少，检测器与描述子贡献未进一步拆开。 |

6 对未通过的旧线索均保存原图叠图。人工看到了床品、风扇及其他局部候选，个别线条跨结构或处在不同深度区域，不能从一条互选纹理给出固定门框身份。F01 自动整机没有从这些人工根借票。 [24 根与 24 根对照总表](source_pair_audit/F01_root_audit.json) · [六对原图人工复核](F01_MANUAL_ROOT_REVIEW.json) · [18.828 秒叠图](source_pair_audit/traditional_oracle/81_94.png) · [19.620 秒叠图](source_pair_audit/traditional_oracle/81_98.png)

## M4 / M7 / M8 整机

M4 仅追加具有独立留出支持、且至少一个直接根来自 E0 原未通过处的局部关系。旧 I0 区域和 IF-12 短边的文件引用与哈希并存。全批追加 5 条 E1 图像关系，分布在 N01 和 `16455680`，生成 3 条查询影子提示，未占用保护槽或触发额外解码。F01 无新增独立关联，门框分离、场景切分和 Y 无新结论。M7 同粗池保留 V、均匀、S2、S2+角色、K、IF-11 K 和 IF-12 短边影子。以 IF-12 影子为替换起点，在保住初中末、时间覆盖和旧关系的条件下，19 段均无收益足以替换的图片。15 片 S2 分母和 4 片只有开发诊断的分母仍分开。 [逐片接线状态](connections_manifest.json) · [N01 新关系与旧双层候选](connections/N01/M4_candidates.json) · [旧主片 8 图比较](connections/room_corridor_dev/M7_selection.json)

| 旧主片查询对照 | 目标附近的首次缺失或实际返回 |
| --- | --- |
| P0 | 原历史查询返回 10.413333、10.516667 秒。 |
| 宽窗 | 实读包含门近景，返回选图遗漏。 |
| IF-10 | 没生成覆盖目标的提案。 |
| IF-11 Q0 | 有 9.450–10.550 秒兜底提案，未分到名额。 |
| IF-12 Q1 | 覆盖目标的兜底被替换，生成阶段缺失。 |
| IF-13 保护槽 | 旧池不变，从 A 尾迹与 B 支持间最长空档 [4.828333,15.828333] 的中点选择最接近的非重叠兜底。实际返回 10.413333 秒（原帧 301，PTS 6248）和 10.516667 秒（原帧 304，PTS 6310）。 |

五个重点片都实跑两窗、每窗约 1.1 秒、10 fps、最多 8 图。这次主片保留早期 A 窗 4.278–5.378 秒，原有 13.657–14.757 秒的 B 支持窗被保护槽挤出，少一次晚段取证。其他片被挤占的几何、外观变化或 B 窗同样留档。F01 的自动保护槽实际查到 14.070–15.170 秒附近的 A 补充原图。离线预算结果没有交给下述 Agent，自主查询权限独立。 [生成、分配、实读、返回逐级核对](M8_query_evaluation.json) · [主片实际窗口及挤占](M8_budget/room_corridor_dev/query.json) · [实际近景返图](M8_budget/room_corridor_dev/source_read_2/integrated_contact.png)

## P3-04 · 两条真实开发会话

同型号、关闭深度思考、1,800 输出 token、初始 K 的 8 张图不变。实际路由仍是 DeepSeek Harness 的 `deepseek-account/deepseek-flash`。覆盖账本按送达的图逐张记录。相对 IF-12，只加一项要求，直接共视须引用能同时看见两者的单张送达图，跨空档的身份或动作推断保留其他解释。这是两段已见烟测，没有独立方法比较。

- F01 自主申请两窗，第一窗读回 5 图，第二窗 21.50–22.62 秒长 1.12 秒，超出固定 1.1 秒上限而拒绝。末轮补出 2.103–2.310 秒灰面板收窄、橙盒向画面左移，保留 2.310–22.620 秒未观察、物理越面未知。未重现桌面与床铺共视误报，仍把残留床品的左右说错，并在最终复述中把图像位移说成相机确定旋转。 
- 旧主片两窗返 16 图，走廊的已送达可见证据从 14.207 提前到 13.207 秒。末轮承认 7.413–13.207 秒的空档，仍把原图中留缝的门说成关着。它没有读到离线保护槽的 10.413 秒帧，也没有收到新 M4 图像关系。原桌面源路径首次找不到，按冻结 SHA-256 定位同内容后独立重试成功。 

[逐条人工复核](P3_DEVELOPMENT_REVIEW.json) · [倒退穿门实际会话](P3/F01/result.json) · [旧主片实际会话](P3_recovered/room_corridor_dev/result.json)

## 失败、未知与停止点

- F01 可确认的是两对有据的局部纹理，其中任何一对都未形成跨窗独立位置身份证。未确定同类是否同实例、固定边框和相机真实侧别。若后续继续研究，优先在相同已见片上单测原分辨率或相邻共视阶段带来的真实对应，再复核能否把床品点与固定开口边缘分开。
- 本轮没有训练或扫模型、更新历史默认阈值、开展正式 Agent 优劣评测，也没有假造三维、实时、OCR/ASR 结果。阶段结论停在一次冻结对照及两条开发会话。
- 扩展回归 136 项通过。34,057 个历史文件 SHA-256 无差异，19 个来源上的 283 张原分辨率 PNG 与源像素、帧号、PTS/time_base、文件哈希全部一致。 [回归日志](regression.log) · [历史冻结审计](history_audit.json) · [原视频审计](native_source_audit.json)

## 复现命令

以下命令从 PowerShell 工程目录运行。模型的固定导出 SHA-256 以本轮锁为准。首次运行先准备独立 CPU 推理环境和公开导出，再启动学习型臂。无模型环境也可单独运行传统、M8 和 Agent 入口。Agent 需要本机已登录 DeepSeek 账号。

```powershell
Set-Location '[local path]
$py = '.venv/Scripts/python.exe'
$out = 'if13_repro_new'
& $py -B -m if13_research.freeze --out $out
& $py -B -m if13_research.run --out $out --mode traditional
& $py -B -m if13_research.landmarks --out $out --mode traditional
& $py -B -m pip install --target "$out/runtime_onnx" 'onnxruntime==1.23.2'
curl.exe -L --fail -o "$out/xfeat_sparse.onnx" 'http[local path]
Copy-Item -LiteralPath 'if13_research_20261120/model_backend_locked.json' -Destination "$out/model_backend_locked.json"
& $py -B -m if13_research.run --out $out --mode learned
& $py -B -m if13_research.landmarks --out $out --mode learned
& $py -B -m if13_research.integrate --out $out --phase budget
& $py -B -m if13_research.integrate --out $out --phase connections
& $py -B -m if13_research.agent --out $out
& $py -B -m if13_research.evaluate --out $out --action pairs
& $py -B -m if13_research.evaluate --out $out --action query
& $py -B -m if13_research.evaluate --out $out --action audit
& $py -B -m if11_research.replay_legacy --out $out
```

[源哈希与检查卡](history_lock.json) · [传统运行](traditional.log) · [学习型运行](learned.log) · [PyTorch 传输中止](model_install.log) · [ONNX 环境启动失败](learned_initial_failure.log) · [ONNX 平坦输入失败](learned_flat_probe_failure.log) · [Query 日志](budget.log) · [Agent 迁移路径故障与恢复](agent.log)
