# 预算守卫与在途费用披露审计

**审计对象**：ISI-01/02 集成候选（checkpoint-04-integrated-evidence-candidate）
**审计范围**：预算守卫实现、在途请求费用风险披露、负向守卫测试证据、`ready_for_approval` 判定
**审计方式**：只读源码与日志核验；未运行实验、未发起任何模型调用、未修改除本文件外的任何文件
**审计时间**：2026-12-08
**结论摘要**：见第 4 节；一句话——**披露与实现一致、关键限制已如实写出**，但"预留额度"与"理论极端单步"之间缺少量化换算，负向测试证据链偏薄，属于"可批准但不构成付费执行依据"的状态。

## 0. 证据基线与引用约定

本审计只采信下列文件的实际内容（均已逐行读取并复核）。

| 代号 | 绝对路径 | SHA-256（审计时） |
|---|---|---|
| `R2` | `<local>/visureach-bm01/scripts/bm01_round2_runner.py` | `e8faa33dcef1137615f3f33efc20b9e8a6efa7b9ee9c8c3019c933ce283de993` |
| `R1` | `<local>/visureach-bm01/scripts/bm01_runner.py` | `8ad11ae8797689af7ff66954c976451eaa780e02670695e1d63fe116f13d1e2f` |
| `SO01` | `<local>/visureach-bm01/scripts/bm01_so01_runner.py` | `1e5b99f13ff6ba2380015caeb7772489940bcba05ce46dea91065f6e59b3bac5` |
| `CAND` | `<worktree>/EvidenWeft-Archive/bm01/research/isi-integration/tools/agent_experiment_runner.py` | `9b692f6d6ca2f6937053c8c33173f71fbe4b44e0531e7f176e4bd5c64a15d4c9` |
| `PLAN` | `.../isi-integration/ISI_AGENT_EXPERIMENT_PLAN.md` | `d3f060d7f6fec5ce30f3faec15e391db31239fc61b8d995505e947010ef6ff39` |
| `LOCK` | `.../isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json` | `ec85aa7abdbcf22f461f17f604847c803fcac5bca5cfb37468bc3fe9fee8e49a` |
| `LOG` | `<local>/isi0102/results/agent_guard_negative.log` | `eae6d246015119b7267d0b53dcc28894f5c287d18552d4ee8a1279e38dd9becd` |

（`.../isi-integration/` = `<worktree>/EvidenWeft-Archive/bm01/research/isi-integration/`）

补充参照（历史规范，非本次候选锁内文件，仅用于交叉核对措辞）：`<local>/visureach-bm01/ROUND2_EXPERIMENT_PLAN.md`、`<local>/visureach-bm01/METRIC_SPECIFICATION.md`。

引用格式统一为 `代号:行号`；多行引用记作 `代号:起-止行`。

---

## 1. 预算守卫的实现

### 1.1 计量点：每个 `assistant/message` 之后，而不是请求发出之前

守卫的累计计量发生在 DSH 宿主回报 `assistant/message` 事件之后。`R2:589-607`（节选，原文逐字）：

```python
                        if kind == "assistant/message":
                            in_flight_llm = False
                            msg_u = ev.get("data", {}).get("usage") or ev.get("data", {}).get("message", {}).get("usage") or {}
                            for k, v in msg_u.items():
                                if isinstance(v, int) and not isinstance(v, bool):
                                    usage[k] += v
                            used_cny = r1.cost_usd(dict(usage)) * r1.CNY_PER_USD
                            r1.write_atomic(
                                run_dir / "progress.json",
                                {"used_cny_peak_proxy": float(used_cny), "usage": dict(usage), "request_headers": len(headers)},
                            )
                            if used_cny >= guard_trigger:
                                stop = {
                                    "kind": "budget_guard",
                                    "used_cny_peak_proxy": float(used_cny),
                                    "guard_trigger_cny": float(guard_trigger),
                                    "slot_cap_cny": float(slot_cap),
                                }
                                break
```

配套事实：

