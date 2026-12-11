# VR-ENG-016 · 冻结 Linux DSH 的共享准入验收

**`VERIFIED_TRADEOFF`，真实 Linux DSH SDK 的采用门槛通过。** 两个独立的 DSH 宿主用受支持的 SDK profile/patch 和普通启动环境挂载 VisuReach。各宿主启动的桥接进程继承了同一个可见 cgroup 和用户私有协调目录。实际余量充足时两边都获准启动双窗，计算交叠 19.91 秒。向准入函数注入单份额度后，只启动一个双窗池，另一个会话直接串行。SDK 正常 shutdown 能中止计算、释放已有租约，另一会话随后获准。完整会话均保留非空候选、未知边界与原图证据。 [预设判据](DESIGN.md) · [机器可读结果](results/summary.json)

## 冻结和真实宿主入口

本轮为 2026-12-11 15:41–20:41 UTC 窗口第 3 轮，用户特批。EWA 起点 `4e36ab0382dde60a01b3de48cbc6100d3f9becd7`。通过 GitHub 冻结 CP04 和 BM02 锁复核 VisuReach `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe`、PrediLoom `9e212088c930bce2e02d24ef74dbc337ab0a0726`，按受支持插件配置选择 015 的 EvidenWeft `f6788dc7b18afb08fb068a86b5eb157c97d3c583`。冻结 CP04 本身仍锁定 EvidenWeft `323df669bb806984e18c25b3a75756504d646491`。本轮直接复用 005 已从 npm 安装的云端 SDK，重核 CLI 字节、7 份宿主清单、npm 锁和产品检出。DSH 为 `0.2.0-rc.2`，Node 为 `24.22.3`。 [宿主校验](results/installation.json) · [冻结和运行来源](results/provenance.json) · [005 报告](../VR-ENG-005/REPORT.md) · [015 候选](https://github.com/AporiFell/EvidenWeft/commit/f6788dc7b18afb08fb068a86b5eb157c97d3c583)

每个对照同时启动两个 `node …/dsh/lib/bin.js --profile sdk --patch …`，分别用 SDK JSON-RPC 初始化和 `session/prompt` 建立独立会话、DSH_HOME 和缓存。使用冻结 C 配置从 `video_observer_offline060/index.js` 原生装载插件。两个启动环境都显式设置 `EVIDENWEFT_D5_WINDOW_WORKERS=2` 和同一个本地 `EVIDENWEFT_D5_ADMISSION_DIR`。桥接审计验证每个 Python 的父 PID 等于本次 DSH CLI PID，且目录设备号、inode、有效 UID、0700 权限及 cgroup 身份一致。共享目录与各自的产品缓存分开。实际准入读取和租约文件来自 015 原代码。测试探针仅观测和控制演示条件。未修改产品、宿主安装或用户配置。 [真实宿主时间线](results/real) · [VisuReach 启动环境](https://github.com/AporiFell/dsh-visureach/blob/6466eebe6b618598b6e1a8c33a34f2d33ed62dbe/video_observer_offline060/index.js#L314)

本地 provider 使用 005 的 Messages/Files HTTP 环回捕获点。宿主仍运行真实适配器和真实工具调度。每个宿主进程在启动时证明 fetch 与非环回 socket 的外联负控都被拒绝，账户插件关闭，环回服务器只接受无授权头的实验占位值。测试文件仅来自 GitHub 冻结 M03，衍生素材 SHA-256 为 `d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b`。本地 SSE 依序发出绑定、目标、只查、D5、倒序、原图交付和交付后查询。每次调用都要通过真实 provider 请求中的工具声明检查。 [环回守卫](../VR-ENG-005/loopback-only.mjs) · [素材生成](../VR-ENG-014/make_fixture.sh)

## 真实余量与单份额度对照

各条件一次两会话冷缓存重放。cgroup 真实上限 8 GiB，CPU 配额为 2 核。实时准入观测到约 7.45 GB 可用，015 每请求估算为 1,334,217,984 B。单份额度控制替换准入读数为 1,434,881,280 B。两会话实际仍各有约 7.45 GB 观测余量，cgroup 只读，未施加真实低内存压力。

| 条件 | 双宿主启动到退出 | 首次工具到双方原图交付 | D5 SDK 工具墙钟 A / B | 双宿主 CPU | D5 同刻 RSS 峰值 |
|---|---:|---:|---:|---:|---:|
| 真实充足，双窗 / 双窗 | 29.459 s | 27.596 s | 24.297 / 21.981 s | 54.441 s | 1,843.31 MiB |
| 单份注入，双窗 / 串行 | 30.647 s | 29.232 s | 21.124 / 25.818 s | 54.448 s | 1,500.21 MiB |

单份额度时，第二条会话在第一条获准后约 2.6 ms 得到串行决定，未等待第一条退出。协调本身量得 0.39–0.74 ms。两个会话合计的 D5 同刻 RSS 峰值差为 **−343.10 MiB**，全宿主退出墙钟差 **+1.19 秒**，原图交付墙钟差 **+1.64 秒**。cgroup `memory.current` 峰值为 2,640.01 和 2,251.52 MiB，含其他进程和文件页。进程树来自同次 `/proc` 遍历采样，共享页可能重复计入。实际平均采样间隔为 78–85 ms。CPU 来自每个宿主的 Linux wait4，包含已等待的后代。两组是同一候选的不同计数条件，各一次，不能将单组差值当成产品收益或真实内存压力下的效果。 [逐会话时间线和采样](results/summary.json)

## 证据和取消

5 个完成的会话均与 015 的冻结参考一致，包括 599 个支持帧、两窗共 12 个候选、正倒序和未知边界、前景/运动/提名缓存哈希和写入顺序。4 张独立原图的 PTS 为 `8900、18600、38900、48600`，原生 PNG、宿主实际运输附件和独立 FFmpeg 源 RGB 哈希均逐项一致。两对不同 PTS 的帧在这个重复片段工程素材上像素相同。每个完成会话的原生宿主 Files 只上传两份不同的字节载荷，仍保留四条原图交付及各自 PTS。原生 DSH 将静态参考里已激活的六项后续工具按 C 动态配置标记为可通过 `observer_guide` 按需激活，交付与重采样仍为已激活。六项按需工具在本序列中未调用。 [证据与动态菜单核验](results/summary.json)

取消控制在 A 的首窗进入计算并持有一份租约后，通过冻结 SDK 支持的 `shutdown` 发出会话关闭。试验夹具仅在这一轮暂停首窗，使取消发生在工作进行期间。**0.374 秒**内收到 shutdown 确认。A 的子进程退出，租约实测从 1 降到 0，临时请求目录被清理，没有发布前景、运动、提名或完整覆盖收据。已解码的栅格可以保留。独立宿主 B 随后以同一注入额度进入双窗，D5 用时 13.321 秒，并完成四张原图交付。该验证覆盖关闭整个 SDK 实例时的取消释放。冻结 SDK 的 JSON-RPC 分发支持 `initialize`、`session/prompt` 与 `shutdown`，本轮没有单独的提示级取消验收。 [取消收据](results/cancel/A.json) · [另一会话恢复](results/cancel/B.json) · [冻结 SDK 源码](https://github.com/deepseek-ai/deepseek-harness/tree/639ed015397290b3745d163aafe02ffee4aa3f84/packages/sdk/server)

范围限 Linux CLI 启动的原生 DSH SDK、同一可见资源域及用户私有本地路径。Windows DSH、长期公平性、包装安装器或桌面启动器如何配置共享目录、实际更低的内存上限、现场 Agent 与真实模型均未测。未调用付费模型或触发正式 BM02/BM03/AKS。

## 复验

从新的 Linux 工作目录执行。可选的 `VR016_DSH_INSTALL` 指向一套已按 005 安装且能重新核验的软件树。重放使用独立会话目录。已归档版本仅保存脱敏回执、时间线、计数和哈希，可独立核验，无需复跑宿主。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-016"
bash "$study/run.sh" "$ARCHIVE" "$PWD/out"
python3 -B "$study/verify.py" "$study/results"
```
