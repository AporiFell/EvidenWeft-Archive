# DACF-AMR 第四轮运行记录与操作

从 `D:/codex/p1-transition` 使用项目的 Python、OpenCV、FFmpeg 和冻结 CLIP 资源。命令生成原始目录，已有场次应保留。复跑可在含相同冻结树、候选与源路径的独立副本中执行。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round4.offline --seal
.venv/Scripts/python.exe -B -X utf8 -m dacf_round4.offline
.venv/Scripts/python.exe -B -X utf8 -m dacf_round4.evaluate
.venv/Scripts/python.exe -B -X utf8 -m dacf_round4.scales
.venv/Scripts/python.exe -B -X utf8 -m dacf_round4.figures
.venv/Scripts/python.exe -B -X utf8 -m dacf_round4.agent --prepare
node dacf_round4/check_tools.mjs
node dacf_round4/index_benchmark.mjs
```

原生会话使用 `dacf_round4.agent`。S2 单独试探使用 `dacf_round4.extra_s2`，纯传输修复使用 `dacf_round4.repair_native`。三种入口均会产生真实 DSH 费用。运行结束用 `dacf_round4.agent_audit` 对照实际原视频和 SDK 事件，指定一个未使用的 `--prefix` 保存新审计。

后续独立宿主可将入口接到 `transport_repair/probe.mjs`，并将 `regionPlan` 指向 `agent/regions_scope_corrected.json`。前者已在原生 DSH 验证图像输出，后者区分配对叶的停点和全片节点的未评状态。第一个原生对照仍使用其各自锁定的原始文件，根节点显示修正未回写。

## 工具使用示例

- `amr_query({start:4.3,end:4.7})` 查看这个时间范围的已有节点。`detail:"guide"` 可查参数和边界。
- `amr_query({node_id:"rg0010",detail:"node"})` 查节点状态、已登记的原图 PTS、未知区间和子节点。`detail:"proof"` 查可用计算和应用域。
- `amr_refine({node_id:"rg0010",mode:"time"})` 从原片取得真实内部 PTS 并测两边，加两个可回查的子节点。原图可通过 `delivery_request` 在同一源上直接读取。
- `amr_refine({node_id:"source",mode:"space",pts:[2800,2900,3100],native_xywh:[790,140,340,260],crop_pts:2800})` 用真实 PTS 对给定原图 ROI 细化，依留出结果给二维映射或未知，可附原始尺寸裁切。裁切附源根、PTS、矩形及哈希。
- `investigation_regions({start:4.3,end:4.7})` 是扁平对照。可指定一样的节点 ID 查同底层原图。它没有可请求的细化动作，直接回源仍可用任意合法范围。

实际 PTS 及节点随视频变化。遇到未知 ID 时先按时窗查现有节点。空间参数要求至少两个可用 PTS 及合法原图矩形。无内部帧时换更宽节点，或使用独立的 `source_resample`。自动策略停止后，上述查询和原片工具仍可用。
