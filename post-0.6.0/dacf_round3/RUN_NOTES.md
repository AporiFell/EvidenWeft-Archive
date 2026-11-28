# DACF 第三轮复现与查询

从 `D:/codex/p1-transition` 运行。保留 `dacf_round3/lock.json`、`sealed_inputs/`、VisuReach 0.6.0 冻结包、前两轮结果、Python 环境、FFmpeg、OpenCV 和本地 ONNX CLIP。原始首次索引及 5 FPS 栅格会被复用。整机实验需要本机保留的原视频。

以下各输出参数使用新目录。`setup.py` 只在最初冻结时运行一次。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.run --out dacf_round3/reproduction
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.tree --run dacf_round3/reproduction --tree-name tree-v2.json
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.score --run dacf_round3/reproduction --out dacf_round3/review_copy
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.render --run dacf_round3/reproduction --review dacf_round3/review_copy --out dacf_round3/figures_copy
```

按已保存节点 ID 取原图索引、时基、未知范围和子节点。该查询无需解码原视频。可独立请求该节点的真实时间细化或 ROI 细化。空间细化二次查询使用 `--overlay` 加入该次新增子节点，裁切附原图父根。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.tree --run dacf_round3/run --tree-name tree-v2.json --case doorway --node rg0030 --out dacf_round3/query_copy.json
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.tree --run dacf_round3/run --tree-name tree-v2.json --case doorway --node rg0030 --temporal --out dacf_round3/temporal_copy
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.tree --run dacf_round3/run --tree-name tree-v2.json --case new_laptop --node source --spatial 70 470 590 600 --pts 49152 61440 73728 --out dacf_round3/spatial_copy
.venv/Scripts/python.exe -B -X utf8 -m dacf_round3.tree --run dacf_round3/run --tree-name tree-v2.json --case new_laptop --node source/roi2 --overlay dacf_round3/spatial_copy/spatial.json --crop-pts 61440 --out dacf_round3/roi_copy.json
```

原运行的 `audit` 对树、历史图的非层级证据链接、原图和裁切做核验。`common_axis` 只用于预测后的共同测量轴。两者默认写入尚不存在的原运行审计路径。已有输出时直接查审计结果。预测的所有源读取保留精确 PTS 和收据。全片顺序解码仅在独立 RGB 核验中执行和计时。

[冻结协议](protocol.json) · [冻结锁](lock.json) · [源与树验收](validation.json) · [逐片评分](evaluation/summary.json)
