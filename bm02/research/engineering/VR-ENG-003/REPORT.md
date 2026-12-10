# VR-ENG-003 · M01 的 D2 配准复用迁移

2026-12-10 19:41 UTC 窗口第 2 轮。归档研究分支起点与 VR-ENG-002 完成状态一致。BM02-01 C 产品锁与 T08 所用三仓 SHA 一致。候选研究分支仍指向 87f41cc242458f422821e18de9f971d0205e07cc。

公开 BM02-01 的 T12/M01 C R1 是独立历史路径。第 31 号先对状态指示区域查 D2，第 38 号全局 D2，第 70/72 号对其他 ROI 查 D2。由于 M01 只有 24 秒，先行局部调用可能已为同一支撑窗生成配准。实验分别检查新路径实际读取全局特征，以及是否真的减少计算。素材是公开原始 M01 合成控制片。历史轨迹来自正式收据，本轮测量通过冻结 Linux MCP 产品离线重放。

## 输入与执行

- 固定 EWA e78cdabf09af45101ff4cc1f4b5b4337db8edf12 的 BM02-01 C 实验锁与净化收据，匹配真实历史运行 `T12_m01_open_observation__C__R1`。M01 原片 SHA-256 为 `35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1`，1280 × 720、24 秒、600 帧。EvidenWeft 以 `323df66` 为基线、`87f41cc` 为候选，VisuReach `6466eeb` 和 PrediLoom `9e21208` 两臂相同。 [版本锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/EXPERIMENT_LOCK.json) · [公开收据](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/observations/bm02_01_27_receipts_sanitized.json) · [素材清单](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/MANIFEST.json)
- Linux 静态产品入口 `mcp_stdio.js`，每臂独立冷应用缓存，操作系统页缓存自然，串行运行。两个路径各两组，首组基线先跑，复测候选先跑。环境为 Linux 6.18.64、Intel Xeon Platinum 8573C、2 核 CPU 配额和 8 GiB 内存上限，Node 24.22.3、Python 3.12.14、FFmpeg 7.1.5、NumPy 2.5.5、OpenCV 5.0.0、Pillow 13.0.0。采用原入口的目的门禁、原始证据交付和冻结 zlib 选项。
- 墙钟为逐工具请求到解析响应的合计。CPU 为 Linux 进程树 ticks 差。峰值为约 50 ms 采样的进程树 RSS，可能重复共享页或漏短峰。缓存字节为每臂进程退出后的实测文件总量。配准命中以请求落盘计数核对，候选实际读取全局特征以 `window-features.json` 中的 motion hit 核验。全局第 38 号调用使用窗级 motion miss 与 compute 耗时表征，ROI 配准计数无需为该全局调用赋值。
- 完整历史序列保留 19 个调用。五个历史裁剪重绑定到当前会话已交付的 0/8000 PTS，来自公开裁剪理由及其共享父 ID。工程覆盖对照采用同一收据的事件 14、16、38、31、40，先做全局 D2，再做原历史 4–14 秒局部请求，最后请求同一批边界原图。该顺序由研究客户端指定。

## 结果

**VERIFIED_IMPROVEMENT** 限于工程对照中已有全局 motion、尚无 ROI 配准副本的情况。M01 的公开历史顺序也实际触发了新读取路径，但已有 ROI 缓存吸收了原本可省的重复计算。

| 两组冷启动数值范围，基线 → 候选 | 历史路径 | 全局优先工程对照 |
|---|---:|---:|
| 合计工具墙钟，秒 | 15.71–16.30 → 15.82–16.93 | 8.70–9.52 → 7.03–7.23 |
| 合计进程树 CPU，秒 | 21.48–22.43 → 21.75–22.98 | 11.16–11.93 → 9.36–9.49 |
| 采样峰值 RSS，MiB | 372.70–372.95 → 373.81–374.04 | 356.47–359.75 → 358.55–358.60 |
| 最终缓存字节 | 107,896,025 → 107,896,163–107,896,164 | 105,020,327 → 104,742,760 |

- **历史顺序**。第 31 号先用 600 帧支持 251 个输出 PTS，解码 600 张并计算 599 对。第 38 号构建全局 motion。第 70/72 号两臂各命中 599 对，新增栅格和配准计算均为 0，候选读全局 motion 两次，单次测得 4.1–8.2 ms，基线旧 JSON 读取时间没有单测。第 70/72 号合计墙钟的配对差值为 +0.274 秒和 −0.393 秒。总墙钟两组分别多 0.637 和 0.117 秒，RSS 增约 0.9–1.3 MiB，尚不足以将整段的轻微增长归因于候选。两臂均保有 277,633 字节 ROI 副本及 58,423 字节全局 motion。候选增加两份小型查询遥测文件，最终缓存多 138–139 字节。
- **工程顺序**。第 31 号基线重算 599 对，候选命中全局 599 对，均无新增栅格。两个配对的 ROI 墙钟分别为 2.704 → 0.992 和 2.452 → 1.045 秒，约减少 57%–63%。对应两次的局部进程树 CPU 为 2.97 → 1.32 和 2.72 → 1.32 秒。保留同样的 58,423 字节全局特征，候选省去 277,633 字节 ROI 副本，总缓存减少 277,567 字节。峰值 RSS 变化方向随配对顺序而变。
- **证据回归**。每组历史对照比对 19 个工具调用、4 次查询语义及排序、23 张原生 PNG、28 个传输附件。工程对照比对 5 个工具调用、2 次查询和 4 张原生 PNG 与附件。两条路径分别核对原始交付 PTS、未知边界、目录帧摘要、原生和传输 SHA-256、工具错误状态，并用独立 FFmpeg 解码比对原生 RGB。两组内均无差异或工具错误。工程查询第 31 号顺序维持 7960、8000、11960、12000 PTS。覆盖工具和证据列表完成，具体语义比对以查询和目录字段为范围。 [完整测量与校验摘要](results/summary.json)

本轮没有改产品代码。候选在与 T08 不同的 M01 原始公开合成片、较短查询范围和不同区域上迁移成立。当前证据范围只有这一独立片源、两个重放顺序与每序两组配对。Windows DSH 动态宿主、真实 Agent 端到端效果、公开实拍素材与积累多种 ROI 工作负载后的表现仍未知。本窗口止于本轮。后续可另行检验真实宿主中全局与 ROI 缓存已共存时的选择是否产生稳定额外开销。

## 重放

从独立 Linux 工作目录运行。环境需要 git、Node、Python 3.12、FFmpeg 和 ffprobe。`ARCHIVE` 是本归档提交的检出目录。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-003"
bash "$study/setup.sh" "$ARCHIVE"
mkdir -p results
for order in ab ba; do
    arms=(baseline candidate)
    if [[ "$order" == ba ]]; then arms=(candidate baseline); fi
    for arm in "${arms[@]}"; do
        bash "$study/run.sh" "$study" "$arm" history "results/history-$arm-$order.json"
    done
    for arm in "${arms[@]}"; do
        bash "$study/run.sh" "$study" "$arm" global-first-control "results/control-$arm-$order.json"
    done
done
python3 -B "$study/verify.py" results
```

省略校验脚本的目录参数时会读取归档收据。 [候选代码](https://github.com/AporiFell/EvidenWeft/commit/87f41cc242458f422821e18de9f971d0205e07cc)
