# VisuReach-BM01 定向工程修复前后对照回归报告 (CONTRACT_FIX_REGRESSION_REPORT)

本报告记录针对 Pilot Round 1 中实际观测到的 **9 次工具/契约失败与 3 次静默 `status="failed"`** 所实施的定向工程修复，以及在**零付费模型请求 (`paid_model_requests = 0`, `usage = {}`)** 下通过真实 DSH SDK (`JournalTransport` + fail-closed `ctx.llm` 拦截) 执行的同源前后对照回归结果。

- **对照视频源**：`M02_micro_transient` ([corpus/media/bm01_micro_transient.mp4](../corpus/media/corpus/media/bm01_micro_transient.mp4), 1280×720, 750 frames, `time_base=1/1000`, `first_pts=0`, `last_pts=29960`)
- **修复前包 (`contract_before`)**：冻结基线 `c5e5ea8` ([index.js](<EXTERNAL_PRIVATE_ASSET_EXCLUDED>))
- **修复后包 (`contract_after`)**：优化候选 `@local/dsh-video-observer@0.7.0-rc.1` (`bm01/post-r1-opt`, commit `20e586f`, [index.js](<LOCAL_VBM01_RUNTIME>/install/visureach-opt/node_modules/@local/dsh-video-observer/index.js)) *(注：`verify_ic01.mjs` 完整单测在最终提交 `20e586f` 后重跑通过；第二节真实 DSH `contract_before` vs `contract_after` 运行于最后一次仅涉及 PrediLoom 提示映射的 `ic01_tools.js` 微调之前，5 个契约修复源码文件自身此后未变动。)*
- **验证脚本**：[post_r1_contract_and_discovery_probe.mjs](../tools/post_r1_contract_and_discovery_probe.mjs) 与 [run_post_r1_verify.py](../tools/run_post_r1_verify.py)

---

## 一、上游 IC-01 回归套件验证

在隔离环境变量 `EVIDENWEFT_PATH=""`、`PREDILOOM_PATH=""` 下执行优化分支的 [verify_ic01.mjs](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach/video_observer_offline060/verify_ic01.mjs)（退出码 `0`）：

- `"passed": true`
- `video_sha256`: `df7e1f835c5012dd71902016d849d7756c1f7ed29f17981263bfc35eaa8f25e8` (`time_base`: `1/1000`)
- `dynamic_initial_tools`: `10`；`static_fallback_tools`: `40`；`mcp_tools`: `40`
- `local_relation_routes`: `4`；`explicit_image_attachments`: `4`；`metadata_auto_attachments`: `0`；`e2e_evidence_count`: `4`

---

## 二、真实 DSH 前后契约对照 (`contract_before` vs `contract_after`)

两个对照会话均完成 `finish="passed"`，`paid_model_requests=0`，`provider_start_intercepted=1`，无任何模型计费或重试事件。

| 修复项 | 探测输入 (`M02`) | 修复前 (`c5e5ea8`, `contract_before`) | 修复后 (`visureach-opt`, `contract_after`) | 是否守住证据严格性 |
|---|---|---|---|---|
| **1. `video_text_search` 序列化** | `channel="subtitle"` 与 `channel="asr"`（无对应轨） | `isError=true`：`tool "video_text_search" returned invalid output: value is not lossless JSON` | `isError=false`：`status="unavailable"`, `reason="No corresponding source stream."`, 正常返回 `result_ref` 与 `track_ref` | 未伪造字幕或音轨，忠实报告轨道不存在 |
| **2. `evidence_crop` 越界提示** | `native_xywh=[80, 430, 1120, 300]`（高 `730 > 720`） | Python exit 1 原始 `Traceback ... ValueError: Crop must be inside the native image.` | `isError=true`：结构化前置报错，明确 `Crop [80, 430, 1120, 300] is outside the native image (1280x720); coordinates are never silently clamped.` 与恢复指引 | **未静默裁剪/改框** |
| **3. `observation_record` 混合引用报错** | `claim_scope="visual"` 混传 `[ev-*, derived-*]` | `isError=true`：笼统报错 `Cited evidence type cannot directly support scope visual.`，不指出哪个 ID 违规 | `isError=true`：精确点名违规 ID 及其允许域 `derived-... (derived; allows=[visual_region])`，并指明 `visual` 用父 `ev-*`、`measurement` 用 `vo-*` | **未放宽引用类型约束**（合规 `visual_region` 正常写入） |
| **4. `observation_record` 测量域误用** | `claim_scope="measurement"` 传入 `[ev-*]` | `isError=true`：笼统报错，不点名具体 ID | `isError=true`：点名 `ev-... (original; allows=[visual,visual_region])` | 同上，域边界严格保持 |
| **5. `frame_ocr` Windows BCP-47 映射 (`eng`)** | `pts=14400`, `language="eng"`, `query="E09"` | `status="failed"`：`No matching Windows OCR language is installed.` | `status="completed"`, `resolved_language="en-US"`, `installed_languages=["en-US","zh-Hans-CN"]`, 实际返回识别框 (`SYNTHETIC` 等) | 基于主机已安装语言 `en-US` 执行真实 OCR |
| **6. `frame_ocr` 简体标签 (`chi_sim`)** | `pts=14400`, `language="chi_sim"` | `status="failed"`：PowerShell `.ctor ArgumentException: languageTag` | `status="completed"`, `resolved_language="zh-Hans-CN"`, `installed_languages=["en-US","zh-Hans-CN"]` | 基于主机已安装语言 `zh-Hans-CN` 执行真实 OCR |
| **7. `frame_ocr` 不存在语言 (`zzz`)** | `pts=14400`, `language="zzz"` | `status="failed"`：抛出 PowerShell `RuntimeException` 堆栈文本 | `status="failed"`：返回简洁结构化原因 `No matching Windows OCR language is installed for 'zzz'. Installed languages: en-US, zh-Hans-CN.` 与 `installed_languages` 列表 | 未静默降级至错误语言，报错清晰可用 |
| **8. `amr_scope` 真实源 PTS 边界** | `bounds_pts=[0, 30000]`（越界，`M02` 末帧 `29960`） | `isError=true`：仅提示 `AMR bounds_pts must match two ordered exact source PTS in this video.`（不告知有效边界） | `isError=true`：明确附带 `(valid source range: [0, 29960], 750 frames)` | 未静默截断范围 |
| **9. `amr_refine` 多 PTS 拒收与边界** | `pts=[0, 14400, 29960]` | `isError=true`：`INVALID_PTS`（仅说 `interior PTS`，不给区间上下界） | `isError=true`：`INVALID_PTS. Supply one exact interior PTS strictly inside node bounds (0 < pts < 29960) or omit pts to bisect at the midpoint; use amr_query or source_resample for multi-timestamp checks.` | 未暗中拆分或放宽参数格式 |

---

## 三、改动范围与基线隔离核验

- 原始冻结基线 [c5e5ea8](<EXTERNAL_PRIVATE_ASSET_EXCLUDED>)（`<EXTERNAL_PRIVATE_ASSET_EXCLUDED>`）与全部 Pilot Round 1 20 场原始目录 (`<LOCAL_VBM01_RUNTIME>/runs\*`) 未作任何修改。
- 所有工程改动集中在独立优化分支 `bm01/post-r1-opt`（工作树 [dsh-visureach](<LOCAL_VBM01_RUNTIME>/opt_src/dsh-visureach)）与打包安装件 [local-dsh-video-observer-0.7.0-rc.1.tgz](<LOCAL_VBM01_RUNTIME>/pack/local-dsh-video-observer-0.7.0-rc.1.tgz)，并作为可追溯候选交付。
