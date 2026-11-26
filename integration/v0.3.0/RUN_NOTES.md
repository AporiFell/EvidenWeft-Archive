# 实测与复现

目录 `[local path]`。工程版 `[local path]`，安装版 `[local path]`。两版正式对照均原生 DSH `deepseek-account/deepseek-flash`、`max`，保持 5 FPS 的候选提名基础。每片/版本有两次独立会话，每会话采集首轮和自主复查轮。预测只收中性视频路径和公开问题；历史实验、私有参考及独立审核结果未发给模型。远端模型、服务载荷与回答非确定。正式环境禁用了 shell、文件读取、网页和 workflow 等无关工具。

`scene01.mp4` 和 `scene03.mp4` 是两支新自制的原始源，均明确标为受控素材。`scene02.mp4` 来自 W3C 的独立时钟测试原片，截取前 34 秒并重新编码；实验工具 PTS 是这份实际输入的 PTS。尝试的另外三支公开片下载未完成，留在 intake 管理，未进入试验。[W3C 原片](http[local path])

初始两片的预测前规则和 E0 在 `protocol_lock.json`。初检发现多个首轮触顶后，另锁和运行 `scene03.mp4`，两个短事件均位于 5 FPS 粗采样之间；初次结果保留，追加片不反写规则。初始库的基线先起、新版后起，补充片交错启动，这不是完全随机盲评。独立评分区分真实看到的图、回答正角色、疑问记录，以及研究层面对语义支持的复核。

```powershell
node plugin_next/acceptance.mjs
node plugin_next/acceptance.mjs '[local path]
node plugin_next/replay_crops.mjs
node plugin_next/compact_ab.mjs
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.fixtures
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.run --arm base --workers 4
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.run --arm new --workers 4
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.heldout
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.evaluate
node plugin_next/fair_tools.mjs
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.fair_score
.venv/Scripts/python.exe -B -X utf8 -m plugin_next.review_sheet
.venv/Scripts/python.exe -B -X utf8 -m plugin_integration_20261124.historical_regression --relocated-source '[local path]
```

补充片新版重复 1 首次超时。下列命令以新会话继续同一条件，只提高技术等待时长。输出保存为 `rep1_attempt2`。预测的输入、观察任务、模型、推理档和权限均沿用。

```powershell
@'
import p224_research.agent as transport
from plugin_next import heldout, run
transport.WATCHDOG = 720
run.PROTOCOL['tasks']['scene03.mp4'] = heldout.PUBLIC
run.one(('new', 'scene03.mp4', 1, 2))
'@ | .venv/Scripts/python.exe -B -X utf8 -
```

重跑默认复用该条件已有的尝试编号；开展真正的新试验时使用新的编号及输出目录。PNG 原图、派生图及源 PTS 的核验来自 SDK 原生消息后继响应、附件存储和独立 FFmpeg 重解码。Provider 内部在线编码没有独立取证。离线等量对照实际生成原图和时间戳，完全隔离于 DSH 预测。所有会话配对、锁文件和缓存复核见运行清单。[运行清单](run_manifest.json)