- 请求开始时只置"在途"标志，不预扣、不估算、不阻断：`R2:581-582` —— `if kind in ("request/header", "step/start"): in_flight_llm = True`。
- 一轮结束时清标志：`R2:608-610` —— `if kind == "turn/end": in_flight_llm = False`。
- 崩溃/超时/协议异常时记录在途状态并落盘：`R2:615-618` —— `stop = {"kind": "technical_failure", "detail": str(error), "in_flight_llm": in_flight_llm}`，`finally:` 中 `in_flight_on_close = in_flight_llm`。
- 单场结果中显式登记守卫与超额字段：`R2:655-657` —— `slot_cap_cny`、`slot_budget_overshoot_cny = max(0.0, round(峰值代理 - slot_cap, 6))`、`in_flight_llm_on_close`。

**判定**：计量是**事后（post-step）反应式**的，触发点在一次模型调用完整返回并落盘之后。守卫无法在请求发出前阻止该请求的开销，只能阻止"下一步"。

### 1.2 成本本身是代理值，不是账单

`R2:595` 调用的 `r1.cost_usd()` 是固定费率表乘法，不是服务方回执：

`R1:46-52`：

```python
CNY_PER_USD = Decimal("7.50")
PEAK = {
    "inputTokens": Decimal("0.30"),
    "cacheReadTokens": Decimal("0.006"),
    "cacheWriteTokens": Decimal("0.30"),
    "outputTokens": Decimal("1.20"),
}
```

`R1:77-78`：

```python
def cost_usd(tokens: dict[str, int]) -> Decimal:
    return sum(Decimal(tokens.get(k, 0)) * v for k, v in PEAK.items()) / Decimal(1_000_000)
```

因此"成本"是**双重代理**：(a) 时间上事后计量；(b) 金额上按固定峰值费率表折算（汇率写死 7.50）。它天然是偏高估计（所有 token 按峰值价计），但与服务方实际扣费无强制绑定。

### 1.3 三个公式：`soft_step_reserve_cny` / `guard_trigger` / `min_slot_start`

参数默认值（`R2:494-495`）：

```python
    min_slot_start_cny: float = 0.25,
    soft_step_reserve_cny: float = 0.08,
```

十进制化（`R2:520-524`）：

```python
    spent = sum(Decimal(str(r["peak_proxy_cny"])) for r in completed)
    total_cap = Decimal(str(cap_cny))
    per_run_cap = Decimal(str(per_run_cap_cny))
    min_start = Decimal(str(min_slot_start_cny))
    step_reserve = Decimal(str(soft_step_reserve_cny))
```

逐场门禁与触发线（`R2:535-541`，逐字）：

```python
            remaining = total_cap - spent
            if remaining < min_start:
                print(f"[STOP] Remaining budget CNY {remaining:.4f} < min_slot_start CNY {min_start:.2f}; stopping to avoid doomed overshoot.", flush=True)
                return
            slot_cap = min(per_run_cap, remaining)
            # Apply single-step safety trigger when constrained by total_cap rather than per_run_cap
            guard_trigger = max(Decimal("0.01"), slot_cap - step_reserve) if remaining < per_run_cap else slot_cap
```

形式化（B = 批次上限，S = 已花，P = 单场上限，m = `min_slot_start_cny`，r = `soft_step_reserve_cny`）：

- **剩余额度**：`remaining = B - S`
- **启动门禁**：若 `remaining < m` 则**不再开新场**（打印 `[STOP] ... stopping to avoid doomed overshoot.`）
- **本场上限**：`slot_cap = min(P, remaining)`
- **触发线**：`guard_trigger = max(0.01, slot_cap - r)`，**仅当** `remaining < P`；否则 `guard_trigger = slot_cap`
- **停止条件**：某次 `assistant/message` 后 `used_cny >= guard_trigger` → `stop.kind = "budget_guard"`

关键性质：`soft_step_reserve` **只在"余额约束单场"时才生效**。在本候选的接线（B=1.85、P=0.90）下，第 1 场 `remaining=1.85 > P`，触发线就等于 `slot_cap=0.90`，**不启用预留**；只有剩余额跌破 0.90 之后才开始提前 `r` 触发。

**批次累计口径**：`spent` 不是内存变量，而是从磁盘上已完成场次的 `result.json`/`auto_summary.json` 重新汇总（`R2:515-520`，并在 `R2:682` 每场结束 `spent += ...`）。因此进程重启不会把已花额度归零——这一点比通常的"内存计数器"更强。

### 1.4 候选 runner 的实际接线（关键：参数被放大/收紧）

`CAND:168-172`（逐字）：

