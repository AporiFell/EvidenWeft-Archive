# ECR-03 review sheet — condition B claims

Run: `T09_real_bottle_flip__B__R1` · session `sess-run-B`
Claims: 19 · commits before final answer: 5
Final answer event index: 149 · tool calls: 31 · wall 393.14s

## Delivery timeline (evidence the model actually held before answering)

| # | evidence id | pts | s | source frame | via |
|---|---|---|---|---|---|
| 1 | `ev-197da4dfbb0f` | 3 | 0.003 | 0 | `source_resample` |
| 2 | `ev-b5711e12ab5b` | 637 | 0.637 | 19 | `source_resample` |
| 3 | `ev-dd20326eed8d` | 1271 | 1.271 | 38 | `source_resample` |
| 4 | `ev-712b5745805c` | 1905 | 1.905 | 57 | `source_resample` |
| 5 | `ev-4464627fe55e` | 2539 | 2.539 | 76 | `source_resample` |
| 6 | `ev-f50f3420bb3c` | 3173 | 3.173 | 95 | `source_resample` |
| 7 | `ev-b9da8ba96589` | 3773 | 3.773 | 113 | `source_resample` |
| 8 | `ev-4872f15fec25` | 4407 | 4.407 | 132 | `source_resample` |
| 9 | `ev-6e9339d69828` | 5041 | 5.041 | 151 | `source_resample` |
| 10 | `ev-9f8f2efc0b94` | 5675 | 5.675 | 170 | `source_resample` |
| 11 | `ev-f83f71d99bf0` | 6309 | 6.309 | 189 | `source_resample` |
| 12 | `ev-c8398984d119` | 6910 | 6.91 | 207 | `source_resample` |
| 13 | `ev-632bdc4c5677` | 203 | 0.203 | 6 | `source_resample` |
| 14 | `ev-d340f5422e61` | 370 | 0.37 | 11 | `source_resample` |
| 15 | `ev-f1a1ed467251` | 570 | 0.57 | 17 | `source_resample` |
| 16 | `ev-60eb991e4d67` | 770 | 0.77 | 23 | `source_resample` |
| 17 | `ev-292fa55ff1a9` | 971 | 0.971 | 29 | `source_resample` |
| 18 | `ev-7c202358df0f` | 1137 | 1.137 | 34 | `source_resample` |
| 19 | `ev-c15b83e26706` | 1338 | 1.338 | 40 | `source_resample` |
| 20 | `ev-c18cec9edaca` | 1538 | 1.538 | 46 | `source_resample` |
| 21 | `ev-cf458a0e4633` | 1705 | 1.705 | 51 | `source_resample` |
| 22 | `ev-82f756f14d1d` | 2072 | 2.072 | 62 | `source_resample` |
| 23 | `ev-64d9c87daeb6` | 2005 | 2.005 | 60 | `source_resample` |
| 24 | `ev-53764085576f` | 2138 | 2.138 | 64 | `source_resample` |
| 25 | `ev-168fc5fe1bb6` | 2272 | 2.272 | 68 | `source_resample` |
| 26 | `ev-f9f2d28e9847` | 2405 | 2.405 | 72 | `source_resample` |
| 27 | `ev-5094d0a1936e` | 2572 | 2.572 | 77 | `source_resample` |
| 28 | `ev-ff40784ac32b` | 2706 | 2.706 | 81 | `source_resample` |
| 29 | `ev-177de602202b` | 2839 | 2.839 | 85 | `source_resample` |
| 30 | `ev-144c72e3ca34` | 2973 | 2.973 | 89 | `source_resample` |
| 31 | `ev-974ca1f70ba1` | 3106 | 3.106 | 93 | `source_resample` |
| 32 | `ev-dad4ee0e4cc9` | 3273 | 3.273 | 98 | `source_resample` |
| 33 | `ev-6af92f2cbd63` | 3406 | 3.406 | 102 | `source_resample` |
| 34 | `ev-271f4935ec96` | 3540 | 3.54 | 106 | `source_resample` |
| 35 | `ev-fdb6e1d123bd` | 3673 | 3.673 | 110 | `source_resample` |
| 36 | `ev-53c5c2d5d8cb` | 3807 | 3.807 | 114 | `source_resample` |
| 37 | `ev-54aded1c8e8e` | 3974 | 3.974 | 119 | `source_resample` |
| 38 | `ev-cf03db810a26` | 4074 | 4.074 | 122 | `source_resample` |
| 39 | `ev-cf20bbdaaad2` | 1505 | 1.505 | 45 | `source_resample` |
| 40 | `ev-19f863228531` | 1571 | 1.571 | 47 | `source_resample` |
| 41 | `ev-52459fe21fb7` | 1605 | 1.605 | 48 | `source_resample` |
| 42 | `ev-67f26cd36dff` | 1638 | 1.638 | 49 | `source_resample` |
| 43 | `ev-19a03aa4858f` | 1671 | 1.671 | 50 | `source_resample` |
| 44 | `ev-d6f4c5a17170` | 1738 | 1.738 | 52 | `source_resample` |
| 45 | `ev-7f4bdbbcadfd` | 2739 | 2.739 | 82 | `source_resample` |
| 46 | `ev-b304bf740a6b` | 2772 | 2.772 | 83 | `source_resample` |
| 47 | `ev-0b15cecdba11` | 2806 | 2.806 | 84 | `source_resample` |
| 48 | `ev-9d9bd4912511` | 2873 | 2.873 | 86 | `source_resample` |

