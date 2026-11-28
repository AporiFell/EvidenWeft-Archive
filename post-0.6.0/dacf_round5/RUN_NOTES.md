# Round 5 安装、验收和复现

当前独立安装件位于 `release-fixed/`，实测对照使用 `release/` 内首次同配置版本。两个包均自带源字节相同的 VisuReach 0.6.0 离线执行文件。正式桌面配置和原默认版本继续使用自己的入口和缓存。

Windows 本地可解包到一个新目录，再将 DSH/Cordis 入口设为其中 `package/transport.mjs`。若交由本地 npm 安装，可指向该 `.tgz`。由实验 runner 写出的 `profile.yml` 是实际执行的示例，须为新的本机实验替换源、计划、缓存和日志路径。可使用以下配置，其中计划和源内容 SHA 一致，FFmpeg/FFprobe 在 `PATH`，Python 带 NumPy、Pillow 和 OpenCV。

```yaml
- insert:
    - id: visureach-amr-research
      name: file:///D:/codex/p1-transition/dacf_round5/release-fixed/installed/package/transport.mjs
      config:
        arm: A2
        automaticPolicy: S0
        authorizedSource: D:/codex/p1-transition/dacf_round5/inputs/fixture/source.mp4
        planPath: D:/codex/p1-transition/dacf_round5/inputs/fixture/plan.json
        pythonPath: D:/codex/p1-transition/.venv/Scripts/python.exe
        cacheDir: D:/codex/p1-transition/dacf_round5/optional-user-cache
```

`amr_query` 按时间范围或 ID 返回目录和原图地址。`detail:"wave"` 使用既有波形，`detail:"links"` 使用既有联合索引。`amr_refine` 用 `mode:"time"` 给一个合法内部 PTS 或用真实中点，`mode:"space"` 给至少两个源 PTS 和原图 ROI，可指定 `crop_pts`。`evidence_routes` 额外接受 `amr_node_id`，其余查询语义不变。范围为秒，位置、准确取帧和 ROI 使用各原图 PTS/原图像素。遇未知 ID，用时间范围重新查。遇无效 PTS 或 ROI，按原图信息重新构造参数。对于留出不支持的局部配准保留未知。恢复步骤不限制原片直接回查。 [完整工具示例](TOOLS.md)

从项目目录运行。下列为依赖已就绪时的首次执行命令，输出目录须为空。原始运行的历史固定不覆盖。`preset` 真正调用旧 S0 或 S1 采样路由，插件安装时只显示停点提示。原生 DSH 的三种 runner 产生实际模型费用。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.setup
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.append_diagnostic
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.preset
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.preset --policy S1
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.reference_review
node dacf_round5/check.mjs
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.native
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.native_audit --label new-source-audit
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.native_engineering
.venv/Scripts/python.exe -B -X utf8 -m dacf_round5.native_transport
```

首轮对照使用 `r5.0` 冻结包。`r5.1` 唯一改动是对所有工具输出在 SDK 边界做 JSON 消毒，避免 `undefined` 让本来可用的结果整体被拒绝。完整底层计算和证据字段继续从既有结果库读取。修复后工程测试不混入自主观察比较。 [首次冻结](native/lock.json) · [修复包核验](release-fixed/verification.json)