```python
    effective_cap = args.cap_cny - 0.15
    r2.run_paid(TASKS, ["C"], effective_cap, min(0.90, effective_cap),
                min_slot_start_cny=0.25, soft_step_reserve_cny=0.15,
                runs_dir=args.runs_dir, summary_path=args.summary,
                index_marker="ISI integrated candidate")
```

- 传入 `run_paid` 的**批次上限是 `cap_cny - 0.15`**（"批次预留"，`CAND:168`），`per_run_cap = min(0.90, effective_cap)`（`CAND:169`）。
- `soft_step_reserve_cny` 由协调器默认 **0.08 提高到 0.15**（`CAND:170`），即触发线提前 0.15。
- `min_slot_start_cny` 保持 0.25（`CAND:170`）。
- 与 `SO01:141-156` 的同名做法一致（`in_flight_reserve = 0.15`；`effective_total_cap = max(0.25, cap - 0.15)`；`min_slot_start_cny=0.25`；`soft_step_reserve_cny=in_flight_reserve`），说明这不是一次性临时改法。
- 上限校验：`CAND:154-155` 要求 `0.5 < cap_cny <= 2.0`，与计划建议的 CNY 2.00 一致；`CAND:150-153` 要求锁状态 `ready_for_approval` 且显式传入 `--accept-inflight-overshoot-risk`。

**按计划 CNY 2.00 推出实际参数**：批次上限 1.85、单场上限 0.90、最低启动 0.25、预留 0.15（`CAND:168-170` + `PLAN:36-37`）。

### 1.5 守卫是"事后代理"，不是"服务方硬上限"——源码与文档互相印证

- `R2:502-509` 的 docstring 自述（逐字）：

```python
    NOTE on in-flight overshoot risk: DSH emits token usage only after a step's LLM call completes
    (`assistant/message`). Therefore:
    1) Within a single slot, the final completed step can overshoot `slot_cap` by at most 1 LLM step
       (`~CNY 0.01-0.15` typical; `~CNY 0.56` theoretical worst-case uncached high-context 32k output).
       We reduce overshoot on tight remaining budget via `soft_step_reserve_cny` (`slot_guard = slot_cap - reserve`
       when `remaining < per_run_cap`), preventing launching another turn right near the cap.
    2) If `proc.kill()` aborts an active HTTP request (`in_flight_llm_on_close=True`), provider server billing
       for that interrupted request can exceed locally recorded `sdk-receipts.jsonl` usage.
```

- `CAND:1-6` 的模块 docstring：`"The historical coordinator has a post-step cost guard, not a provider-enforced billing limit; an in-flight request can exceed the reserve."`
- 预检输出把这句话写进 JSON：`CAND:145-147` → `"budget_guard": "post-step proxy, not a provider-enforced hard limit"`；实际产物见 `<local>/isi0102/checkpoint04/precheck.log:26-27`。
- 候选锁同样登记：`LOCK:165`（同上字符串）与 `LOCK:172`（`"budget guard is a post-step proxy; an in-flight aborted request can overshoot the reserve (theoretical single-step order ~CNY 0.56)"`）。

**判定**：代码、计划、锁、预检输出四处口径一致，没有把代理值包装成"硬上限"。

### 1.6 一个需要精确化的细节：`budget_guard` 自身触发时并**没有**在途请求

`R2:589-590` 在检查前先执行 `in_flight_llm = False`，`R2:600-607` 才 break；随后 `R2:618` 记录 `in_flight_on_close = in_flight_llm`（此时必为 `False`），`R2:621` 执行 `host.close(orderly=stop_kind != "budget_guard")`。

因此预算守卫命中时的路径是：**响应已完整落地 → 本地计量越线 → `orderly=False` → 强制 `proc.kill()`**（`R1:259-260`）。此刻本地视角没有未完成请求，所以"守卫杀进程"本身一般不构成在途扣费；真正会切断在途 HTTP 请求的是**看门狗超时 / 技术失败 / 协议异常**分支（`R2:567-572` 抛出异常 → `R2:615-618` 记录 `in_flight_llm=True` → `R2:621` 仍走 orderly，但 `R1:257-263` 在 shutdown 超时后同样会 `proc.kill()`）。