Derived evidence:

| derived id | parent | pts | native xywh | scale |
|---|---|---|---|---|
| `derived-d8fe04568008` | `ev-144c72e3ca34` | 2973 | [250, 180, 260, 300] | 2 |
| `derived-a0fcf29cacb6` | `ev-974ca1f70ba1` | 3106 | [250, 180, 260, 300] | 2 |
| `derived-c4bc932df544` | `ev-dad4ee0e4cc9` | 3273 | [250, 240, 260, 240] | 2 |
| `derived-2e593e10f824` | `ev-6af92f2cbd63` | 3406 | [250, 240, 260, 240] | 2 |
| `derived-708210e90595` | `ev-271f4935ec96` | 3540 | [250, 240, 260, 240] | 2 |
| `derived-9e77d7fa1924` | `ev-dad4ee0e4cc9` | 3273 | [290, 250, 210, 230] | 3 |
| `derived-865a3d87be4f` | `ev-c8398984d119` | 6910 | [290, 260, 210, 220] | 3 |
| `derived-f70ece70477e` | `ev-c8398984d119` | 6910 | [250, 250, 250, 220] | 3 |
| `derived-bd447a28cbe3` | `ev-54aded1c8e8e` | 3974 | [240, 240, 280, 240] | 3 |
| `derived-a645d686dba7` | `ev-6e9339d69828` | 5041 | [240, 250, 410, 220] | 1.5 |
| `derived-0528c309bf73` | `ev-f83f71d99bf0` | 6309 | [240, 250, 410, 220] | 1.5 |
| `derived-6df478deeab5` | `ev-c8398984d119` | 6910 | [240, 250, 410, 220] | 1.5 |
| `derived-948b1f13a287` | `ev-c15b83e26706` | 1338 | [270, 160, 130, 210] | 4 |
| `derived-2d062a1ad410` | `ev-c18cec9edaca` | 1538 | [270, 100, 140, 230] | 4 |
| `derived-4348750a1878` | `ev-c15b83e26706` | 1338 | [240, 40, 200, 330] | 3 |
| `derived-c717a781c0fd` | `ev-7c202358df0f` | 1137 | [240, 40, 200, 330] | 3 |
| `derived-1f3d5005b45e` | `ev-f1a1ed467251` | 570 | [280, 350, 120, 100] | 5 |
| `derived-203c2db81588` | `ev-60eb991e4d67` | 770 | [280, 300, 130, 150] | 4 |

## Claim tool calls in order

* t=288.4s `claim_commit` event#120 (0.015s, 2048 chars) accepted=[{"claim_id": "P01", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P02", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P03", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P04", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P05", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P06", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P07", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P08", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P09", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]
* t=307.9s `claim_commit` event#125 (0.016s, 2093 chars) accepted=[{"claim_id": "P10", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P11", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P12", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P13", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]
  * rejected: `[{"index": 1, "code": "E_DEPENDENCY_UNKNOWN", "message": "upstream claim id(s) do not exist: P10", "unknown_dependencies": ["P10"]}, {"index": 4, "code": "E_DEPENDENCY_UNKNOWN", "message": "upstream claim id(s) do not exist: P12, P13", "unknown_dependencies": ["P12", "P13"]}, {"index": 6, "code": "E_DEPENDENCY_UNKNOWN", "message": "upstream claim id(s) do not exist: P10", "unknown_dependencies": [`
* t=317.0s `claim_commit` event#130 (0.015s, 1494 chars) accepted=[{"claim_id": "P14", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P15", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P16", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]
* t=332.9s `claim_commit` event#135 (0.015s, 1406 chars) accepted=[{"claim_id": "P17", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}, {"claim_id": "P18", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]
* t=338.7s `claim_revise` event#140 (0.015s, 1322 chars) accepted=True
  * args: `{"claim_id": "P18", "action": "correct", "reason": "The interval scope was broader than the discrete samples: the source only establishes absence in the listed inspected frames, not in every intervening frame.", "patch": {"value": "无法确认：在1.705、1.905、2.005、2.072、2.138、2.272、2.405、2.572、2.706、2.739秒的检查帧中瓶体无可见像素；旋转圈数、最高点、翻转是否完成及横向位移均不可见；原片只能看到出画前的上升与回来后的下坠"}}`
* t=367.5s `claim_commit` event#145 (0.0s, 1312 chars) accepted=[{"claim_id": "P19", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]

## Claims, in order

