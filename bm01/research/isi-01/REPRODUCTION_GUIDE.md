# ISI-01 · 从 GitHub 复现

使用独立目录。至少需要 Git、Python 3.12、Node.js 24、npm、FFmpeg/FFprobe（含 libx264）和 tar。标定环境为 Debian 13 x86-64、Python 3.12.14、Node 24.22.3 与 FFmpeg 7.1.5。可选 Tesseract 提供 Linux OCR；历史 Windows OCR 的引擎及返回不在该对照内。输入均来自 GitHub 安装或公开依赖注册表。Linux 与历史 Windows 的计时各自解释。

## 固定源码及安装

以下在一个新空目录执行。研究归档为 `research/isi-01-independent-system` 分支。本指南所在的报告提交可用于固定研究归档自身；其父基线提交为 `0041538661696e47d71f656ac6b0028eb3f8d61c`。

```bash
git clone --depth 1 --branch handoff/so02-codex-research https://github.com/AporiFell/dsh-visureach.git handoff
git -C handoff switch --detach 7d84674f9ed20eff45256ef027ad185e8dfa897d
git clone --depth 1 --branch checkpoint-03-spatial-demand-candidate https://github.com/AporiFell/dsh-visureach.git dsh-visureach
git -C dsh-visureach switch --detach cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a
git clone --depth 1 --branch checkpoint-03-spatial-demand-candidate https://github.com/AporiFell/EvidenWeft.git
git -C EvidenWeft switch --detach dc61f595626f8285dc757536d4e5f46039d4b161
git clone --depth 1 --branch checkpoint-03-spatial-demand-candidate https://github.com/AporiFell/PrediLoom.git
git -C PrediLoom switch --detach 9e212088c930bce2e02d24ef74dbc337ab0a0726
git clone --depth 2 --branch research/isi-01-independent-system https://github.com/AporiFell/EvidenWeft-Archive.git
git clone --depth 1 --branch research/isi-01-trigger-projection https://github.com/AporiFell/dsh-visureach.git visureach-prototype
git -C visureach-prototype switch --detach 1d7f13f06ef7a2fa40e325dd0b92b226430a46af

python3.12 -m venv .venv
PY="$PWD/.venv/bin/python"
unset EVIDENWEFT_PATH EVIDENWEFT_VISUREACH_RUNTIME PREDILOOM_PATH PYTHONPATH
"$PY" -m pip install numpy==2.5.5 opencv-python-headless==5.1.0.95 pillow==13.0.0 ./EvidenWeft ./PrediLoom

mkdir -p pack/base pack/prototype installed prototype measurements
npm pack --pack-destination "$PWD/pack/base" ./dsh-visureach/video_observer_offline060
npm pack --pack-destination "$PWD/pack/prototype" ./visureach-prototype/video_observer_offline060
tar -xzf pack/base/local-dsh-video-observer-0.7.0-rc.2.tgz -C installed
tar -xzf pack/prototype/local-dsh-video-observer-0.7.0-rc.2.tgz -C prototype
ENTRY="$PWD/installed/package/mcp_stdio.js"
PROTOTYPE="$PWD/prototype/package/mcp_stdio.js"
TOOLS="$PWD/EvidenWeft-Archive/bm01/research/isi-01/tools"
```

历史 Windows wheel 和 tarball 的哈希是原归档安装包身份。该流程从固定源码生成 Linux 安装包。研究报告记录本次运行的包版本和运行时内容签名。Git 注解 tag 以 `^{commit}` 解引用。

## 溯源与回归

```bash
"$PY" "$TOOLS/verify_inputs.py" --workspace . --entry "$ENTRY" --out measurements/provenance.json
"$PY" EvidenWeft-Archive/bm01/tools/verify_corpus_integrity.py
EVIDENWEFT_VISUREACH_RUNTIME="$PWD/installed/package" \
  "$PY" -m unittest discover -s EvidenWeft/tests -p 'test_*.py' -v
PYTHONPATH="$PWD/PrediLoom" \
  "$PY" -m unittest discover -s PrediLoom/tests -p 'test_*.py' -v
node dsh-visureach/video_observer_offline060/verify_ic01.mjs "$PWD/measurements/verify-ic01" "$PY"
```

分别执行上面的回归命令。冻结 Node 自带脚本在静态工具数的旧断言处失败（预期 40，实际 42）。报告保留此结果。独立 MCP 握手、42 工具枚举与完整静态调用在以下重放和控制工具中执行。Python 两个套件分别使用安装后的 VisuReach 运行时和 PrediLoom 仓库里的历史测试辅助模块。

冻结 Node 脚本的计数诊断可用临时副本复现。以下仅更新测试的工具数期望，运行代码使用固定源码。

```bash
cp -a dsh-visureach/video_observer_offline060 measurements/node-count-diagnostic
sed -i \
  -e 's/visible(staticAgent).size, 40,/visible(staticAgent).size, 42,/' \
  -e 's/all 40 IC-01/all 42 IC-01/' \
  -e 's/result.tools.length, 40)/result.tools.length, 42)/' \
  measurements/node-count-diagnostic/verify_ic01.mjs
node measurements/node-count-diagnostic/verify_ic01.mjs "$PWD/measurements/verify-count" "$PY"
```

## 清洗收据重放与控制

```bash
"$PY" "$TOOLS/replay.py" --entry "$ENTRY" --python "$PY" --out measurements/linux_replay.json

for suite in controls t08 t12; do
  "$PY" "$TOOLS/experiments.py" --entry "$ENTRY" --prototype "$PROTOTYPE" \
    --python "$PY" --suite "$suite" --out "measurements/$suite.json"
done
```

重放默认处理六个历史任务的清洗调用列表。T02、T07a、T08、T12 可只用 GitHub 素材运行。T09、T11 会明确标记为缺少 M09。T08 轮转使用数 GiB 的临时空间，`TMPDIR` 可指向用户拥有的空目录。完整重放与 T08/T12 各对照依机器资源可耗时数分钟。成对计时使用单工作负载，避免并行跑回归或转码。每条轨迹新建会话和应用缓存，退出自动删除临时文件。报告只写工具状态、计时、栅格和收据摘要，以及比较哈希。

若已获得归档声明的 M09 许可来源及相同 SHA-256，可显式传入 `--external-m09 /path/to/Water_bottle_flipping.webm`。GitHub 复现流程无需此素材。运行时没有 DSH 的模型 provider，stdio 仅调用冻结工具，未加载任何模型资产。历史提示和请求按归档内容驱动工具，统计结果不生成任何新的 Agent 理解评价。
