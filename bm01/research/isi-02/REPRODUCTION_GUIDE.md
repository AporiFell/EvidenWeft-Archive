# ISI-02 · GitHub 复现

使用新建 Linux 目录。需要 Git、Python 3.12、Node 24、npm、tar、FFmpeg/FFprobe（libx264 与 FFV1）和 Linux `/proc`。本轮使用 Debian 13 x86-64、Python 3.12.14、Node 24.22.3、FFmpeg 7.1.5、2 核 cgroup CPU 配额和 8 GiB cgroup 内存上限。公开 replay 的源和轨迹来自固定归档。可选 Tesseract 可启用同一 Linux OCR 路径。

## 获取版本与安装

```bash
git clone --depth 2 --branch research/isi-02-dependencies https://github.com/AporiFell/EvidenWeft-Archive.git Archive
git clone --depth 1 --branch checkpoint-03-spatial-demand-candidate https://github.com/AporiFell/dsh-visureach.git VisuReach
git clone --depth 4 --branch research/isi-02-evidence-dependencies https://github.com/AporiFell/dsh-visureach.git Prototype
git clone --depth 1 --branch checkpoint-03-spatial-demand-candidate https://github.com/AporiFell/EvidenWeft.git EvidenWeftBase
git clone --depth 1 --branch research/isi-02-window-features https://github.com/AporiFell/EvidenWeft.git EvidenWeft
git clone --depth 1 --branch checkpoint-03-spatial-demand-candidate https://github.com/AporiFell/PrediLoom.git PrediLoom

git -C VisuReach switch --detach cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a
git -C Prototype switch --detach b7db8bb842ba49e915b7f39585f8be0551b5336f
git -C EvidenWeftBase switch --detach dc61f595626f8285dc757536d4e5f46039d4b161
git -C EvidenWeft switch --detach 99541c4699c34150ff4d02961aa16874b44f88a3
git -C PrediLoom switch --detach 9e212088c930bce2e02d24ef74dbc337ab0a0726
git -C Archive merge-base --is-ancestor f9b1bebb77f4d51244acc447930f64b4656a00b1 HEAD

unset PYTHONPATH EVIDENWEFT_PATH EVIDENWEFT_VISUREACH_RUNTIME PREDILOOM_PATH
python3.12 -m venv .venv
python3.12 -m venv .venv-engineering
PY="$PWD/.venv/bin/python"
EPY="$PWD/.venv-engineering/bin/python"
"$PY" -m pip install numpy==2.5.5 opencv-python-headless==5.1.0.95 pillow==13.0.0 ./EvidenWeftBase ./PrediLoom
"$EPY" -m pip install numpy==2.5.5 opencv-python-headless==5.1.0.95 pillow==13.0.0 ./EvidenWeft ./PrediLoom

mkdir -p projection-installed engineering-src pack/base pack/engine pack/contract
mkdir -p baseline-installed engineering-installed contract-installed measurements
git -C Prototype archive 1d7f13f06ef7a2fa40e325dd0b92b226430a46af video_observer_offline060 | tar -x -C projection-installed
git -C Prototype archive 234240c68a0c9781861ef78fa50661946390dd54 video_observer_offline060 | tar -x -C engineering-src
npm pack --pack-destination "$PWD/pack/base" ./VisuReach/video_observer_offline060
npm pack --pack-destination "$PWD/pack/engine" ./engineering-src/video_observer_offline060
npm pack --pack-destination "$PWD/pack/contract" ./Prototype/video_observer_offline060
tar -xzf pack/base/local-dsh-video-observer-0.7.0-rc.2.tgz -C baseline-installed
tar -xzf pack/engine/local-dsh-video-observer-0.7.0-rc.2.tgz -C engineering-installed
tar -xzf pack/contract/local-dsh-video-observer-0.7.0-rc.2.tgz -C contract-installed

BASE="$PWD/baseline-installed/package/mcp_stdio.js"
ENGINE="$PWD/engineering-installed/package/mcp_stdio.js"
CONTRACT="$PWD/contract-installed/package/mcp_stdio.js"
PROJECTION="$PWD/projection-installed/video_observer_offline060/mcp_stdio.js"
TOOLS="$PWD/Archive/bm01/research/isi-02/tools"
export PYTHONDONTWRITEBYTECODE=1
```

用收到的固定归档提交替换研究分支头可锁定本报告。安装到独立虚拟环境保证公平比较。安装包不包含模型 provider。推荐在独立机器顺序执行下节计时，各臂清空应用缓存，保留默认 OS 页缓存。预留数 GiB 临时空间，尤其是 T08。

## 工具重放及复核

```bash
"$PY" Archive/bm01/tools/verify_corpus_integrity.py
"$PY" "$TOOLS/telemetry.py" --entry "$BASE" --python "$PY" --out measurements/baseline
"$PY" "$TOOLS/telemetry.py" --entry "$ENGINE" --python "$EPY" --out measurements/engineering --feature-storage zlib --lazy-trigger-rasters
"$PY" "$TOOLS/compare.py" --baseline measurements/baseline --engineering measurements/engineering --out measurements/replay_parity.json

"$PY" "$TOOLS/telemetry.py" --entry "$ENGINE" --python "$EPY" --out measurements/eager_features_t08 \
  --feature-storage zlib --tasks T08 --limit 8
"$PY" "$TOOLS/telemetry.py" --entry "$ENGINE" --python "$EPY" --out measurements/json_features_t12 \
  --feature-storage json --tasks T12

"$PY" "$TOOLS/controls.py" --base "$BASE" --prototype "$PROJECTION" --engineering "$ENGINE" \
  --python "$PY" --engine-python "$EPY" --out measurements/projection_controls.json
"$PY" "$TOOLS/contracts.py" --entry "$CONTRACT" --python "$EPY" --out measurements/contract_controls.json

EVIDENWEFT_VISUREACH_RUNTIME="$PWD/contract-installed/package" "$EPY" -m unittest discover -s EvidenWeft/tests -p 'test_*.py' -v
PYTHONPATH="$PWD/PrediLoom" "$PY" -m unittest discover -s PrediLoom/tests -p 'test_*.py' -v
```

Node 宿主模拟与 MCP 回归使用 [ISI-01 指南](../isi-01/REPRODUCTION_GUIDE.md) 中的临时计数诊断。对 `Prototype` 的源码副本运行，解释器用 `EPY`。冻结验收脚本中的 40 工具断言需在临时副本改成实测的 42。

`telemetry.py` 扩展已有清洗收据重放器。使用 `python -m gzip -d` 可展开逐调用响应。实体文件路径、临时句柄和直接回显的旧 Agent 文本按归档规则规范化或只留哈希。其他逐调用字段可以从文件复算。损坏测试在临时缓存副本进行，已归档的源素材始终按 SHA 验证。T09/T11 可在另行获得正确 M09 SHA 时使用 `--external-m09`。默认流程只依赖 GitHub 的素材。
