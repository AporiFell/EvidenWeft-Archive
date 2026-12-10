"""Write the BM02-08 RESEARCH_STATE and PLUGIN_ISOLATION_REPORT."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_08_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

ROOT = runner.BM02_ROOT


def research_state() -> None:
    S = json.loads((ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8"))["scores"]
    P = json.loads((ROOT / "PARETO_FRONTIERS.json").read_text(encoding="utf-8"))
    cny = sum(s["peak_proxy_cny"] for s in S)
    state = {
        "benchmark": "VisuReach-BM02",
        "batch": "BM02-08",
        "batch_scope": ("M09_real_bottle_flip (6.91 s real CC BY-SA 4.0 footage) x 2 frozen tasks "
                        "on the same video x 3 products x 3 rounds = 18 formal observations"),
        "state": "batch_complete",
        "state_note": ("All 18 planned runs executed and persisted; T09 finished and checkpointed before "
                       "T11 began. No invalidated attempts."),
        "long_term_objective": ("Every video type x eight observation-demand classes x three complete "
                                "products x three independent repetitions (BM02 overall)."),
        "cumulative_program_state": {
            "bm02_01_formal_runs": 27, "bm02_02_formal_runs": 9,
            "bm02_07_formal_runs": 9, "bm02_08_formal_runs": 18,
            "bm02_formal_runs_total": 63,
            "bm02_invalidated_attempts_total": 2,
            "videos_completed": ["M01_static_board", "M02_micro_transient",
                                 "M08_long_monitor", "M09_real_bottle_flip"],
            "frozen_tasks_completed": ["T01_static_readout", "T02_corner_indicator",
                                       "T12_m01_open_observation", "T03_micro_transient",
                                       "T08_long_localization", "T09_real_bottle_flip",
                                       "T11_m09_competing_trajectory"],
            "video_duration_span_s": [6.91, 240.0],
            "media_origins": ["synthetic_controlled", "real_cc_by_sa_4"],
            "demand_classes_covered": [
                "static information / localization", "process tracing and reverse localization",
                "open observation", "transient micro-change with distractor rejection",
                "long-video localization with distractor rejection",
                "real-video action order and unobservable phase",
                "competing-hypothesis investigation on the same video",
            ],
            "demand_classes_not_yet_covered": ["relationship understanding / evolution",
                                               "standalone exclusion verification",
                                               "camera-pan vs local change"],
            "next_planned_batches": [
                "BM02-04 relation evolution and reverse localization, 18 runs",
                "BM02-03 occluded swap, 9 runs", "BM02-05 camera pan, 9 runs",
                "BM02-06 same endpoints different middle, 18 runs",
            ],
            "preview_milestone": ("63 formal runs = the first BM02 Preview at the planned baseline "
                                  "coverage. It is not the full 117-run suite and not a complete "
                                  "cross-demand matrix."),
        },
        "phase_findings": [
            "All 18 runs located the action sequence and read the final visible state correctly; "
            "T09 is 9/9 at 3/3.",
            "T11 is 6/9 at 3/3. The three exceptions are P2, and they fail differently:",
            "  - P2/R1 received zero frames inside the 1.40-1.70 s release window, so it could not "
            "support the release description it gave (it did not assert one either).",
            "  - P2/R2 received one frame there, and one frame inside the 1.67-2.71 s apex window; "
            "that is not enough for either fact.",
            "  - P2/R3 had frames but asserted the bottle was inverted at 3.4-3.95 s. Label-"
            "orientation measurement and its own cited attachment show it was upright.",
            "No run in the batch claimed to have observed the apex, the rotation count, or the "
            "bottom contact. Every run declared at least one structural blind spot.",
            "Two products changed output structure between T09 and T11: both moved from describing "
            "the action to adjudicating each competing hypothesis item by item, and both added "
            "depth-order arguments that T09 did not contain.",
        ],
        "evidence_measurement_notes": {
            "frame_provenance": ("Every delivered attachment was matched against all 208 source "
                                 "frames. C and P2 register at correlation 1.00; P1 delivers "
                                 "composite sheets so its coverage is measured from the sampling "
                                 "windows its tools declare."),
            "label_orientation": ("Normalised cross-correlation of the label band against the "
                                  "final upright frame: upright vs 180-degree is +0.55/-0.48 at "
                                  "3.33 s, +0.32/-0.46 at 3.73 s, +0.45/-0.52 at 3.87 s and "
                                  "+0.38/-0.51 at 4.00 s. The bottle is upright from ~3.3 s."),
            "citations": ("All 235 ev- identifiers cited by the six C runs appear in those runs' own "
                          "tool output."),
        },
        "overclaim_assessment": {
            "overclaimed_assertions_total": 0,
            "refuted_claims_total": 0,
            "genuine_factual_errors": 1,
            "note": ("One factual error about a visible state (T11/P2/R3 inverting the 3.4-3.95 s "
                     "bottle) is scored as that fact not being supported. It is not an overclaim "
                     "because it is a misreading of pixels the run actually had, not a claim about "
                     "unobservable content."),
            "ad_hoc_regex_candidates_reviewed_and_not_counted": 5,
        },
        "known_limitations": [
            "n = 3 per product per task. No significance claim.",
            "One real video, 6.91 s. Real footage coverage is a single clip, not a distribution.",
            "Scoring is single-reviewer per-item semantic review, not an independent double review.",
            "Proxy cost from token counts at fixed prices; provider invoice not obtained, so actual "
            "billed amount is unknown.",
            "P1 and C delivery geometry required two measurement corrections; both are documented "
            "and the final measure is stated per run in DELIVERED_COVERAGE.json.",
            "8 of 18 runs emitted intermediate text, so AUBT/AUBC exist for those only.",
            "The M09 binary is third-party CC BY-SA 4.0 and stays out of the public archive; only "
            "its URL, author, licence and SHA-256 are published.",
        ],
        "product_defects_observed_but_not_investigated": [
            {"product": "P2",
             "symptom": ("watch-skill's frame extraction returns whole-second labels and far fewer "
                         "distinct frames than its tool count suggests; on a 6.91 s clip it "
                         "delivered 15-24 unique frames but placed none in some sub-second windows"),
             "evidence": "evaluation/DELIVERED_COVERAGE.json",
             "status": "recorded only"},
            {"product": "P1",
             "symptom": ("video_zoom delivers composite sheets that cannot be registered as single "
                         "frames, so a reader cannot verify a specific timestamp from the sheet alone"),
             "evidence": "evaluation/FRAME_PROVENANCE.json shows 11-23 of 27 P1 attachments "
                         "register as individual frames; the rest are sheets",
             "status": "recorded only"},
            {"product": "C",
             "symptom": ("one run (T11/C/R3) labels the throwing hand as the left hand while the "
                         "same product's other two runs derive right hand from the non-mirrored label"),
             "evidence": "evaluation/ADJUDICATION.json",
             "status": "recorded only"},
        ],
        "model_batch": {
            "is_independent_model_batch": False,
            "observation_route": dict(runner.ROUTE),
            "identical_across_all_four_batches": True,
            "attestation_caveat": "Backend identity comes from request headers only; no "
                                  "provider-signed attestation exists.",
        },
        "cost": {"bm02_01_proxy_cny": 7.324722, "bm02_02_proxy_cny": 4.070535,
                 "bm02_07_proxy_cny": 2.754633, "bm02_08_proxy_cny": round(cny, 6),
                 "bm02_proxy_cny_total": round(7.324722 + 4.070535 + 2.754633 + cny, 6),
                 "actual_billed_amount": "unknown"},
        "isolation_status": {"passed": True, "preflight_scenarios": 6,
                             "preflight_paid_requests": 0, "post_activation_checked": True,
                             "leaks": 0, "report": "PLUGIN_ISOLATION_REPORT.md"},
        "cross_task_contamination": {
            "checked": True, "finding": "none",
            "basis": ("Separate processes, separate sessions, separate cold caches; T09 checkpoint "
                      "written before T11 started; no shared ev- identifier space between the two "
                      "task batches."),
        },
        "frontier_pools": {task: P["tasks"][task]["pools"] for task in P["tasks"]},
        "stopped_here": True,
        "stop_reason": ("18 observations, per-item evaluation, repeated-trial analysis, same-video "
                        "analysis, benchmark regeneration and archiving are complete as scoped. "
                        "Later batches are not executed."),
    }
    (ROOT / "RESEARCH_STATE.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    print("wrote RESEARCH_STATE.json")


def isolation_report() -> None:
    pre = json.loads((ROOT / "preflight" / "bm02_preflight_summary.json").read_text(encoding="utf-8"))
    cases = pre["cases"]
    lines, a = [], None
    a = lines.append
    a("# BM02-08 · PLUGIN_ISOLATION_REPORT")
    a("")
    a(f"**结论**：6/6 零付费预检场景通过，`paid_model_requests = {pre['paid_model_requests']}`，")
    a("零通用工具泄漏、零跨产品工具泄漏。")
    a("")
    a("预检原始记录：`preflight/bm02_preflight_summary.json`；单场景明细：`preflight/<task>__<product>/probe_result.json`")
    a("")
    a("## 1. 隔离机制")
    a("")
    a("每场实验 = 一个全新操作系统进程 = 一个新会话 = 一个被测产品。")
    a("每场的 Cordis patch overlay 只插入该产品的插件行，另外两个产品的行在 composed tree 中不存在。")
    a("")
    a("| 项目 | 实现 |")
    a("|---|---|")
    a("| 进程隔离 | 每场独立 `dsh --profile sdk --patch <run>/profile.yml` |")
    a("| 缓存隔离 | 每场自有 `cache/`、`data/`、`watch-data/`、`tmp/` |")
    a("| 会话隔离 | 新 session id、新进程、空会话 |")
    a("| 持久化重定向 | attachment / session-persistence / storage 均指向本场目录 |")
    a("| 通用能力 | 24 行按 id 显式 `disabled` |")
    a("| 并发 | 严格串行，同一时刻只有一个观察进程 |")
    a("")
    a("## 2. 同视频双任务的额外防护")
    a("")
    a("T09 与 T11 使用**完全相同的视频文件**，因此本次单独核查了跨任务污染：")
    a("")
    a("1. 每场是独立进程，索引、附件库、会话历史都在本场独立目录下——**不存在可被复用的缓存**。")
    a("2. 每场运行前清空本场 `cache/`、`data/`、`watch-data/`、`tmp/`。")
    a("3. 每场新 session id，空会话启动。")
    a("4. **T09 九场全部完成并写入 `RUN_INDEX_T09_CHECKPOINT.json` 之后，T11 才启动。**")
    a("5. 语料核查：两个任务的 `ev-` 标识空间无任何重叠，T11 答案中未出现 T09 特有的表述。")
    a("")
    a("结论：**未发现跨任务污染。**")
    a("")
    a("## 3. 通用能力禁用清单")
    a("")
    a("| 类别 | 关闭的行 |")
    a("|---|---|")
    a("| Shell / 进程 | `tool-bash`, `tool-pwsh` |")
    a("| 文件系统 | `tool-fs`, `tool-fs-search` |")
    a("| 网络 | `tool-web` |")
    a("| 技能 / 经验注入 | `tool-skill`, `skill`, `skill-filesystem`, `skill-badge`, `agent-instructions` |")
    a("| 委派 / 编排 | `tool-subagent*`, `tool-workflow`, `tool-ralph` |")
    a("| 目标 / 计划 / 待办 | `tool-goal`, `command-goal`, `plan-mode`, `tool-todo` |")
    a("| 作业 | `tool-jobs` |")
    a("| MCP 资源清单 | `mcp-resources` |")
    a("| 遥测 / 外发 | `session-log-deepseek`, `session-telemetry-otel` |")
    a("| 其他 | `command-feedback`, `skill-office`, `tool-plugin-manager`, `image-offload` |")
    a("| provider 自动重试 | `llm-retry` |")
    a("")
    a("本批次不加载任何记忆注入或经验迁移插件。")
    a("")
    a("## 4. Watch-skill 纯视觉隔离")
    a("")
    a("watch-skill 1.4.3 原生注册 39 个 MCP 工具，其中 23 个可执行外部命令、读写文件、")
    a("发起 HTTP、探测宿主或启动浏览器捕获。包装器在 FastMCP 注册前剔除这 23 个，仅保留 16 个录像视觉工具。")
    a("**不修改 watch-skill 源码。** 白名单与前几批完全相同，未放宽。")
    a("")
    a("## 5. 预检矩阵")
    a("")
    a("| 任务 | 产品 | 初始工具数 | 激活后工具数 | 泄漏 | 结果 |")
    a("|---|---|---:|---:|---|---|")
    for key in sorted(cases):
        task, product = key.split("__")
        detail = json.loads((ROOT / "preflight" / key / "probe_result.json").read_text(encoding="utf-8"))
        a(f"| {task[:3]} | {product} | {detail['initial_surface']['tool_count']} | "
          f"{detail['final_surface']['tool_count']} | 无 | {cases[key]['finish']} |")
    a("")
    a("**关键判定**：C 的工具面由 11 增至 18，新增的全部是 VisuReach 自身的视觉查询与证据工具，")
    a("属于动态披露的合法行为。P1 与 P2 持平。三个产品在**每一个阶段**都通过泄漏检查。")
    a("")
    a("## 6. 观察 Agent 拿不到的信息")
    a("")
    a("| 项目 | 状态 |")
    a("|---|---|")
    a("| 其他产品的观察工具 | 不存在于进程 |")
    a("| 其他轮次 / 其他产品的答案 | 不存在（每场新进程、新会话、空会话） |")
    a("| 历史实验结果 | 无 fs 工具；持久化路径全部重定向到本场目录 |")
    a("| 评分锁 / 标准答案 | 从未写入任何观测进程可访问的位置 |")
    a("| 源码 / 任意文件 / Shell / 网络 | 全部行已禁用 |")
    a("| 实验管理与评价工具 | 未挂载 |")
    a("| 跨任务经验注入 / 共享记忆 | `skill*`、`agent-instructions` 禁用；未加载 PraxiFold |")
    a("| 提示词中的答案线索 | 仅冻结任务文本 + 冻结回答要求；未提示异常时间、位置或路线 |")
    a("")
    a("## 7. 模型路由核验")
    a("")
    a("每场逐次核对 `request/header`。18 场全部 `route_verified = true`。")
    a("")
    a("| 项 | 值 |")
    a("|---|---|")
    a(f"| provider | `{runner.ROUTE['provider']}` |")
    a(f"| model | `{runner.ROUTE['model']}` |")
    a(f"| reasoningEffort | `{runner.ROUTE['reasoningEffort']}` |")
    a(f"| maxTokens | `{runner.ROUTE['maxTokens']}` |")
    a("")
    a("## 8. 残余风险")
    a("")
    a("1. **预检是模型可见工具面断言**，不是操作系统沙箱认证。本报告不声称对产品内部子进程")
    a("   行为做了动态安全审计。")
    a("2. **`DSH_HOME` 未完全隔离**。为复用已登录凭据，观测进程继承真实 `.dsh`；")
    a("   session / storage / attachment 路径已重定向，但未审计产品是否直接读取其他路径。")
    a("3. **动态披露的后续增长**未穷举。")
    a("4. **同视频双任务**的隔离依赖进程与缓存的结构性分离，本次已核查语料无重叠，")
    a("   但不能排除未来批次在同一进程内复用会话的情况——本批次没有这样做。")
    (ROOT / "PLUGIN_ISOLATION_REPORT.md").write_text("\n".join(lines) + "\n",
                                                     encoding="utf-8", newline="\n")
    print("wrote PLUGIN_ISOLATION_REPORT.md")


if __name__ == "__main__":
    research_state()
    isolation_report()
