# 0.4.0 复现和部署

当前默认桌面配置仍为 0.3.0。0.4.0 安装在独立目录 `[local path]`。隔离 Electron、原生 DSH SDK、独立 MCP 的检验都载入了这个安装入口。`release/desktop-0.4.0.patch.yml` 是为这台机器准备的切换配置，留在发布目录供选用。0.3.0 冻结目录同时保留版本包以及原始桌面配置。

在 `[local path]` 使用原有 Python 环境运行。0.4.0 共享原 FFmpeg/FFprobe、OpenCV、Pillow、NumPy 和 Node 运行时。MCP 模式启动须给本地受信配置和允许打开的目录列表。可选 OCR、ASR、CLIP 资产在配置中独立绑定；它们不可用时结论类型和原图读取分别处理。候选运行包在正式新版实测前已锁定。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.prepare
npm pack ./video_observer_v040 --pack-destination plugin_v040/release
node plugin_v040/acceptance.mjs '[local path]
node plugin_next/acceptance.mjs '[local path]
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.mcp_acceptance --attempt 2
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.mcp_acceptance --long --attempt 2
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.motion_acceptance
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.ab_acceptance
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.historical_regression --relocated-source '[local path]
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.run --arm base --workers 4
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.run --arm new --workers 4
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.run --arm new --case scene01.mp4 --rep 2 --attempt 2
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.run --arm new --case scene01.mp4 --rep 2 --attempt 3
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.run --arm new --case scene01.mp4 --rep 2 --attempt 4
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.evaluate
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.review_sheet
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.holdout_overlay
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.finalize
.venv/Scripts/python.exe -B -X utf8 -m plugin_v040.isolated_read --source plugin_v040/inputs/scene04.mp4 --frame 0 --frame 350 --out plugin_v040/isolated_retest
```

正式对照默认读取相同编号的持久记录；复测另用新的正整数 `--attempt`，保全第一次的成功和失败。测试驱动使用独立会话和缓存；回查的所有原图从实际原片获得。补充工程实验只用合法可访问的本机源，用户已撤回文件的哈希仍在拒绝策略中。模型 token、特别是 cache-read，不直接等于实际账单，收费金额没有独立读取。

[0.4.0 安装包](release/local-dsh-video-observer-0.4.0.tgz) · [接口说明](../video_observer_v040/docs/V040.md) · [本机依赖版本](release/dependency_versions.json) · [安装与桌面记录](release/deployment.json) · [运行清单](run_manifest.json)
