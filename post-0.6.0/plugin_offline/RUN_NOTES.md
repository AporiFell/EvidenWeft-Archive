# 离线 0.6.0 安装和复现

从 `D:/codex/p1-transition` 执行。0.5.0 使用原缓存和原安装路径。0.6.0 本机独立安装目录为 `D:/LLM/dsh-video-observer-0.6.0`。在其他电脑把 tar 包解开到新目录，再将 Cordis 的入口指向其中的 `index.js`，配置 Python、FFmpeg 和可选资源路径。实际验收系统为 Windows。 

```powershell
node plugin_offline/check_links.mjs 'D:/LLM/dsh-video-observer-0.6.0/index.js'
node plugin_v050/accept_guides.mjs 'D:/LLM/dsh-video-observer-0.6.0/index.js'
node plugin_next/acceptance.mjs 'D:/LLM/dsh-video-observer-0.6.0/index.js'
.venv/Scripts/python.exe -B -X utf8 plugin_offline/check_dimensions.py '<local-user>/Desktop/视觉插件/素材/12.mp4' plugin_offline/dimension-retest
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.historical_regression --relocated-source '<local-user>/Desktop/视觉插件/素材/12.mp4'
.venv/Scripts/python.exe -B -X utf8 -m plugin_offline.check_native
.venv/Scripts/python.exe -B -X utf8 plugin_offline/audit_native.py plugin_offline/native-i3ykv0ou
```

六维检验需要已封存的 `plugin_offline/motion-source/manifest.json` 和相同字节的源视频。原生 DSH 每次创建独立会话，会产生真实调用成本。原始结果和脱敏事件放在本轮独立运行目录。答案键和旧运行不在预测工作目录。0.5.0 实验、暂停的实时树和本轮离线结果路径分别登记在保全文件和运行清单。

[安装清单](release/verification.json) · [可选桌面补丁](release/desktop-0.6.0.patch.yml) · [保全](preservation.json) · [运行清单](run_manifest.json)
