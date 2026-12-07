# VisuReach-BM01 基准统计核查与修订报告 (STATISTICS_REVISION_REPORT)

本报告依据 `<LOCAL_VBM01_RUNTIME>/runs\*\sdk-receipts.jsonl` 原始提供方事件与 `audit_statistics.py` 逐条复核产出。原始未经修订报告已原样归档于 [r1_pre_fix_EXECUTION_AND_COST.md](archive/r1_pre_fix_EXECUTION_AND_COST.md) 与 [r1_pre_fix_AGENT_COMPARISON_REPORT.md](archive/r1_pre_fix_AGENT_COMPARISON_REPORT.md)。

---

## 一、Token 重复累加根因与字段互斥性验证

1. **字段互斥性实证（20 / 20 场精确相等）**：
   - 从 20 份 `sdk-receipts.jsonl` 提取所有 `assistant/message` 事件的原始 `data.usage` 字段（共 `all_parts_eq_total = True`、`all_raw_eq_res = True`）：
   - `inputTokens`（未命中缓存的新增输入）、`cacheReadTokens`（前缀缓存命中读）、`cacheWriteTokens`（本轮均为 `0`）与 `outputTokens` **严格互斥**，四者之和 **精确等于** API 返回的 `totalTokens`。`cacheReadTokens` **不包含**在 `inputTokens` 内，未发生提供方层面的重复计费或嵌套计算。
2. **两份原报告统计错误根因**：
   - **`EXECUTION_AND_COST.md`（全部 20 行恰好为 `2×`）**：原 [summarize_results.py](../tools/summarize_results.py) 第 98 行从 `assistant/message.usage` 累加整数键时，同时把 `"totalTokens"` 键收入了 `usage` 字典；第 213 行计算行总计时执行 `tot = sum(u.values())`，于是把 `totalTokens` 与其四个分量（之和恰好再等于 `totalTokens`）全部相加，产出精确 `2 × totalTokens`（总和误报 `30,733,236`，实际为 **`15,366,618`**）。
   - **`AGENT_COMPARISON_REPORT.md`（原报告合计 `27,842,234` 与 `30,733,236` 不一致）**：`P1`、`P2` 与多数 `A/B/C` 行错用了双倍口径或手工累加偏差，导致与 `EXECUTION_AND_COST.md` 及 `RUN_SUMMARY.json` 不一致。
3. **峰值费率代理费用（`peak_proxy_cny`）核验结论**：
   - **完全未受影响（`max_cny_diff = 0.0`）**。`calc_cost_usd()` 仅遍历 `PEAK_USD_PER_M` 字典中的 4 个计费分量键（`inputTokens: 0.30`, `cacheReadTokens: 0.006`, `cacheWriteTokens: 0.30`, `outputTokens: 1.20` USD/M），完全忽略 `totalTokens` 字段。全 20 场总代理费确认为 **`CNY 8.6767`**。

### 按条件精确 Token 汇总表（修订后）

| 条件 | Input Tokens | CacheRead Tokens | CacheWrite Tokens | Output Tokens | 精确 Total Tokens | 修订前错报值 | 峰值代理费 (CNY) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A** | 309,782 | 2,507,776 | 0 | 85,556 | **2,903,114** | 5,186,226 | 1.5799 |
| **B** | 344,563 | 5,447,680 | 0 | 186,681 | **5,978,924** | 9,686,848 | 2.7005 |
| **C** | 302,085 | 3,518,464 | 0 | 116,123 | **3,936,672** | 7,873,344 | 1.8831 |
| **P1** | 128,965 | 1,024,128 | 0 | 120,880 | **1,273,973** | 2,547,946 | 1.4242 |
| **P2** | 123,890 | 1,065,344 | 0 | 84,701 | **1,273,935** | 2,547,870 | 1.0890 |
| **合计** | **1,209,285** | **13,563,392** | **0** | **593,941** | **15,366,618** | 27,842,234 / 30,733,236 | **8.6767** |

---

## 二、23 次 `isError`、3 次内部 `status="failed"` 与 1 次上游中断的精确分类

对全部 `625` 次工具调用、`result.json` 与 `sdk-receipts.jsonl` 重新扫描结果：

1. **上游渠道/运行时中断（1 起，非插件故障）**：
   - `T06_pan_vs_local__A`：第 17 次工具调用交付正常图像后，上游模型接口返回 `DeepSeek Messages request failed (502)`（`code: SERVER`），`state="incomplete"`。
2. **插件/工具实现缺陷导致 `isError=true`（9 次 / 占 23 次的 39.1%）**：
   - `VisuReach` `video_text_search`（**3 次**：`T08__B` ×1, `T08__C` ×2）：无字幕/音轨时输出 `unfiltered_items: undefined`，触发 `value is not lossless JSON`。
   - `VisuReach` `evidence_crop`（**1 次**：`T04__B`）：原生坐标 `[80, 430, 1120, 300]` 越界 `720px` 高时，Python 未捕获 `ValueError` 直接输出堆栈退出码 `1`。
   - `VisuReach` `observation_record`（**4 次**：`T06__B` ×3, `T08__B` ×1）：拒绝混合 `ev-*` + `derived-*` 或 `measurement` + `ev-*` 时报错不标明违规 ID 与具体可用 scope。
   - `watch-skill` `mcp__watch_skill__doctor`（**1 次**：`T06__P2`）：执行联网检查导致 `120 s` MCP 请求超时。
3. **工具内部静默失败：`isError=false` 但 JSON 载荷 `"status":"failed"`（3 次，此前漏计入失败率）**：
   - `VisuReach` `frame_ocr`（**3 次**：`T03__B` ×2, `T03__C` ×1）：模型传入 Tesseract 标准 `"language": "eng"`，`ocr_windows.ps1` 因未映射至 Windows BCP-47 标记（实际已安装 `en-US` 与 `zh-Hans-CN`）抛出 `No matching Windows OCR language is installed`。
4. **插件合法参数拒绝：`isError=true` 且拦截契约完全正确（14 次 / 占 23 次的 60.9%）**：
   - `VisuReach` `source_resample`（**4 次**：`T06__A` ×1, `T08__C` ×3）：合法拒绝同时传入 `fps` 与 `count`。
   - `VisuReach` `amr_scope`（**2 次**：`T08__B` ×1, `T08__C` ×1）：合法拒绝超出末帧 PTS（`[0, 240000]` > `239800`；可优化提示给出真实边界）。
   - `VisuReach` `amr_refine`（**2 次**：`T08__B` ×1, `T08__C` ×1）：合法拒绝在 `mode='time'` 传入 PTS 数组。
   - `VisuReach` `evidence_crop`（**1 次**：`T06__B` ×1）：合法拒绝模型编造的 64 位 SHA 串充当 `evidence_id`。
   - `VisuReach` `evidence_reference`（**1 次**：`T04__A` ×1）：合法拒绝批内 1 条不存在的证据 ID。
   - `dsh-video-storyboard` `video_index`（**3 次**：`T03__P1`, `T06__P1`, `T08__P1`）：合法拒绝将本地 MP4 当作 B 站 BV 视频索引。
   - `dsh-video-storyboard` `video_zoom`（**1 次**：`T03__P1`）：合法拒绝字符串类型 `"from": "15.0"`。