### P01 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 在检查帧中首次清晰出现的位置
* value: 0.570秒时位于画面中下部偏左，瓶口/上端处在画面左侧的手边，瓶身向下延伸
* evidence: `ev-f1a1ed467251`(pts=570), `ev-b5711e12ab5b`(pts=637), `derived-1f3d5005b45e`(parent=ev-f1a1ed467251, pts=570) · locator pts=570 region=[280, 340, 150, 140]
* in-image support: 0.570秒原图及5倍放大裁切中，深色手指位于透明瓶上端，蓝色标签的瓶身在下方；0.003–0.370秒的检查帧中未见水瓶。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 570, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面中下部偏左", "objects": ["透明塑料水瓶", "画面左侧的手"], "conditions": null}
* conflicting evidence: 无；0.003–0.370秒未见瓶子只说明其尚未进入可见区。
* unknown boundary: 不能确认它此前在画面下方何处、由什么支撑，也不能确认手指是否已完全包住瓶口。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P02 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 0.770秒时与画面左侧手的可见关系
* value: 瓶口/上端位于手的下方接触区，瓶身垂直向下悬垂，手在上方
* evidence: `ev-60eb991e4d67`(pts=770), `derived-203c2db81588`(parent=ev-60eb991e4d67, pts=770) · locator pts=770 region=[280, 300, 130, 150]
* in-image support: 放大裁切显示深色手指在上，透明瓶身及蓝色标签在下，瓶身长轴接近垂直。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 770, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面左侧手及下方", "objects": ["透明塑料水瓶", "画面左侧的手"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 不能确认手指具体包住瓶口还是瓶肩，也不能确认是否有另一只手在画面外辅助。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P03 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 1.338秒时在画面中的高度及与手的关系
* value: 瓶身升至人物脸部/头部高度，位于画面左侧手的上方，瓶体半透明且带运动模糊
* evidence: `ev-c15b83e26706`(pts=1338), `derived-4348750a1878`(parent=ev-c15b83e26706, pts=1338) · locator pts=1338 region=[240, 40, 200, 330]
* in-image support: 1.338秒原图及3倍裁切中，透明瓶体在脸前/头顶高度，深色手位于其下方；与0.770秒相比瓶体明显升高。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 1338, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "人物脸前/头顶高度", "objects": ["透明塑料水瓶", "画面左侧的手", "人物头部"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 单帧不能确认手是否仍接触瓶体，也不能确认瓶体是否已进入自由上抛；画面有运动模糊。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P04 — v1 · established · active

* subject: 画面左侧的手（人物右侧）
* predicate: 1.538秒时的可见姿态
* value: 手指分开并向上伸展，掌心/指间没有可见瓶体；瓶体只剩画面顶缘的一小段浅色模糊
* evidence: `ev-c18cec9edaca`(pts=1538), `derived-2d062a1ad410`(parent=ev-c18cec9edaca, pts=1538) · locator pts=1538 region=[270, 55, 160, 200]
* in-image support: 4倍裁切显示手的五指分开，手掌区域为空；其上方画面顶缘有一小段浅色模糊。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 1538, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面左侧手及上方顶缘", "objects": ["画面左侧的手", "透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 不能仅凭这一帧判定瓶子已经彻底离手或已经完全出画，释放的精确时刻未定。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P05 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 在画面中的可见性
* value: 在1.705、1.905、2.005、2.072、2.138、2.272、2.405、2.572、2.706、2.739秒的检查帧中均不可见
* evidence: `ev-cf458a0e4633`(pts=1705), `ev-712b5745805c`(pts=1905), `ev-64d9c87daeb6`(pts=2005), `ev-82f756f14d1d`(pts=2072), `ev-53764085576f`(pts=2138), `ev-168fc5fe1bb6`(pts=2272), `ev-f9f2d28e9847`(pts=2405), `ev-5094d0a1936e`(pts=2572), `ev-ff40784ac32b`(pts=2706), `ev-7f4bdbbcadfd`(pts=2739) · locator pts=1705 region=[0, 60, 658, 385]
* in-image support: 逐帧查看全幅内容区，能看到人物、墙面、灯和右侧台面，但没有可辨认的瓶体或蓝色标签。
* context support: (none)
* scope: {"time": {"kind": "interval", "pts": null, "from_pts": 1705, "to_pts": 2739, "time_base": "1/1000"}, "space": "画面完整内容区", "objects": ["透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无；这一时段与1.538秒的顶缘残留、2.806秒的重新出现相衔接。
* unknown boundary: 只证明这些采样帧不可见；不能证明中间每一帧都无瓶，也不能确认其出画高度、旋转或横向位置。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 2 [{"kind": "context_support", "in_call": "call_00_RZ2QYrLbicYwnznwSm9i1672", "at_elapsed_s": 332.922, "relation": "establishes the bottle is absent in the inspected frames of the gap"}, {"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P06 — v1 · established · active

* subject: 瓶状浅色模糊（后续与蓝色标签水瓶连续）
* predicate: 在2.806秒的画面位置
* value: 首次重新出现在画面顶缘中央、人物头顶上方，呈浅色竖向模糊
* evidence: `ev-0b15cecdba11`(pts=2806) · locator pts=2806 region=[300, 50, 150, 80]
* in-image support: 2.806秒帧的顶缘中央有白色/浅色竖向模糊，位于头顶之上；紧邻的2.772秒帧中不明显，之前2.739秒帧不可见。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 2806, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面顶缘中央、人物头顶上方", "objects": ["瓶状浅色模糊"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 该模糊还不足以辨认瓶口、瓶底或标签朝向；把它与前面蓝色标签瓶视为同一物，依赖后续连续轨迹。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 2 [{"kind": "context_support", "in_call": "call_00_RZ2QYrLbicYwnznwSm9i1672", "at_elapsed_s": 332.922, "relation": "establishes re-entry as an unresolvable blur at 2.806 s"}, {"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P07 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 2.973秒时的可见形态
* value: 呈宽阔竖向运动模糊，从头顶附近向下延伸到胸前/上衣前
* evidence: `ev-144c72e3ca34`(pts=2973) · locator pts=2973 region=[300, 55, 150, 340]
* in-image support: 原图中浅色竖向拖影覆盖头部下缘至胸前，透明瓶体无法分辨出清晰轮廓；2.839秒时仅头顶有一团模糊。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 2973, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "人物头顶至胸前", "objects": ["透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 无法从该拖影读出瓶体瞬时朝向或旋转方向，只能确认其产生了强烈竖向运动模糊。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 2 [{"kind": "context_support", "in_call": "call_00_RZ2QYrLbicYwnznwSm9i1672", "at_elapsed_s": 332.922, "relation": "establishes the descending blur at 2.973 s"}, {"kind": "context_support", "in_call": "call_00_P4jxDzyhSpOgWvo6OlyX9832", "at_elapsed_s": 367.5, "relation": "establishes the descending ve

### P08 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 3.273秒时的可见位置
* value: 位于人物躯干前方、下胸至腰腹区域，蓝色标签横带可见，整体仍有强烈运动模糊
* evidence: `ev-dad4ee0e4cc9`(pts=3273), `derived-9e77d7fa1924`(parent=ev-dad4ee0e4cc9, pts=3273) · locator pts=3273 region=[290, 250, 210, 230]
* in-image support: 3.273秒原图/放大裁切中，瓶体遮住躯干前方，蓝色标签带位于瓶身中上部，瓶体边缘和文字都有拖影。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 3273, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "人物躯干前方、下胸至腰腹", "objects": ["透明塑料水瓶", "人物躯干"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 标签上下方向因模糊不可读；尚不能确认瓶体是否已经接触任何支撑面。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 2 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "starts the no-catch interval with the bottle in front of the torso"}, {"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P09 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 3.406秒时的竖直朝向
* value: 标签上的“ICE MOUNTAIN”文字为正常左右方向，透明瓶肩/瓶颈在标签上方，瓶体呈直立方向
* evidence: `ev-6af92f2cbd63`(pts=3406), `derived-2e593e10f824`(parent=ev-6af92f2cbd63, pts=3406) · locator pts=3406 region=[270, 260, 220, 190]
* in-image support: 3.406秒放大画面可读出正立的“ICE MOUNTAIN”蓝底文字，标签上方是透明收窄的瓶肩/瓶颈区域。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 3406, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "人物躯干前方", "objects": ["透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 能读标签不等于看见瓶底或支点；瓶体仍有轻微运动模糊，不能据此确认底部已稳定接触。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 4 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "extends the same upright orientation from 3.406 s to the last frame"}, {"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "co

### P10 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 在最后可见帧（6.910秒）的朝向
* value: 直立，蓝色标签正立面向镜头，“ICE MOUNTAIN”文字正常可读，透明瓶颈/瓶肩在标签上方
* evidence: `ev-c8398984d119`(pts=6910), `derived-865a3d87be4f`(parent=ev-c8398984d119, pts=6910) · locator pts=6910 region=[290, 260, 210, 220]
* in-image support: 裁切中“ICE MOUNTAIN”文字正立，标签上缘之上是透明收窄的瓶颈/瓶肩，瓶体长轴近垂直。
* context support: `P09`(extends the same upright orientation from 3.406 s to the last frame)
* scope: {"time": {"kind": "point", "pts": 6910, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面中下部、人物身体前方", "objects": ["透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无；3.273秒尚在强烈模糊中，但3.406秒起已可读出正立标签。
* unknown boundary: 底部/瓶底仍不可见，因此不能确认它是否完全垂直地落在平面上。
* reads: 0 []
* citations: 5 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "same final frame and same bottle"}, {"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "confirms upright orientation at the e

### P11 — v1 · established · active

* subject: 画面左侧的手（人物右侧）
* predicate: 在6.910秒的可见位置
* value: 垂在瓶体左缘之外、人物髖部下方，五指自然向下，未包住瓶身
* evidence: `ev-c8398984d119`(pts=6910), `derived-f70ece70477e`(parent=ev-c8398984d119, pts=6910) · locator pts=6910 region=[240, 300, 100, 170]
* in-image support: 放大裁切中可见棕色前臂沿瓶体左缘下垂，手掌在瓶外，瓶左缘与该手之间没有可见的抓握连接。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 6910, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "瓶体左侧、人物髖部下方", "objects": ["画面左侧的手", "透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 不能排除手被瓶体透明部分或身体遮挡的极小接触面积；只能确认没有可见的手指包握。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 3 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "bottom/base is outside frame"}, {"kind": "context_support", "in_call": "call_00_7ufqjGxMII8OLgjjZ2563495", "at_elapsed_s": 316.969, "relation": "left-hand position supports no visible gr

### P12 — v1 · established · active

* subject: 画面右侧的手（人物左侧）
* predicate: 在6.910秒的可见位置
* value: 垂在瓶体右缘之外、人物髖部旁，与瓶体分开，未伸向瓶体
* evidence: `ev-c8398984d119`(pts=6910) · locator pts=6910 region=[500, 300, 110, 170]
* in-image support: 画面右侧手臂沿身体下垂，袖口/手部与瓶体右缘之间有背景或衣服可见，手未接触瓶体。
* context support: (none)
* scope: {"time": {"kind": "point", "pts": 6910, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "瓶体右侧、人物髖部旁", "objects": ["画面右侧的手", "透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 只能确认可见画面中未接触；不能排除被遮挡部位。
* empty reasons: {"context_support": "直接视觉证据足以支持，无需上游命题。"}
* reads: 0 []
* citations: 3 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "left-hand position supports no visible grip"}, {"kind": "context_support", "in_call": "call_00_7ufqjGxMII8OLgjjZ2563495", "at_elapsed_s": 316.969, "relation": "right-hand position suppor

### P13 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 从下坠到静止过程中与可见手部的关系
* value: 在3.273、3.406、3.540、3.673、3.974、5.041、6.309、6.910秒的检查帧中，瓶子均未显示出被某只手接住或抓住的可见关系；两手位于瓶体外侧或身体两侧
* evidence: `ev-dad4ee0e4cc9`(pts=3273), `ev-6af92f2cbd63`(pts=3406), `ev-271f4935ec96`(pts=3540), `ev-fdb6e1d123bd`(pts=3673), `ev-54aded1c8e8e`(pts=3974), `ev-6e9339d69828`(pts=5041), `ev-f83f71d99bf0`(pts=6309), `ev-c8398984d119`(pts=6910), `derived-bd447a28cbe3`(parent=ev-54aded1c8e8e, pts=3974) · locator pts=6910 region=[240, 250, 360, 200]
* in-image support: 这些帧中瓶体始终在躯干前方，而手臂要么沿身体两侧垂下，要么在瓶体外侧自然下垂；没有手伸到瓶顶或环抱瓶身的形态。
* context support: `P08`(starts the no-catch interval with the bottle in front of the torso)
* scope: {"time": {"kind": "interval", "pts": null, "from_pts": 3273, "to_pts": 6910, "time_base": "1/1000"}, "space": "人物躯干前方及两侧", "objects": ["透明塑料水瓶", "画面左侧的手", "画面右侧的手"], "conditions": null}
* conflicting evidence: 0.770–1.338秒瓶子曾经与画面左手相连，但那是本区间之前的抬升阶段，不矛盾。
* unknown boundary: 不能排除瓶体/衣物遮挡造成的短暂、极小接触；只能确认可见画面没有接住或握持形态，不能证明物理上绝对未接触。
* reads: 0 []
* citations: 2 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "right-hand position supports no visible grip"}, {"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P14 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 最后可见帧中的下部边界
* value: 透明瓶身一直延伸到画面内容底边（约y=445），瓶底落在画面外；边界处没有可见的瓶底轮廓、地面或台面接触线
* evidence: `ev-c8398984d119`(pts=6910), `derived-865a3d87be4f`(parent=ev-c8398984d119, pts=6910) · locator pts=6910 region=[290, 360, 210, 90]
* in-image support: 6.910秒帧的下部只有透明瓶身与黑色下边框相接，看不到瓶底或任何支撑面。
* context support: `P10`(same final frame and same bottle)
* scope: {"time": {"kind": "point", "pts": 6910, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面底部边界", "objects": ["透明塑料水瓶", "瓶底", "支撑面"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 无法确认瓶底是否接触地面/台面、接触位置，或是否被画面外物体/手支撑；因此底部接触与停止原因均未被原片直接展示。
* reads: 0 []
* citations: 3 [{"kind": "context_support", "in_call": "call_00_gJE5RPH9xqNI1Lxojghe0863", "at_elapsed_s": 307.859, "relation": "no visible hand grip/support at the final frame"}, {"kind": "context_support", "in_call": "call_00_RZ2QYrLbicYwnznwSm9i1672", "at_elapsed_s": 332.922, "relation": "establishes that the b

### P15 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 在6.910秒被手抓握/支撑的可见情况
* value: 瓶体前方和两侧没有可见手指或手掌与瓶身接触；两只可见手均在瓶体外侧
* evidence: `ev-c8398984d119`(pts=6910), `derived-f70ece70477e`(parent=ev-c8398984d119, pts=6910) · locator pts=6910 region=[250, 280, 280, 170]
* in-image support: 末帧中瓶子立于画面中下部，左右手分别垂在瓶体两侧；瓶身表面没有手指或掌心可辨。
* context support: `P11`(left-hand position supports no visible grip), `P12`(right-hand position supports no visible grip)
* scope: {"time": {"kind": "point", "pts": 6910, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "瓶体两侧及前方", "objects": ["透明塑料水瓶", "画面左侧的手", "画面右侧的手"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 透明瓶身及身体遮挡可隐藏部分接触，故只能断言“没有可见的抓握”，不能断言绝对无接触。
* reads: 0 []
* citations: 2 [{"kind": "context_support", "in_call": "call_00_RZ2QYrLbicYwnznwSm9i1672", "at_elapsed_s": 332.922, "relation": "establishes that no hand grip/support is visible in the final frame"}, {"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P16 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 在3.807–6.910秒采样帧中的位置与朝向
* value: 始终可见、保持直立，并占据身体前方同一中下区域；采样帧间未见明显位移或转向
* evidence: `ev-53c5c2d5d8cb`(pts=3807), `ev-4872f15fec25`(pts=4407), `ev-6e9339d69828`(pts=5041), `ev-9f8f2efc0b94`(pts=5675), `ev-f83f71d99bf0`(pts=6309), `ev-c8398984d119`(pts=6910) · locator pts=6910 region=[250, 280, 280, 170]
* in-image support: 3.807、4.407、5.041、5.675、6.309、6.910秒帧中，标签高度和文字朝向基本一致，瓶体与背景的相对位置也基本一致。
* context support: `P10`(confirms upright orientation at the end of the sampled interval), `P09`(confirms upright orientation at the start of the settled phase)
* scope: {"time": {"kind": "interval", "pts": null, "from_pts": 3807, "to_pts": 6910, "time_base": "1/1000"}, "space": "人物身体前方中下区域", "objects": ["透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无；可见的微小位置差异可来自手持相机抖动，不能当成瓶子主动移动。
* unknown boundary: 不能据此声称每一帧都完全静止；采样帧之间的微动、相机抖动与毫米级位移未测量。
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P17 — v1 · established · active

* subject: 该水瓶最终直立状态的支撑/停止原因
* predicate: 从原片可确认的程度
* value: 无法确认：瓶底在画面外，未见地面/台面接触线，也未见手接触瓶体；不能判定是台面、地面、被遮挡支撑还是其他机制，也不能判定直立是自然落稳、被扶正或偶然
* evidence: `ev-c8398984d119`(pts=6910), `derived-f70ece70477e`(parent=ev-c8398984d119, pts=6910) · locator pts=6910 region=[250, 280, 280, 170]
* in-image support: 末帧只展示瓶体中上部与两侧环境；透明瓶身到下边界即截止，两手在瓶体外侧自然下垂。
* context support: `P14`(establishes that the bottle base and any support surface are outside the frame), `P15`(establishes that no hand grip/support is visible in the final frame)
* scope: {"time": {"kind": "point", "pts": 6910, "from_pts": null, "to_pts": null, "time_base": "1/1000"}, "space": "画面内外交界处与瓶体两侧", "objects": ["透明塑料水瓶", "瓶底", "支撑面"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 这不是断言“没有支撑”；只是说明原片没有拍到支点/接触面，因此不能指定物理原因。
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P18 — v2 · established · active

* subject: 该水瓶出画期间的旋转与最高点
* predicate: 从原片可确认的程度
* value: 无法确认：在1.705、1.905、2.005、2.072、2.138、2.272、2.405、2.572、2.706、2.739秒的检查帧中瓶体无可见像素；旋转圈数、最高点、翻转是否完成及横向位移均不可见；原片只能看到出画前的上升与回来后的下坠
* evidence: `ev-cf458a0e4633`(pts=1705), `ev-0b15cecdba11`(pts=2806), `ev-144c72e3ca34`(pts=2973) · locator pts=1705 region=[0, 60, 658, 385]
* in-image support: 1.705–2.739秒检查帧无瓶体；2.806秒仅在顶缘出现浅色模糊，2.973秒已变成向下拖影，中间没有任何可读的瓶体轮廓。
* context support: `P05`(establishes the bottle is absent in the inspected frames of the gap), `P06`(establishes re-entry as an unresolvable blur at 2.806 s), `P07`(establishes the descending blur at 2.973 s)
* scope: {"time": {"kind": "interval", "pts": null, "from_pts": 1705, "to_pts": 2739, "time_base": "1/1000"}, "space": "画面外的上方区域", "objects": ["透明塑料水瓶"], "conditions": null}
* conflicting evidence: 无。
* unknown boundary: 不能把“出画”扩大为“完成了一次翻转”；也不能推定其最高点高度或旋转方向。出画前后的可见位置只能约束大体上升/下降趋势。
* version history: [{"version": 1, "lifecycle": "active", "status": "established", "supersedes": null, "revised_reason": null, "invalidated_by": null, "value": "无法确认：瓶体在1.705–2.739秒无可见像素，旋转圈数、最高点、翻转是否完成及横向位移均不可见；原片只能看到出画前的上升与回来后的下坠"}, {"version": 2, "lifecycle": "active", "status": "established", "supersedes": "P18.v1", "revised_reason": "The interval scope was broader than the discrete samples: the source only establishes absence in the listed inspected frames, not in every intervening frame.", "invalidated_by": null, "value": "无法确认：在1.705、1.905、2.005、2.072、2.138、2.272、2.405、2.572、2.706、2.739秒的检查帧中瓶体无可见像素；旋转圈数、最高点、翻转是否完成及横向位移均不可见；原片只能看到出画前的上升与回来后的下坠"}]
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

### P19 — v1 · established · active

* subject: 画面中的透明塑料水瓶（带蓝色标签）
* predicate: 在2.973–3.106秒下坠时与可见手部的关系
* value: 瓶子作为竖向模糊从胸前下坠时，画面两侧的手臂仍沿身体下垂，手在腰线以下，没有伸入瓶体拖影中
* evidence: `ev-144c72e3ca34`(pts=2973), `ev-974ca1f70ba1`(pts=3106) · locator pts=2973 region=[0, 60, 658, 385]
* in-image support: 2.973秒原图中，瓶子拖影位于头/胸前方，左侧前臂在躯干左缘外下垂、右手在躯干右缘外；3.106秒同样如此。
* context support: `P07`(establishes the descending vertical blur at 2.973 s)
* scope: {"time": {"kind": "interval", "pts": null, "from_pts": 2973, "to_pts": 3106, "time_base": "1/1000"}, "space": "头/胸前拖影两侧及腰线以下", "objects": ["透明塑料水瓶", "画面左侧的手", "画面右侧的手"], "conditions": null}
* conflicting evidence: 无；手臂垂放与瓶体拖影位置不重叠。
* unknown boundary: 快速运动帧中的手部边缘可能被拖影或身体遮挡；只能确认没有可见的伸手/接住姿态，不能证明物理上绝对未接触。
* reads: 0 []
* citations: 1 [{"kind": "final_answer_mention", "at_elapsed_s": null, "relation": null}]

## Vision tool sequence

* t=6.2s `video_open` (55.188s, 840 chars, error=False)
* t=61.3s `observation_goal` (0.015s, 538 chars, error=False)
* t=63.0s `catalog_search` (0.0s, 4777 chars, error=False)
* t=65.8s `source_resample` (0.329s, 1081 chars, error=False)
* t=69.2s `source_resample` (0.125s, 748 chars, error=False)
* t=76.0s `source_resample` (0.156s, 1177 chars, error=False)
* t=79.7s `source_resample` (0.109s, 830 chars, error=False)
* t=86.1s `source_resample` (0.156s, 1097 chars, error=False)
* t=91.0s `source_resample` (0.187s, 1059 chars, error=False)
* t=96.4s `observer_guide` (0.0s, 3569 chars, error=False)
* t=102.5s `observer_guide` (0.016s, 3302 chars, error=False)
* t=109.5s `evidence_view_pack` (0.594s, 3893 chars, error=False)
* t=123.7s `evidence_crop` (0.422s, 696 chars, error=False)
* t=124.1s `evidence_crop` (0.437s, 688 chars, error=False)
* t=137.6s `evidence_crop` (0.437s, 728 chars, error=False)
* t=138.0s `evidence_crop` (0.453s, 684 chars, error=False)
* t=151.9s `evidence_view_pack` (0.484s, 2646 chars, error=False)
* t=163.9s `evidence_crop` (0.422s, 703 chars, error=False)
* t=164.3s `evidence_crop` (0.437s, 672 chars, error=False)
* t=173.1s `evidence_crop` (0.422s, 698 chars, error=False)
* t=173.5s `evidence_crop` (0.453s, 694 chars, error=False)
* t=182.9s `evidence_crop` (0.406s, 680 chars, error=False)
* t=183.3s `evidence_crop` (0.422s, 647 chars, error=False)
* t=218.1s `source_resample` (0.141s, 1257 chars, error=False)
* t=218.2s `source_resample` (0.125s, 1208 chars, error=False)

## Final answer

说明：以下时间均为原片 source PTS（time_base=1/1000），画面为 658×480、总长约 6.943 秒，画面上下有黑边。结论依据实际收到的原图与放大裁切；括号内为对应命题和证据。

## 一、可直接复核的动作顺序

1. **约 0.570 秒：瓶子首次清晰入画。**  
   透明塑料水瓶带蓝色标签，位于画面中下部偏左；瓶口/上端在画面左侧的手边，瓶身向下延伸。0.770 秒时，瓶子明显悬在这只手的下方，长轴接近垂直。  
   （P01、P02；`ev-f1a1ed467251`、`ev-60eb991e4d67`，放大裁切 `derived-bef7a630…`、`derived-691a564f…`）

2. **0.770→1.338 秒：手把瓶子抬高。**  
   1.338 秒时，瓶体已升到人物脸/头高度，位于画面左侧手的上方，并出现运动模糊。  
   （P03；`ev-c15b83e26706`，裁切 `derived-631dc2e5…`）

3. **1.538 秒：释放迹象。**  
   画面左侧的手可见五指分开、掌心附近没有瓶体；瓶子只剩画面顶缘的一小段浅色模糊。到 1.705 秒，瓶子已不在画面中。  
   （P04；`ev-c18cec9edaca`，裁切 `derived-52fb668d…`）

4. **检查样本内的出画间隔：1.705–2.739 秒。**  
   在 1.705、1.905、2.005、2.072、2.138、2.272、2.405、2.572、2.706、2.739 秒的检查帧中，画面内都没有可辨认的瓶子或蓝色标签。  
   （P05；如 `ev-cf458a0e4633`、`ev-ff40784ac32b`、`ev-7f4bdbbcadfd`）

5. **2.806 秒起：从顶缘重新出现。**  
   2.806 秒时，画面顶缘中央、人物头顶上方出现浅色竖向模糊；2.973 秒已变成从头顶附近延伸到胸前的宽阔竖向拖影。3.273 秒时，瓶子的蓝色标签带出现在人物躯干前方，但仍有强烈模糊。  
   （P06–P08；`ev-0b15cecdba11`、`ev-144c72e3ca34`、`ev-dad4ee0e4cc9`）

6. **3.406 秒：可确认已经直立。**  
   “ICE MOUNTAIN”文字为正常左右方向，透明瓶肩/瓶颈位于标签上方，瓶体呈直立方向。  
   （P09；`ev-6af92f2cbd63`）

7. **3.807–6.910 秒：保持直立。**  
   在 3.807、4.407、5.041、5.675、6.309、6.910 秒的检查帧中，瓶子始终处于身体前方同一中下区域，标签高度和朝向基本一致，未见明显位移或转向。  
   （P16；`ev-53c5c2d5d8cb`、`ev-4872f15fec25`、`ev-6e9339d69828`、`ev-9f8f2efc0b94`、`ev-f83f71d99bf0`、`ev-c8398984d119`）

## 二、最后的可见状态与手—物关系

最后一帧 **6.910 秒**（源帧 207）：

- 瓶子**直立**，蓝色标签正面朝向镜头，位于人物身体前方中下区域；瓶体上端大致到腰/下胸位置。  
  （P10；`ev-c8398984d119`，裁切 `derived-0534cfc2…`）
- 瓶子的下部一直延伸到画面内容底边（约 y≈445），**瓶底落在画面外**；该边界处没有可见的瓶底轮廓、地面或台面接触线。  
  （P14；同一帧）
- 画面左侧的手垂在**瓶体左缘之外、髋部下方**；画面右侧的手垂在**瓶体右缘之外、髋部旁**。两手指向下方，没有可见手指包住或托住瓶体。  
  （P11、P12、P15；`ev-c8398984d119`，裁切 `derived-cf7d034c…`）

因此，末帧的可见关系是：**瓶子独立直立在前景/身体前方，两手在瓶外侧自然下垂，没有可见的握持或扶住动作**。

## 三、哪些是像素事实，哪些只是推断，哪些无法确认

### 可直接从像素确认

- 0.570–1.338 秒：瓶子由画面左侧的手从低处抬起，瓶体从手下方移到脸/头高度附近。
- 1.538 秒手已张开，1.705 秒起画面中没有瓶子。
- 2.806 秒顶缘再现，2.973 秒为明显下坠拖影，3.406 秒标签已正立，6.910 秒仍直立。
- 3.273 秒以后直至末帧，两侧手都垂在身体两侧/瓶体外侧，没有可见的接住或抓握形态。  
  （P13、P19；`ev-dad4ee0e4cc9`、`ev-6af92f2cbd63`、`ev-54aded1c8e8e`、`ev-c8398984d119`）
- 瓶底和任何支撑面都没有出现在画面里。

### 合理推断

- 把这些采样位置连起来，最自然的解释是：**手先把瓶子向上带起并释放，瓶子在画面上方离开视野，随后从同一顶缘区域下坠回画面**。这是轨迹推断，不是逐帧看到了完整抛物线。  
  （P05–P09、P18）
- 它在没有可见手接触的情况下停住，因此**很可能落在画面外的某个支撑面上**；但支撑面本身完全没被拍到，不能把“很可能”写成“已确认”。
- 返回的瓶子与先前瓶子外观、尺寸、蓝色标签和运动方向连续，**合理推断是同一只瓶子**；但仅凭这些像素不能排除剪辑或换瓶。

### 明确无法确认

1. **出画阶段的旋转和最高点**  
   1.705–2.739 秒的检查帧里没有瓶体；旋转圈数、最高点高度、是否完成一次完整翻转、横向位移都无法确认。不能因为片名或动作形态就断言“完成了一次 bottle flip”。  
   （P18；`ev-cf458a0e4633` 等）

2. **底部接触**  
   末帧瓶底在画面外，未见瓶底与地面/台面的接触线或接触瞬间；无法确认是否接触、何时接触、接触在何处。  
   （P14、P17；`ev-c8398984d119`）

3. **最终的物理原因**  
   无法判断直立是自然落稳、被画面外的手/物体扶正、落在隐形支撑物上，还是偶然稳定；画面也没有可量化的冲量、落地冲击或旋转数据。  
   （P17）

4. **被遮挡的微小手部接触**  
   可以确认“没有可见的抓握”，但不能绝对证明“物理上从未接触”。透明瓶身和身体遮挡仍可能遮住很小的接触面积。  
   （P15 的未知边界）

5. **支撑面的高度、材质与前后景深度**  
   由于机位低、取景紧且瓶底出框，无法从画面确定瓶子与人物、地面、台面的实际距离和支撑面高度。

## 四、对早先判断的修正

粗看 4.4 秒附近的帧时，瓶子在身前的形态容易让人以为它正被一只手/身体扶住。放大检查 5.041、6.309、6.910 秒后修正为：**两手分别在瓶体左右外侧自然下垂，没有可见的抓握；同时瓶底出框**。  
依据：`ev-c8398984d119`，放大裁切 `derived-cf7d034c…`；命题 P11、P12、P15。

**总的可复核结论：**该片段清楚展示的是一段“低位持瓶—抬升—画面上方出画—从顶缘回落—在身体前方直立停住”的可见过程；动作结束时瓶子直立、标签正面朝镜头，但底部和支撑面不可见，两侧手未可见抓握。因此，末帧的**直立状态**和**手在瓶外侧**是确认事实；**完整翻转、底部接触及其物理原因**则不能由原片确认。
