# DACF 第二轮 · 复现与按需回查

从 `D:/codex/p1-transition` 运行。依赖原项目 Python、OpenCV、Pillow、FFmpeg/FFprobe、冻结的本机 CLIP 视觉模型、ONNX Runtime 及绘图用 matplotlib。下列命令在指定新目录复跑冻结输入及规则，保留本次原始产物。候选池、旧选帧目录、源视频及旧曲线均按哈希校验。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.reproduce --out dacf_round2_replay_copy
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.signal_review --run dacf_round2_replay_copy --out dacf_round2_replay_copy/evaluation/signal_diagnostics.json
```

首次建立实验目录时执行了以下步骤。原始场次已经存在时，使用上面的复跑入口。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.independent_inputs
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.frozen_inputs --index
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.frozen_inputs
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.investigate replay
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.run_independent
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.evaluate
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.check_contracts
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.verify_round2
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.render
```

评分角色仅供评估器使用。独立命令开辟自己的输出目录，使用原锁、原预测入口及原协议。评分中按需回源保留该区间原生时间基、PTS 和 RGB 哈希，粗池中点与等量均匀是辅助看图对照。

可直接按调查 ID 回源，或自选合法开始与结束时间及密度。默认包括所选范围的全部实际帧。下面两例都是本地命令，不会调用模型或进行发送。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.reread doorway --region rg0030 --fps 12 --out dacf_round2/local_reread_copy
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.reread doorway --start 10 --end 12.5 --out dacf_round2/local_source_span
```

首次原生 DSH 小样本使用 `dacf_round2.agent_probe`，随后使用 `dacf_round2.retry_probe` 作一次调用端恢复验证。这两个入口的输出目录为新建目录，运行会产生模型费用。无需再次调用模型即可按另一文件名复核现有原图附件与用量。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round2.probe_verify audit_recheck.json
```

[实验锁](lock.json) · [运行清单](run_manifest.json) · [源证据核验](verification.json)