**判定**：`R2:508-509` 与 `PLAN:42-44` 把"中断在途请求"的风险写在 `proc.kill()` 名下，方向正确；但"预算守卫 → 在途中断"不是真实的因果链。这不削弱风险披露（风险仍然存在，且由看门狗路径承担），但**归因不够精确**，建议在批准文本中改为"看门狗/技术失败中断"。

---

## 2. 在途请求风险的披露

### 2.1 `proc.kill()` 会做什么

`R1:253-271`（逐字节选）：

```python
    def close(self, orderly: bool = True) -> None:
        if self.proc.poll() is None:
            try:
                if orderly:
                    self.result(self.send("shutdown"), 10)
                    self.proc.wait(10)
                else:
                    self.proc.kill()
            except (OSError, TimeoutError, RuntimeError, subprocess.TimeoutExpired):
                if self.proc.poll() is None:
                    self.proc.kill()
        self.proc.wait()
```

`self.proc` 是一个 `subprocess.Popen`（`R1:190-206`），承载 DSH CLI 子进程；`proc.kill()` 直接终止该进程树根，**不会给正在进行的 HTTPS 请求发取消语义**，也不会等待服务端回执。`R1:210-223` 的 pump 线程只在收到完整行后才写入 `sdk-receipts.jsonl`（`R1:218`），被强杀时未完成轮的 `usage` 不会落盘。

`R2:623-624` 随后 `read_committed(...)` 并 `assert not tail`——只保证已落盘行完整，**不补回丢失的在途用量**。

### 2.2 理论单步极端量级 ~CNY 0.56 的来源与复算

源码注释给的是区间与极端值（`R2:505`，逐字）：

```python
       (`~CNY 0.01-0.15` typical; `~CNY 0.56` theoretical worst-case uncached high-context 32k output).
```

按 `R1:46-52` 的费率表复算（本审计独立计算）：

| 项 | 计算 | 结果 |
|---|---|---|
| 32k 输出 token（无缓存，按 output 1.20 USD/M） | 32768 × 1.20 / 1e6 | USD 0.03932 → **CNY 0.2949** |
| 达到 CNY 0.56 还差 | 0.56 / 7.50 − 0.03932 | USD 0.03535 |
| 该差额可容纳的输入 token（input 0.30 USD/M） | 0.03535 × 1e6 / 0.30 | **≈ 117.8k 输入 token** |

即"32k 输出 + 约 118k 高上下文输入、全部按峰值价、无缓存命中"≈ CNY 0.58（含缓存价会显著更低）。**0.56 这个量级与峰值费率表自洽**，可作为"单步上限"的数量级引用。

历史实测的单步代理费用远低于此（本审计读取 `<local>/runs_sys_b2/*/auto_summary.json`）：

| 历史场次（条件 C） | model_steps | peak_proxy_cny | 单步均值 |
|---|---|---|---|
| `T02_corner_indicator__C` | 14 | 0.2732 | **CNY 0.0195** |
| `T12_m01_open_observation__C` | 8 | 0.1766 | **CNY 0.0221** |

（对应 `<local>/visureach-bm01/RUN_INDEX.md:88`、`:91` 的汇总行。）单步均值约 CNY 0.02，落在注释给出的 `0.01–0.15` 区间下沿，距 0.56 极端约 25–29 倍。**结论：0.56 是理论上限，不是期望值；但它也不是被任何机制排除的值。**

### 2.3 计划如何解释这件事

`PLAN:34-46`（逐字引用）：

```markdown
## 待批准预算及守卫的实际限制

建议上限 **CNY 2.00**，三任务顺序执行，单场代理费用守卫 CNY 0.90，批次预留
CNY 0.15，最低新场启动余额 CNY 0.25。费用是历史定价与 token 用量计算的峰值代理，
不等同于最终账单。守卫在每个 `assistant/message` 后才收到用量；当余额约束单场时，
触发线再减去 CNY 0.15。已有单场计数与 `dispatch.json` 用于防重；存在未结算或中断时
仍有在途请求的记录，必须先核对服务方账单，不能把未记录用量当成零。

**这不是服务方强制的硬扣费上限。** 一个已发出的模型请求可能超过剩余预留；历史协调器
注释列出单步约 CNY 0.56 的理论极端量级，且中断 HTTP 请求后的服务方计费可能高于本地
收据。因此，若 CNY 2.00 必须绝不超出，应先确认服务方提供可执行的硬额度；否则需在
授权时明确接受在途超额风险。工具中的 `--run-approved` 和
`--accept-inflight-overshoot-risk` 只是技术门槛，不能代替用户在聊天中的明确批准。
```

