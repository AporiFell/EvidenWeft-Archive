# 离线整机验收复现

## 输入与记录分离

本轮使用真实视频、原生 DSH 工具和 `deepseek-account/deepseek-flash` 的 `max` 档。两臂的工作目录为空隔离目录，系统文件、shell、web 和 workflow 工具关闭。正式模型只收到同一中性路径、公开问题和两轮相同提示。答案键、分数和其他臂的输出不发送到 DSH。模型可自主终止或请求额外时间窗。每臂新开会话，执行顺序在预测前锁定。独立核验模型端 SDK 收图及后继回应，并从磁盘验证原片、附件 SHA 和像素。

- 历史 PPT 和笔记本直接复制用户素材 `5.mkv`、`6.mp4`，字节保持一致。独立源是 W3C 分发的 Blender《Sintel》动画预告，通过完整解码与历史哈希查重后以 `inputs/fresh03.mp4` 进入两臂。用户撤回的 SHA 不在输入列表中。[W3C 分发源](http[local path])
- 独立源导入筛查保留原先失败。OpenCV AVI 视频轨有缺 PTS，音轨有解码错误；MDN 兔子、用户素材 `8.mp4`、Intel 瓶子素材在历史中查到，移出新片组；Wikimedia 请求返回 429。筛查和公开角色锁在正式模型运行前完成。
- 工程 OCR/ASR 使用控件素材，复用真实画面和公开讲话音轨。字幕是故意加注的检查串，用于验证插件将音轨、字幕和图像分开。FFmpeg Whisper 的 model 使用官方 tiny.en-q5_1，下载时匹配官方 SHA‑1，工具也记录本地 SHA‑256。[whisper.cpp 模型](http[local path]) · [公开音频测试片](http[local path])
- VFR 测试从保留的兔子视频选择非等间隔真实帧编码。用 FFprobe 对照工具输出八幅图的原 PTS。这个工程素材未算进独立新视频。
- 旧回归的原素材已改名，初次跑 136 项时有 1 项找不到文件。以同 SHA 的 `12.mp4` 注入测试读取路径后，完整 136 项通过。冻结源、原回归文件和既有历史产物都保留。

## 命令

在 `[local path]` 运行。现有结果下运行对照脚本会复用已完成的 `attempt_1`。只有明确增加 `--attempt` 才启动另一组会话。远端模型响应可能变化。

```powershell
node plugin_integration_20261124/acceptance.mjs
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.historical_regression --relocated-source '[local path]
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.dsh_compare --workers 4
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.session_audit
```

`dsh_compare.py` 直接加载两版 node Cordis 模块。原生 SDK 的 `tool/call`、`tool/result` 和 `assistant/message` 构成正式收图链。日志中输出用户可见回答、参数、收据、路线和费用，模型内部推理文本不作为研究材料。图像服务有进一步的 provider 侧处理，provider 网络请求字节未纳入独立审计。

## 安装与恢复

产物用 `npm.cmd pack --json --pack-destination <release>` 打包，再解包校验冻结的 178 个文件。新版目录为 `[local path]`。原生 DSH SDK 从这个安装路径再次启动并实际读取变帧率视频。桌面配置以带唯一 BEGIN/END 标记的增量停用旧入口并插入新版，保留两套包及历史缓存。Cordis 合并在隔离 profile 验证。桌面 DSH 由 Electron 管理，CLI 不能从外部启动该 profile。本轮未重启正在运行的桌面进程；下次配置加载启用已安装的新版。需要恢复时移除这段增量，旧 workspace 与包路径仍可用。单项功能开关见安装包 `docs/INTEGRATION.md`。

[工程验收结果](engineering-hAt6co/result.json) · [历史回归原日志](regression.log) · [同哈希重跑日志](regression_relocated.log) · [安装记录](release/installation_receipt.json) · [装机原生 DSH 烟测](release/loaded_sdk/result.json) · [整机配置锁](comparison_lock.json)
