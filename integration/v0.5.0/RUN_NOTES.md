# 0.5.0 安装、复现和原始记录

已安装版本位于 `[local path]`，在独立 Electron 用户目录验证载入。默认桌面配置在本次工作保持原设置。安装包用 `tar -xf package.tgz -C <new-directory> --strip-components=1` 解包。另附本机可选 desktop patch。跨平台需配置各自的 Node SQLite、Python 与 FFmpeg/FFprobe，当前真实验收在 Windows。

在 `[local path]` 下运行下列命令。异步对照遵循预锁种子，其他版本入口来自独立冻结目录；预测没有访问旧输出、答案或其他对照。实时与离线用不同工具注册表、不同缓存、不同任务及独立日志。

```powershell
node plugin_v050/accept_guides.mjs '[local path]
node plugin_next/acceptance.mjs '[local path]
.venv/Scripts/python.exe -B -X utf8 -m plugin_v050.check_offline
.venv/Scripts/python.exe -B -X utf8 -m plugin_v050.check_live --out plugin_v050/live_retest
node plugin_v050/check_viewer.mjs plugin_v050/offline-acceptance-xdpzpcrk
node plugin_v050/summarize_tools.mjs
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.historical_regression --relocated-source '[local path]
.venv/Scripts/python.exe -B -X utf8 -m plugin_v050.run
.venv/Scripts/python.exe -B -X utf8 -m plugin_v050.evaluate
.venv/Scripts/python.exe -B -X utf8 -m plugin_v050.run_live
.venv/Scripts/python.exe -B -X utf8 -m plugin_v050.finalize
```

离线默认重用同一 `attempt` 已存在结果。复测单个条件传 `--arm v05 --case scene01.mp4 --attempt 2`，历史首次结果保持不动。实时原生实测的驱动以 `dsh_live` 为独立运行目录，首次日志应在复测前完整封存。费用按已返回的 Provider 计数、工具文字、实收图和耗时记录，未读取实际账户账单。客户端缺失的统计字段保留为缺失。

[安装包](release/local-dsh-video-observer-0.5.0.tgz) · [本机可选配置](release/desktop-0.5.0.patch.yml) · [使用说明](../video_observer_v050/docs/V050.md) · [预锁协议](protocol_lock.json) · [实时实验](LIVE_REPORT.md)