把计划正文的七项表述逐条与实现核对：

| 计划表述 | 实现出处 | 是否一致 |
|---|---|---|
| 守卫在每个 `assistant/message` 后才收到用量 | `R2:589-607` | ✅ 一致 |
| 单场代理费用守卫 CNY 0.90 | `CAND:169` `min(0.90, effective_cap)` | ✅ 一致 |
| 批次预留 CNY 0.15 | `CAND:168` `cap - 0.15` | ✅ 一致 |
| 最低新场启动余额 CNY 0.25 | `CAND:170` + `R2:494,536-538` | ✅ 一致 |
| 余额约束单场时触发线再减 CNY 0.15 | `R2:541` + `CAND:170` | ✅ 一致 |
| 不是服务方强制硬上限；单步极端 ~CNY 0.56；中断请求的服务方计费可能高于本地收据 | `R2:502-509`、`R1:253-263` | ✅ 一致（归因细节见 §1.6） |
| 工具开关只是技术门槛，不能代替用户批准 | `CAND:148-153` | ✅ 一致 |

**披露缺口（关键）**：计划把"CNY 0.15 预留"和"CNY 0.56 单步极端"并列写出，但**没有做出换算**。本审计复算：

- `0.56 / 0.15 ≈ 3.73` —— **一次理论上限单步，就足以吃掉 3.7 个"批次预留"**；0.15 的预留覆盖不了一个极端步。
- 单场最坏：`slot_cap 0.90 + 0.56 = 1.46`，即单场最多可达其守卫上限的 **162%**。
- 按候选实际接线（B=1.85、P=0.90、m=0.25、r=0.15）穷举 `run_paid` 的全部分支，**该三场批次的最坏累计 ≈ CNY 2.36，即批准额 2.00 的 118%**（超出实际传入的 1.85 约 0.51）；该最坏路径实际只会用掉 2 场就因余额低于启动门禁而停止。这是构造性上界（假设每次越线步都取 0.56），不是预测值；但它说明"2.00 绝不超出"在现有机制下**不成立**，而计划只说"若必须绝不超出，应先确认服务方硬额度"，没有给出这组数字。
- 另一个结构性点：`min_slot_start = 0.25 < 0.56`，意味着**允许在"剩余额度小于一个理论极端步"时开启新场**；`[STOP] ... to avoid doomed overshoot` 的措辞（`R2:537`）与实际阈值不完全匹配。

### 2.4 服务方侧计费偏差

计划 `PLAN:43-44`：`"且中断 HTTP 请求后的服务方计费可能高于本地收据"`；源码 `R2:508-509`：`"provider server billing for that interrupted request can exceed locally recorded sdk-receipts.jsonl usage"`。这一条**无法用本地证据证伪或证实**（需要服务方账单），计划正确地把它的处置写成"必须先核对服务方账单"（`PLAN:39-40`）与"暂停条件"（`PLAN:56`）。本审计也未做任何服务方账单核验（无凭据、且属付费/外部操作）。

---

## 3. 负向守卫测试证据

### 3.1 原始记录

`LOG` 全文仅 1 行、86 字节（CRLF 结尾，`od -c` 复核为 `... i n c o m p l e t e - s l o t \r \n`）：

```text
Unreconciled or in-flight dispatches require billing reconciliation: incomplete-slot
```

同目录 `<local>/isi0102/results/README.md:15-16` 对它的分类是："`corpus_integrity.log`、`evidenweft_unittest.log`、`agent_guard_negative.log`：语料、原有回归与未结算在途请求拒绝检查。"

`LOG` 有两份完全相同的副本（SHA-256 均为 `eae6d246...`）：
- `<local>/isi0102/results/agent_guard_negative.log`
- `.../isi-integration/results/agent_guard_negative.log`

### 3.2 产生它的代码路径（`CAND:137-144`）

`CAND:137-144`（逐字）：

```python
    # Historical dispatches with unknown provider billing are never treated as free.
    unresolved = []
    for dispatch in args.runs_dir.glob("*/dispatch.json"):
        result_path = dispatch.with_name("result.json")
        if not result_path.exists() or json.loads(result_path.read_text(encoding="utf-8")).get("in_flight_llm_on_close"):
            unresolved.append(dispatch.parent.name)
    if unresolved:
        raise SystemExit("Unreconciled or in-flight dispatches require billing reconciliation: " + ", ".join(unresolved))
```

