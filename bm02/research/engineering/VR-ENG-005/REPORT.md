# VR-ENG-005 · 冻结宿主的下一请求

19:41–00:41 UTC 窗口第 4 轮，临时特批最后一轮。以 VR-ENG-004 的 ccf63e9 为起点，先核对 CP04 的版本和 provider 拦截位置，再验证公开的 DSH 0.2.0-rc.2 Linux 安装与无凭据出站拦截。阈值为至少三条自然历史轨迹中两条实际宿主下一请求各净省 5% 且 64 KiB，并完整恢复原始证据。

**NEGATIVE_RESULT**。三条自然历史轨迹均完成真实 Linux DSH SDK 请求捕获。保守的逐消息引用节省约 75% 的最后一条 Messages 请求，但三条轨迹的单请求净节省最高为 61,831 B，均低于 64 KiB。按预先规定的双阈值，达到门槛的轨迹是 0/3。

## 冻结宿主与捕获边界

公开 npm 取得 `@deepseek-ai/dsh@0.2.0-rc.2`。安装后 CLI 字节与 CP04 的 CLI SHA-256 一致，7 份宿主包清单全部匹配，包括 Cordis 4.0.4。VisuReach、EvidenWeft、PrediLoom 检出 CP04 的三仓 SHA。使用 Linux x86-64、Node 24.22.3 及前几轮冻结源码的 Python/FFmpeg 运行环境。依赖锁经独立 `npm ci --offline` 验证，CLI 字节一致。CP04 的 Node 二进制、Windows FFmpeg 安装包与真实账号路由未在 Linux 复现。 [安装校验](results/installation.json) · [CP04 锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json) · [SDK 发布源码](https://github.com/deepseek-ai/deepseek-harness/tree/639ed015397290b3745d163aafe02ffee4aa3f84)

沿用 CP04 无付费隔离原则。CP04 原探针使用 `ctx.llm.prepareCall/stream` 前置拦截，本轮把观测点移到共享 Messages 适配器序列化之后。保留冻结 BM02-01 C SDK 产品配置和隔离清单，使用 `deepseek-official / deepseek-flash` 的共享 Messages 序列化路径，基址固定到环回 HTTP 捕获器。关闭真实账号插件，清洁子进程环境只用本地假值满足接口校验。先以官方 SDK 的 keyless 方式完成独立冒烟，实际收到 960 B Messages 请求。通过两次外部目的地的负控，预载守卫分别在 fetch 调度和非环回 TCP 连接前拒绝。守卫是 Node 进程级校验。正式三条重放都只由环回响应给出历史工具调用及结束消息，没有连接外部模型。 [官方 keyless 用例](https://github.com/deepseek-ai/deepseek-harness/blob/639ed015397290b3745d163aafe02ffee4aa3f84/apps/cli/tests/profiles/sdk/keyless-smoke.e2e.ts) · [适配器序列化与 HTTP 边界](https://github.com/deepseek-ai/deepseek-harness/blob/639ed015397290b3745d163aafe02ffee4aa3f84/packages/llm/llm-deepseek/src/adapter.ts) · [隔离记录](diagnostics/install-and-isolation.json) · [冒烟结果](results/smoke.json)

三条轨迹是 BM02-01 T01 C R1、T02 C R3、T12 C R3，三条任务共享可公开取得的 M01，但各自工具序列不同。M01 的 SHA-256 与清单一致。各轨迹只将净化的原片占位路径绑定到本地锁定素材。历史工具名、顺序和其余参数原样发送，并在宿主实际工具声明里检查可用性。测试 SSE 起始提示和结束响应属于工程夹具，历史 Agent 的推理和答案没有重建。共捕获 44 个真实序列化 Messages 正文，41 个工具调用全部完成，三条图像数分别匹配历史的 17、35、23。每条只测一遍，范围是这个片源和上述 Linux 组合。 [历史收据](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/observations/bm02_01_27_receipts_sanitized.json)

## 单请求、累计与 Files 上传

单位均为字节。原始值来自环回 HTTP 正文，引用值是对该原始正文的离线计算，含索引、SHA、会话字段与 ACK，累计额外扣掉首次完整请求的 ACK。未测 TLS、HTTP 头、压缩、外部提供方 token 或实际服务端缓存。第一条公共正文约 13.8 kB，没有可引用前缀。

| 历史调用轨迹 | Messages 请求数 | 最终下一请求正文 | 单请求最大净节省 | 累计 Messages 正文 | 累计 Messages 净节省 | Files 上传数 / 正文字节 |
|---|---:|---:|---:|---:|---:|---:|
| T01 R1 | 20 | 60,878 | 45,544（74.81%） | 708,621 | 390,125（55.05%） | 17 / 2,332,563 |
| T02 R3 | 13 | 82,503 | 61,831（74.94%） | 607,336 | 328,419（54.08%） | 33 / 4,570,253 |
| T12 R3 | 11 | 62,495 | 46,924（75.08%） | 400,905 | 202,895（50.61%） | 23 / 3,161,056 |

最大净节省均出现在各自最后一条下一请求。以原始累计 HTTP 正文（Messages 加 Files）为分母，净节省分别为 12.83%、6.34%、5.70%。73 次 Files 上传分开核算，后续 Messages 图像块已是文件 ID。T02 的 35 张原图交付中有 2 次同 PTS、同字节、不同用途，宿主复用已有文件，仍保留两条交付。其他选定轨迹未观察到跨工具交付的同图字节重复，也没有跨 PTS 同图。统计重复消息按前一次已收到的完整 JSON 消息逐字相等计算，证据 ID 字段和图像文件 ID 留在该条消息里，不以 ID 相等代替消息内容相等。 [逐请求摘要](results/summary.json)

## 恢复与资源

沿用 004 的完整字节还原判据。每条轨迹的每个压缩请求都从上一条已确认的原正文恢复，并逐字节比对真实 HTTP 正文。按完整消息索引替代，因此包含工具顺序、文件引用、关系、用途、来源、未知边界和错误字段。三条轨迹各以一个真实捕获请求在独立 Python 进程测试六种情形。重启后持有正确上一正文可恢复，错会话、模拟过期、缺失旧正文、正文哈希不匹配和损坏索引均拒绝引用并用完整原始正文回退，校验最终哈希。此处回退是研究夹具，产品请求仍发送原正文，没有部署代理或协议变更。真正的跨机器会话管理和 Files 远端过期修复在范围外。 [T01 控制](results/t01.json) · [T02 控制](results/t02.json) · [T12 控制](results/t12.json)

| 单次实际宿主捕获 | T01 | T02 | T12 |
|---|---:|---:|---:|
| 启动到退出墙钟，秒 | 33.48 | 32.33 | 17.50 |
| 等待子进程 CPU，秒 | 40.54 | 38.18 | 24.35 |
| Linux wait 峰值 RSS，MiB | 734.5 | 734.5 | 317.4 |
| 产品缓存字节 | 107,682,268 | 214,099,690 | 107,646,384 |
| 宿主 data 字节 | 2,371,672 | 4,600,996 | 3,184,096 |
| 全部离线编码与还原墙钟，秒 | 0.034 | 0.024 | 0.017 |

RSS 为 Linux 子进程等待统计，不能当成所有子进程的同时 RSS 总和。实际宿主只有原合同一臂，未测跨进程生产协议的额外内存、端到端时间或磁盘替代量。软件版本与本地提供方的复用方式足以验证该边界的请求字节。没有运行模型，合成 SSE 中的占位 usage 不纳入 token 统计。

判定依据是单请求净值，累计减少不替代预设的 64 KiB 条件。保留产品合同。若后续另行授权，可考虑 T08 的 D5 逐调用测量与语义保持，相关素材已在 GitHub 冻结清单。本窗口结束于此。

## 复验

从独立 Linux 目录执行，`ARCHIVE` 指向此归档工作树。脚本使用提交内 npm 锁、冻结产品 SHA 及 GitHub 公开调用，先验证清单再进行本地捕获。原始 HTTP 正文与图像只在测试内存和临时目录中处理，归档留哈希、字节计数与验证结果。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-005"
bash "$study/run.sh" "$ARCHIVE" "$PWD/out"
python3 -B "$study/verify.py" "$PWD/out"
```
