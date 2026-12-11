// Recompute BM02 token supplement from the frozen public receipts, no model calls.
import fs from "node:fs";
import path from "node:path";
const ref="e78cdabf09af45101ff4cc1f4b5b4337db8edf12";
const paths=[
  "bm02/01/observations/bm02_01_27_receipts_sanitized.json",
  "bm02/02/observations/bm02_02_9_receipts_sanitized.json",
  "bm02/07/observations/bm02_07_9_receipts_sanitized.json",
  "bm02/08/observations/bm02_08_18_receipts_sanitized.json",
  "bm02/benchmark/PARETO_DIAGNOSTICS.json"
];
function derive(inputs,ref){
const [a,b,c,d,diag]=inputs,records=[a,b,c,d].flatMap(x=>x.runs),keys=["inputTokens","cacheReadTokens","cacheWriteTokens","outputTokens","totalTokens"],map=new Map(records.map(r=>[r.run_id,r]));
if(records.length!==63||map.size!==63||diag.rows.length!==63||new Set(diag.rows.map(r=>r.run_id)).size!==63)throw Error("incomplete/duplicate grid");
const rows=diag.rows.map(r=>{const s=map.get(r.run_id),u=s?.usage;if(!s||s.condition!==r.product||s.task_id!==r.task_id||s.round!==r.round||keys.some(k=>!Number.isSafeInteger(u?.[k])||u[k]<0)||keys.slice(0,4).reduce((t,k)=>t+u[k],0)!==u.totalTokens)throw Error("invalid usage: "+r.run_id);
const cost=(u.inputTokens*.3+u.cacheReadTokens*.006+u.cacheWriteTokens*.3+u.outputTokens*1.2)*7.5/1e6;if(Math.abs(cost-r.peak_proxy_cny)>0.00000051)throw Error("cost mismatch "+r.run_id);
return {...r,...Object.fromEntries(keys.map(k=>[k,u[k]])),nonCacheReadTokens:u.inputTokens+u.cacheWriteTokens+u.outputTokens};});
const products=["C","P1","P2"],pnames={C:"VisuReach CP04",P1:"Storyboard",P2:"Watch-skill"},tasks=[...new Set(rows.map(r=>r.task_id))],views=["archive","review"],pools=["S","Z","CZ","CZ-tool0"];
const u=(r,b)=>b==="archive"?r.archived_understanding:r.understanding,z=(r,b)=>r.refuted_claims_count===0&&r.overclaimed_assertions_count===0&&!r.pending_claim&&!r.known_overclaim&&(b==="archive"||!r.documented_fact_error);
const eligible=(r,p,b)=>p==="S"||z(r,b)&&(p==="Z"||u(r,b)===1&&(p==="CZ"||p==="CZ-tool0"&&r.tool_errors===0));
const axes={ProductTokens:["wall_seconds","totalTokens"],ToolTimeTokens:["tool_wall_union_s","totalTokens"],TokenClasses:["nonCacheReadTokens","cacheReadTokens"],OutputTokens:["outputTokens","totalTokens"]};
const frontier=(rs,ks,p,b)=>{const q=rs.filter(r=>eligible(r,p,b)&&Number.isFinite(u(r,b))&&ks.every(k=>Number.isFinite(r[k])));return q.filter(r=>!q.some(s=>s!==r&&u(s,b)>=u(r,b)&&ks.every(k=>s[k]<=r[k])&&(u(s,b)>u(r,b)||ks.some(k=>s[k]<r[k])))).sort((a,b)=>a[ks[0]]-b[ks[0]]||a.run_id.localeCompare(b.run_id)).map(r=>r.run_id);};
const fronts=Object.fromEntries(tasks.map(t=>[t,Object.fromEntries(Object.entries(axes).map(([n,ks])=>[n,Object.fromEntries(views.map(b=>[b,Object.fromEntries(pools.map(p=>[p,frontier(rows.filter(r=>r.task_id===t),ks,p,b)]))]))]))]));
const summary=Object.fromEntries(products.map(p=>{const rr=rows.filter(r=>r.product===p);if(rr.length!==21)throw Error("bad product count");return [p,{n:rr.length,...Object.fromEntries([...keys,"nonCacheReadTokens"].map(k=>[k,rr.reduce((s,r)=>s+r[k],0)])),product_token_cz_tasks:tasks.filter(t=>fronts[t].ProductTokens.review.CZ.some(id=>rows.find(r=>r.run_id===id).product===p)).length,tool_token_cz_tasks:tasks.filter(t=>fronts[t].ToolTimeTokens.review.CZ.some(id=>rows.find(r=>r.run_id===id).product===p)).length}];}));
const num=x=>x.toLocaleString("en-US"),median=(rr,k)=>rr.map(r=>r[k]).sort((a,b)=>a-b)[1];
let md=`# BM02 — Recorded token usage / 实测 Token 用量\n\nPost-publication supplementary analysis of the same 63 formal runs, pinned source \`${ref}\`. No new model calls or scoring changes. All 63 receipt IDs match the diagnostic grid; all four disjoint token classes sum to recorded totalTokens; all recomputed proxy costs match the published per-run values within rounding (0.00000051 CNY). The two invalid attempts are excluded, consistently with the formal grid.\n\n基于原有 63 场正式实验的补充统计，未新增模型调用、评分或实验。四类互斥 Token 用量来自脱敏收据，逐场校验总量及冻结费用公式。Token 用量为 SDK 记录的全会话累计值，包含缓存读取及重复上下文，不是独立文本长度、实际账单或硬件算力。仅适合同一路由、相同统计定义下的描述性对比；不同模型的 tokenizer 和缓存计量不一定可比。\n\n**Metric policy / 指标口径：** Monetary proxy cost remains the primary economic metric; token usage and token-based frontiers are supplementary. [DeepSeek's peak/off-peak pricing](https://api-docs.deepseek.com/quick_start/pricing/) may affect actual charges; the original cost metric uses a common frozen rate and is relative reference only, not actual billing. 金额代理成本仍为主要经济指标，Token 为辅助指标。峰谷定价可能影响实际费用，冻结统一单价下的金额仅供相对比较参考。

## Aggregate usage / 总用量（21 runs per product）\n\n| Product | Input | Cache read | Cache write | Output | Total tokens | Non-cache-read tokens | Mean total / run |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n`;
for(const p of products){const s=summary[p];md+=`| ${pnames[p]} | ${num(s.inputTokens)} | ${num(s.cacheReadTokens)} | ${num(s.cacheWriteTokens)} | ${num(s.outputTokens)} | **${num(s.totalTokens)}** | ${num(s.nonCacheReadTokens)} | ${num(Math.round(s.totalTokens/s.n))} |\n`;}
md+=`\nNon-cache-read tokens = input + cache write + output. This is a separate unweighted usage diagnostic, not a cost equivalent. Cache reads are not free by definition. Frozen proxy prices in USD per million: input 0.30, cache read 0.006, cache write 0.30, output 1.20; CNY/USD 7.5. Actual billing unknown. See [reproducibility boundaries](REPRODUCIBILITY.md).\n\n## Task-local median token use / 逐任务中位数\n\n| Task | Product | Total tokens | Non-cache-read tokens | Output tokens |\n|---|---|---:|---:|---:|\n`;
for(const t of tasks)for(const p of products){const rr=rows.filter(r=>r.task_id===t&&r.product===p);if(rr.length!==3)throw Error("bad cell");md+=`| ${t.split("_")[0]} | ${pnames[p]} | ${num(median(rr,"totalTokens"))} | ${num(median(rr,"nonCacheReadTokens"))} | ${num(median(rr,"outputTokens"))} |\n`;}
md+=`\nMedians are descriptive, not stitched Pareto points.\n\n## Token-based Pareto fronts / Token 帕累托前沿\n\nMaximize supported understanding, minimize listed axes, within each task. Eligibility and reviewed/archived scores match the frozen publication. The following is the reviewed CZ view; all S/Z/CZ/CZ-tool0 views are in [TOKEN_DIAGNOSTICS.json](TOKEN_DIAGNOSTICS.json). Original CNY-based frontiers remain unchanged. End-to-end timing is reference-only; tool time remains hardware- and workload-dependent.\n\n| Task | Total tokens + end-to-end time (CZ) | Total tokens + tool time (CZ) | Non-cache-read + cache-read tokens (CZ) |\n|---|---|---|---|\n`;
const short=ids=>ids.map(id=>{const r=rows.find(x=>x.run_id===id);return r.product+" R"+r.round;}).join(", ")||"None";
for(const t of tasks)md+=`| ${t.split("_")[0]} | ${short(fronts[t].ProductTokens.review.CZ)} | ${short(fronts[t].ToolTimeTokens.review.CZ)} | ${short(fronts[t].TokenClasses.review.CZ)} |\n`;
md+=`\nC = VisuReach CP04; P1 = Storyboard; P2 = Watch-skill. A membership count is not an overall score. No pooled cross-task dominance.\n\n| Product | Product-token CZ tasks | Tool-time-token CZ tasks |\n|---|---:|---:|\n`;for(const p of products)md+=`| ${pnames[p]} | ${summary[p].product_token_cz_tasks}/7 | ${summary[p].tool_token_cz_tasks}/7 |\n`;
md+=`\n## Rebuild / 复现\n\nCheck out the frozen source \`${ref}\` and run the separately published [generator](tools/bm02_token_report.mjs) against that checkout. The script accepts the frozen source directory and an output directory. It reads only archived JSON, never invokes a model. See [original benchmark](BENCHMARK.md).\n`;
return {md,data:{schema:"bm02-token-supplement-v1",source:ref,formal_runs:63,invalid_attempts_excluded:2,validation:"63/63 matched; token sum and frozen proxy cost checked",axes,score_views:views,eligibility:pools,summary,rows,fronts}};
}
const [source,output]=process.argv.slice(2);
if(!source||!output)throw Error("usage: node bm02_token_report.mjs <frozen-source-dir> <output-dir>");
const out=derive(paths.map(p=>JSON.parse(fs.readFileSync(path.join(source,p),"utf8"))),ref);
fs.mkdirSync(output,{recursive:true});
fs.writeFileSync(path.join(output,"TOKEN_USAGE.md"),out.md);
fs.writeFileSync(path.join(output,"TOKEN_DIAGNOSTICS.json"),JSON.stringify(out.data,null,2)+"\n");