逐条解释：

1. **遍历面**：`args.runs_dir.glob("*/dispatch.json")` —— 只看**传入运行目录**下**一级子目录**里的 `dispatch.json`；不递归、不看历史 `<local>/runs*`，也不与 `LOCK` 中的历史场次对账。
2. **两个拒绝条件（或关系）**：
   - `not result_path.exists()`：有派发、无结果 → **未结算**（进程中途死亡、崩溃、被强杀）。
   - `result.json` 存在但 `in_flight_llm_on_close` 为真 → **已收尾但在途**（`R2:618/657` 写入的字段）。
3. **动作**：`raise SystemExit(...)`，消息前缀 + `", ".join(unresolved)`（按 `Path.glob` 的迭代顺序；本机 NTFS 通常给出目录名字典序，但不作保证），进程以非零码退出（`SystemExit` 带字符串 → 退出码 1），**在 `run_paid` 之前**（`CAND:144` 早于 `CAND:157-172` 的付费段），也在 `--run-approved` 检查之前。
4. **位置含义**：这是付费前的**前置拒绝门（pre-flight gate）**，不是预算守卫本身；它的作用是"上一次没算清的账，不允许被当成零继续花钱"（注释：`never treated as free`）。

### 3.3 复现核验（只读，未执行付费路径）

本审计用与 `CAND:137-144` 相同的逻辑，对现存的测试夹具做了等价复算：

- 夹具：`<local>/isi0102/guard-probe/incomplete-slot/dispatch.json` —— **4 字节**，内容为 `{}` + CRLF（`od -c` 复核），无 `result.json`；文件 mtime `2026-12-08 21:03:46.908`。
- `LOG` mtime `2026-12-08 21:03:48.557`（**晚 1.65 秒**），86 字节。
- 复算结果：`glob('*/dispatch.json')` → 命中 1 个；`unresolved = ['incomplete-slot']`；拼接出的字符串与 `LOG` **逐字节相同（MATCH: True）**。
- 因此可高置信度推定：该日志确由 `CAND:139-144` 这条路径、针对 `<local>/isi0102/guard-probe` 夹具产生。

### 3.4 它证明了什么

| 已证明 | 依据 |
|---|---|
| 当运行目录存在"有派发无结果"的场次时，候选 runner 会**拒绝继续**（非零退出） | 复算与 `LOG` 逐字节一致；`CAND:143-144` |
| 拒绝信息包含具体场次名（`incomplete-slot`），便于人工定位 | `LOG` 第 1 行 |
| 拒绝发生在付费路径之前（`run_paid` 调用在 `CAND:169`，门在 `CAND:144`） | 行序 + `CAND:148` 之后的 `--run-approved` 判断 |
| 该门不依赖 `--run-approved` 或 `--accept-inflight-overshoot-risk`，**默认预检就会跑** | `CAND:137-147` 位于 `CAND:148` 之前 |

### 3.5 它没有证明什么（证据链的薄弱处）

1. **只覆盖了两个拒绝条件中的一个**。夹具 `dispatch.json` 是 `{}`，没有 `result.json`，命中的是第一个析取项 `not result_path.exists()`；**`in_flight_llm_on_close=True` 这一支从未被这个测试触发**（虽然代码上两个条件共用同一个 `unresolved` 列表与同一条报错）。
2. **没有证明"已对账的场次会被放行"**。测试是负向的；不存在对应的正向用例（有 `result.json` 且 `in_flight_llm_on_close=False` → 继续）。也没有证明 `result.json` 里 `in_flight_llm_on_close` 字段缺失时（`.get(...)` 返回 `None`）会被正确视为"已对账"——这是合理默认，但未测。
3. **没有证明真实运行目录下的 `dispatch.json` 形态可通过**。夹具是 4 字节 `{}`，而真实派发文件由 `R2:552-564` 写入（含 `session_id`/`slot_cap_cny`/`guard_trigger_cny`/`state`）。测试只验证了"文件名与存在性"逻辑，没有验证真实载荷解析（本路径也确实不解析内容，只判断存在性——所以风险有限）。
4. **没有留下可复现的测试脚本**。审计在 `<local>/isi0102`（含 `checkpoint04/verify_closeout.py`）、`<local>/visureach-bm01` 与整个 `isi-integration` 树中检索该夹具/日志名，在可读文本文件中**未找到生成它的脚本或命令行记录**（检索存在少量二进制/编码跳过项，故此处为"未发现"而非"确证不存在"）；夹具 `guard-probe/` 位于工作区 `<local>/isi0102/` 下、**不在归档目录**中，因此公开归档里只有 86 字节日志，**没有输入夹具，无法从归档独立复现**。
5. **没有记录退出码、时间戳、完整命令、环境**。`LOG` 只有 stderr 文本；证据强度取决于"这条消息唯一存在于 `CAND:144`"（本审计在可读文本文件中检索：该字符串在 `<local>/visureach-bm01` 中 0 命中、在 `isi-integration` 中仅 `CAND:144` 与 `LOG` 两处），因此**文本唯一性可以佐证来源，但不能替代执行记录**。
6. **完全未覆盖预算守卫公式**。该测试不触发 `guard_trigger`、`slot_cap`、`soft_step_reserve`、`min_slot_start` 任何一行（`R2:535-541`、`R2:600-607`）。仓库中也不存在针对这些公式的单元测试；`R2` 未提供可注入的假时钟/假 usage 的测试缝。

**证据强度评级**：**弱—中等**。足以证明"这条拒绝门存在且按设计触发"，不足以证明"未结算/在途的全部语义都被覆盖"，更不足以支撑"预算守卫已被测试"。

---

## 4. 结论（Verdict）与残余风险

### 4.1 判定

**对"`ready_for_approval` 候选、且现在不跑付费实验"这一状态：披露充分（adequate）。**
理由：
1. 守卫的真实性质（post-step proxy，非服务方硬上限）在**代码 docstring、计划正文、候选锁 `open_risks`、预检输出**四处一致披露，无美化或隐藏（`R2:502-509`、`CAND:1-6`、`CAND:145-147`、`PLAN:38-44`、`LOCK:165,172`）。
2. 在途中断风险已明确写出"服务方计费可能高于本地收据"，并写明"不能把未记录用量当成零"与"必须先核对服务方账单"（`PLAN:39-44`、`PLAN:56`）。
3. 技术开关被明确降级为"技术门槛"，不冒充用户批准（`PLAN:45-46`、`CAND:148-153`）。
4. 当前 `paid_model_calls = 0`（`LOCK:141`、`precheck.log:26`），本轮不产生任何费用，上述理论超额风险**在本状态下暴露为零**。

**但它不足以作为"批准 CNY 2.00 付费批次"的充分依据。** 若用户批准执行，需要额外补齐第 4.2 节的 2、3、5 项。

### 4.2 残余风险（按严重度排序）

| # | 残余风险 | 证据 | 严重度 |
|---|---|---|---|
| 1 | **理论最坏累计可超过批准额**：按 0.56 极端步构造，三场最坏 ≈ CNY 2.36 = 批准额 2.00 的 118%；单场最坏 1.46 = 单场上限 0.90 的 162%。计划未给出该量化上界，只给"若必须绝不超出应确认硬额度"的条件句。 | `R2:505`、`R2:541`、`CAND:168-170`、`PLAN:42-44` + 本审计复算 | 高（仅在付费时兑现） |
| 2 | **批次预留 CNY 0.15 < 单步极端 CNY 0.56（约 1/3.7）**，预留不足以吸收一次极端步；且 `guard_trigger` 只在 `remaining < per_run_cap` 时才提前，前几场不启用预留。 | `R2:541`、`CAND:168-170` | 高（仅在付费时兑现） |
| 3 | **无服务方硬额度核验动作**。计划把"确认服务方硬额度"写成条件建议，未列为批准前置项，也无任何证据表明已查询服务方配额能力。 | `PLAN:44-45` | 中 |
| 4 | **`min_slot_start = 0.25 < 0.56`**：允许在"剩余额度不足一个理论极端步"时开新场，`stopping to avoid doomed overshoot` 的告警措辞与阈值不匹配。 | `R2:494`、`R2:537` | 中 |
| 5 | **负向测试证据薄**：只覆盖一个析取项；无正向用例；无测试脚本；夹具未入归档；无退出码/时间戳记录；对守卫公式零覆盖。 | §3.4/§3.5、`LOG`、`CAND:137-144` | 中 |
| 6 | **在途归因不精确**：`budget_guard` 路径本身无在途请求（`R2:589-590` 先清零），真实在途中断发生在看门狗/技术失败路径。批准文本若照抄"守卫生效会中断在途请求"会产生误导。 | `R2:589-590,600-607,615-621`、`R1:253-263` | 低—中 |
| 7 | **文档/证据小瑕疵**：`LOCK:169` 写 `"evidence": "results/agent_preflight_checkpoint04.log"`，但归档中实际文件是 `results/agent_preflight_checkpoint04.json`（`.log` 不存在）；历史规范 `METRIC_SPECIFICATION.md:148` 写 `MIN_SLOT_START_CNY = 0.35` 与字段 `in_flight_abort_risk`，与冻结协调器实际的 `min_slot_start_cny = 0.25` 和 `in_flight_llm_on_close` 不一致（旧文档未随代码更新）。 | `LOCK:169`、`METRIC_SPECIFICATION.md:148`、`R2:494,657` | 低 |
| 8 | **代理值 ≠ 账单**：所有"已花/剩余"均为 `PEAK` 费率表折算（含写死汇率 7.50），与服务方实际结算可能双向偏差；实际偏低时守卫会"花得比记账更少"，偏高时相反。 | `R1:46-52,77-78`、`R2:595` | 低（已披露） |

### 4.3 若进入付费阶段的建议（不改代码，仅批准条件）

1. 在批准文本中写明：**批准额 CNY 2.00 是代理值上限，不构成硬扣费上限**；接受的最坏情形是"约 118%（≈CNY 2.36）"或先取得服务方硬额度，二选一。
2. 把 `--accept-inflight-overshoot-risk` 的语义写进批准记录：它只证明"已知风险"，不等于"已授权超额"。
3. 若要提高证据强度，补一条正向用例（`result.json` 存在且 `in_flight_llm_on_close=False` → 放行）与一条 `in_flight_llm_on_close=True` → 拒绝的用例，并把夹具入归档。
4. 把 `LOCK:169` 的 `.log` 修正为 `.json`；同步或标注 `METRIC_SPECIFICATION.md:148` 的旧常量。

---

## 附录 A：证据清单与可复核命令

| 证据 | 位置 | 复核方式 |
|---|---|---|
| 计量点在 `assistant/message` 之后 | `R2:589-607` | 读取该行段 |
| 在途标志置位/清零 | `R2:581-582`、`R2:608-610`、`R2:618` | 同上 |
| 三公式 | `R2:494-495`、`R2:520-524`、`R2:535-541` | 同上 |
| 在途 docstring（含 0.56） | `R2:502-509` | 同上 |
| 强制关闭 | `R2:621`、`R1:253-263` | 同上 |
| 费率表与 `cost_usd` | `R1:46-52`、`R1:77-78` | 同上 |
| 候选接线（0.90 / 0.15 / 0.25 / cap−0.15） | `CAND:168-172` | 同上 |
| 付费前置门 | `CAND:148-155` | 同上 |
| 未结算/在途拒绝门 | `CAND:137-144` | 同上 |
| 计划披露正文 | `PLAN:34-46` | 同上 |
| 锁内 `open_risks` | `LOCK:171-176`（第 172 行为 0.56 条目） | 同上 |
| 预检产物 | `precheck.log:1-28`（`paid_model_calls` 在 26 行、`budget_guard` 在 27 行） | 同上 |
| 负向日志 | `LOG:1` | `od -c` 见 §3.1 |
| 夹具 | `<local>/isi0102/guard-probe/incomplete-slot/dispatch.json`（4 字节 `{}`） | `od -c` |
| 历史单步均值 | `<local>/runs_sys_b2/T02_corner_indicator__C/auto_summary.json`、`.../T12_m01_open_observation__C/auto_summary.json` | 读取 `model_steps` 与 `peak_proxy_cny` |

**本审计未做**：未执行 `agent_experiment_runner.py` 的任何付费分支；未调用模型；未修改 `R1`/`R2`/`SO01`/`CAND`/`PLAN`/`LOCK`/`LOG`/夹具；除本文件外无任何写入。
