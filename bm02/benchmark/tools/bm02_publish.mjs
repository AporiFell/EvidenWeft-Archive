// Portable BM02 publication generator; reads only tracked archives.
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"../../..");
const inputs=[
  "bm02/benchmark/BENCHMARK_AGGREGATE_RESULTS.json",
  "bm02/02/evaluations/SCORES_WITH_FOUR_FACT.json",
  "bm02/01-audit/ADJUDICATION_REVISION.json",
  "bm02/08/evaluations/ADJUDICATION.json",
  "bm02/08/evaluations/CURVES.json",
  "bm02/01/evaluations/BEHAVIOUR.json",
  "bm02/02/evaluations/BEHAVIOUR.json",
  "bm02/07/evaluations/BEHAVIOUR.json",
  "bm02/08/evaluations/BEHAVIOUR.json"
];
function publish(input,source){
 const [a,f,ad,ad8,curves,...beh]=input;
 const four=new Map(f.runs.map(r=>[r.run_id,r.restored_four_fact.supported_fact_coverage]));
 const pending=new Set(ad.revised_status.runs_pending_arbitration),over=new Set(ad.revised_status.runs_with_genuine_overclaim);
 const actualErrors=new Map(beh.flatMap(b=>b.records.map(r=>[r.run_id,r.reliability?.tool_error_count??r.reliability?.tool_errors??null])));
 const factual=new Set([...ad8.genuine_factual_errors.map(r=>r.run_id),"T03_micro_transient__P1__R3"]);
 const rows=a.all_points.map(p=>({...p,archived_understanding:p.understanding,understanding:four.get(p.run_id)??p.understanding,archived_tool_errors:p.tool_errors,tool_errors:actualErrors.get(p.run_id)??null,pending_claim:pending.has(p.run_id),known_overclaim:over.has(p.run_id),documented_fact_error:factual.has(p.run_id)}));
 const tasks=Object.keys(a.per_task),short=t=>t.split("_")[0],pnames={C:"VisuReach CP04",P1:"Storyboard",P2:"Watch-skill"},colors={C:"#087e73",P1:"#3966bc",P2:"#b26a19"},titles={T01:"Static readout",T02:"Local state sequence",T12:"Open observation",T03:"Micro-transient",T08:"Long-video localization",T09:"Real action sequence",T11:"Competing explanations"};
 const axes={Product:["wall_seconds","peak_proxy_cny"],"Tool economy":["tool_wall_union_s","peak_proxy_cny"],"Model economy":["model_wait_seconds","peak_proxy_cny"],"Time split":["tool_wall_union_s","model_wait_seconds"],Resources:["cpu_total_seconds","peak_rss_mb"],Engineering:["tool_wall_union_s","cpu_total_seconds","peak_rss_mb"]},pools=["S","Z","CZ","CZ-tool0"];
 const labels={wall_seconds:"End-to-end time (s)",peak_proxy_cny:"Proxy cost (CNY)",tool_wall_union_s:"Tool wall time (s)",model_wait_seconds:"Model wait (s)",cpu_total_seconds:"CPU time (s)",peak_rss_mb:"Peak RSS (MiB)"};
 const name=r=>r.product+" R"+r.round, fmt=(v,n=2)=>Number.isFinite(v)?v.toFixed(n):"N/A",sum=(rs,k)=>rs.reduce((s,r)=>s+r[k],0),med=(rs,k)=>{let v=rs.map(r=>r[k]).filter(Number.isFinite).sort((a,b)=>a-b);return v.length?v.length%2?v[(v.length-1)/2]:(v[v.length/2-1]+v[v.length/2])/2:null;};
 const g=t=>rows.filter(r=>r.task_id===t),u=(r,b)=>b==="archive"?r.archived_understanding:r.understanding;
 const z=(r,b)=>r.refuted_claims_count===0&&r.overclaimed_assertions_count===0&&!r.pending_claim&&!r.known_overclaim&&(b==="archive"||!r.documented_fact_error);
 const eligible=(r,p,b="review")=>p==="S"||z(r,b)&&(p==="Z"||u(r,b)===1&&(p==="CZ"||p==="CZ-tool0"&&r.tool_errors===0));
 const front=(rs,keys,p,b="review")=>{let q=rs.filter(r=>eligible(r,p,b)&&Number.isFinite(u(r,b))&&keys.every(k=>Number.isFinite(r[k])));return q.filter(r=>!q.some(s=>s!==r&&u(s,b)>=u(r,b)&&keys.every(k=>s[k]<=r[k])&&(u(s,b)>u(r,b)||keys.some(k=>s[k]<r[k])))).sort((a,b)=>a[keys[0]]-b[keys[0]]||a.run_id.localeCompare(b.run_id));};
 const fs=(t,k,p="CZ",b="review")=>front(g(t),axes[k],p,b);
 if(rows.length!==a.formal_runs_total||new Set(rows.map(r=>r.run_id)).size!==rows.length||tasks.some(t=>["C","P1","P2"].some(p=>g(t).filter(r=>r.product===p).length!==3)))throw Error("Incomplete or duplicated observation grid");
 if(four.size!==9||actualErrors.size!==rows.length||rows.some(r=>!Number.isFinite(r.tool_errors)))throw Error("Missing review or reliability record");
 const changed=rows.filter(r=>r.archived_tool_errors!==r.tool_errors);
 const shortFront=(t,k,p="CZ",b="review")=>fs(t,k,p,b).map(name).join(", ")||"None";
 const matrix=Object.fromEntries(tasks.map(t=>[t,Object.fromEntries(Object.keys(axes).map(k=>[k,Object.fromEntries(["archive","review"].map(b=>[b,Object.fromEntries(pools.map(p=>[p,fs(t,k,p,b).map(r=>r.run_id)]))]))]))]));
 const counts=Object.fromEntries(["C","P1","P2"].map(p=>{let rs=rows.filter(r=>r.product===p);return [p,{n:rs.length,mean_u:sum(rs,"understanding")/rs.length,archived_mean_u:sum(rs,"archived_understanding")/rs.length,cz:rs.filter(r=>eligible(r,"CZ")).length,cz_tool0:rs.filter(r=>eligible(r,"CZ-tool0")).length,wall_sum_s:sum(rs,"wall_seconds"),cost_sum_cny:sum(rs,"peak_proxy_cny"),tool_errors:sum(rs,"tool_errors"),product_cz_tasks:tasks.filter(t=>fs(t,"Product").some(r=>r.product===p)).length,engineering_cz_tasks:tasks.filter(t=>fs(t,"Engineering").some(r=>r.product===p)).length}];}));
 const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
 const svgStart=(w,h,title)=>`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title><rect width="100%" height="100%" fill="#fff"/><g font-family="Arial, Helvetica, sans-serif" fill="#172d42">`;
 const tx=(x,y,s,size=13,extra="")=>`<text x="${x}" y="${y}" font-size="${size}" ${extra}>${esc(s)}</text>`;
 function plot(k){
  const cells=tasks.map(t=>({t,b:"review"}));if(k==="Product")cells.push({t:tasks.find(t=>short(t)==="T03"),b:"archive"});
  const W=1140,cw=352,ch=298,top=128,H=top+Math.ceil(cells.length/3)*ch+60;
  let out=svgStart(W,H,"BM02 | "+k+" Pareto frontiers");
  out+=tx(32,35,"BM02 / "+k+" Pareto frontiers",25,'font-weight="700"')+tx(32,60,"63 runs · 7 tasks · 3 products · 3 rounds / cell · task-local dominance",13,'fill="#526579"');
  let lx=35;for(let p of ["C","P1","P2"]){out+=`<circle cx="${lx}" cy="86" r="5" fill="${colors[p]}"/>`+tx(lx+12,90,pnames[p],12);lx+=180;}
  out+=`<circle cx="579" cy="86" r="8" fill="none" stroke="#233b50" stroke-width="2"/>`+tx(593,90,"CZ frontier",12)+`<rect x="715" y="81" width="10" height="10" fill="#8996a5" opacity=".5"/>`+tx(733,90,"Not CZ-eligible",12)+tx(35,111,k==="Engineering"?"Projection: tool wall time vs CPU; peak RSS also participates in dominance.":"Circle: full supported understanding and no counted semantic error. Rings: nondominated among CZ.",12,'fill="#526579"');
  const keys=axes[k],xk=keys[0],yk=keys[1];
  cells.forEach(({t,b},i)=>{
   let X=32+i%3*372,Y=top+Math.floor(i/3)*ch,rs=g(t).filter(r=>keys.every(key=>Number.isFinite(r[key]))),ff=fs(t,k,"CZ",b),ids=new Set(ff.map(r=>r.run_id));
   const x0=X+62,y0=Y+57,pw=270,ph=173;
   let xmax=Math.max(...rs.map(r=>r[xk]))*1.12,ymax=Math.max(...rs.map(r=>r[yk]))*1.12;
   const px=v=>x0+v/xmax*pw,py=v=>y0+ph-v/ymax*ph;
   out+=`<rect x="${X}" y="${Y}" width="${cw}" height="${ch-12}" rx="8" fill="#f7f9fc" stroke="#dce3eb"/>`+tx(X+12,Y+22,short(t)+" · "+titles[short(t)]+(b==="archive"?" (legacy)":""),14,'font-weight="700"')+tx(X+12,Y+43,labels[yk],11,'fill="#526579"');
   for(let j=0;j<=4;j++){let xx=x0+pw*j/4,yy=y0+ph*j/4;out+=`<path d="M${xx} ${y0}V${y0+ph} M${x0} ${yy}H${x0+pw}" stroke="#dce3eb" fill="none"/>`+tx(xx,y0+ph+16,fmt(xmax*j/4,xk==="peak_proxy_cny"?2:0),10,'text-anchor="middle" fill="#526579"')+tx(x0-6,yy+4,fmt(ymax*(1-j/4),yk==="peak_proxy_cny"?2:0),10,'text-anchor="end" fill="#526579"');}
   out+=`<path d="M${x0} ${y0}V${y0+ph}H${x0+pw}" stroke="#8292a2" fill="none"/>`;
   if(keys.length===2&&ff.length>1)out+=`<polyline points="${ff.map(r=>`${px(r[xk])},${py(r[yk])}`).join(" ")}" fill="none" stroke="#718296" stroke-dasharray="4 4" stroke-width="1.3"/>`;
   for(let r of rs){let x=px(r[xk]),y=py(r[yk]),ok=eligible(r,"CZ",b),col=colors[r.product];out+=`<g><title>${esc(name(r)+" | U="+fmt(u(r,b),3)+" | "+keys.map(k=>labels[k]+"="+fmt(r[k],4)).join(" | ")+" | tool errors="+r.tool_errors)}</title>${ok?`<circle cx="${x}" cy="${y}" r="5" fill="${col}" stroke="#fff" stroke-width=".9"/>`:`<rect x="${x-4}" y="${y-4}" width="8" height="8" fill="${col}" opacity=".45"/>`}${ids.has(r.run_id)?`<circle cx="${x}" cy="${y}" r="8.6" fill="none" stroke="${col}" stroke-width="2"/>`:""}</g>`;}
   out+=tx(x0+pw/2,Y+263,labels[xk],11,'text-anchor="middle" fill="#526579"')+tx(X+12,Y+279,"CZ: "+ff.map(name).join(", ")+(rs.length<9?" · "+rs.length+"/9 measured":""),10,'font-weight="600"');
  });
  out+=tx(32,H-34,"Review view: T03 restored four facts; T11/P2/R3 documented error excluded from Z/CZ. Legacy T03 shown separately.",11,'fill="#526579"')+tx(32,H-15,"Source: "+source.slice(0,12)+" · semantic CZ is not tool-error-free · no imputed coordinates",11,'fill="#526579"');
  return out+"</g></svg>\n";
 }
 function overview(){
  const W=1180,H=510,left=184,cw=136,top=108,rh=58;let s=svgStart(W,H,"BM02 diagnostic frontier matrix");
  s+=tx(24,36,"BM02 / Where each product is nondominated",25,'font-weight="700"')+tx(24,60,"Revised CZ · each cell lists actual nondominated rounds · complete supported understanding",13,'fill="#526579"');
  tasks.forEach((t,i)=>{s+=tx(left+cw*i+cw/2,95,short(t),14,'text-anchor="middle" font-weight="700"');});
  Object.keys(axes).forEach((k,j)=>{let Y=top+j*rh;s+=tx(24,Y+31,k,14,'font-weight="700"');tasks.forEach((t,i)=>{let X=left+i*cw,r=fs(t,k);s+=`<rect x="${X+2}" y="${Y}" width="${cw-5}" height="${rh-5}" rx="5" fill="#f4f7fa" stroke="#dce3eb"/>`;["C","P1","P2"].forEach((p,h)=>{let pr=r.filter(x=>x.product===p);if(pr.length)s+=tx(X+9,Y+14+h*15,p+" · "+pr.map(x=>"R"+x.round).join(" / "),11,`fill="${colors[p]}" font-weight="600"`);});});});
  s+=tx(24,H-33,"C: VisuReach   /   P1: Storyboard   /   P2: Watch-skill",12,'font-weight="700"')+tx(24,H-15,"Membership counts are not a composite score. Engineering includes tool time, CPU and RSS; source "+source.slice(0,12)+".",11,'fill="#526579"');return s+"</g></svg>\n";
 }
 const files={"pareto_product.svg":plot("Product"),"pareto_diagnostics.svg":overview()};
 const filenames={"Tool economy":"pareto_tool_economy.svg","Model economy":"pareto_model_economy.svg","Time split":"pareto_time_split.svg",Resources:"pareto_resources.svg",Engineering:"pareto_engineering.svg"};
 for(let [k,n] of Object.entries(filenames))files[n]=plot(k);
 const cs=Object.values(curves.curves),obs=cs.filter(r=>r.process_observability.curve_integrable).length,ints=cs.filter(r=>Number.isFinite(r.aubt_900s)&&Number.isFinite(r.aubc_1cny)).length;
 let md=`# BM02 | Autonomous Video Observation Benchmark

**Preview 02 · ${rows.length} formal observations · ${tasks.length} frozen tasks · 4 video sources · 3 complete products**

BM02 measures how an Agent autonomously acquires, revisits and grounds visual evidence with an external observation product. It is a system benchmark, not a standalone VLM leaderboard. This preview reaches the planned initial coverage milestone (${rows.length}/117 runs, 53.8% of the frozen suite); it does not establish general video-understanding superiority.

[Research index](../BM02_INDEX.md) · [Full overview (archived scoring)](BENCHMARK_OVERVIEW.md) · [Limitations](BENCHMARK_LIMITATIONS.md) · [Source aggregate](BENCHMARK_AGGREGATE_RESULTS.json) · [Recomputed coordinates and fronts](PARETO_DIAGNOSTICS.json)

## 1. Results at a glance

| Product | Mean supported U¹ | Full semantic CZ | CZ-tool0 | Total wall time | Proxy cost | Product CZ tasks | Engineering CZ tasks |
|---|---:|---:|---:|---:|---:|---:|---:|
`;
 for(let p of ["C","P1","P2"]){let r=counts[p];md+=`| ${pnames[p]} | ${fmt(r.mean_u*100,1)}% | ${r.cz}/${r.n} | ${r.cz_tool0}/${r.n} | ${fmt(r.wall_sum_s/60,2)} min | ¥${fmt(r.cost_sum_cny,4)} | ${r.product_cz_tasks}/7 | ${r.engineering_cz_tasks}/7 |\n`;}
 md+=`\n¹ Equal-weight average over 21 runs per product, using the restored T03 four-fact single review. This is a descriptive score on these seven tasks, not a population accuracy estimate or an overall ranking. Total wall and cost are sums of actual runs. CZ counts exclude counted semantic errors; the additional tool0 filter requires zero observed tool errors. Membership in multiple fronts is not a composite score.

## 2. Protocol and coverage

| Product | ID | Frozen version |
|---|---|---|
| VisuReach + EvidenWeft + PrediLoom | C | CP04 (6466eebe / 323df669 / 9e212088) |
| dsh-video-storyboard | P1 | 0.8.3 (7fa3d7be) |
| Watch-skill | P2 | 1.4.3 (f1317c8f) |

| Video | Duration | Origin | Frozen tasks | Observation demand |
|---|---:|---|---|---|
| M01 static board | 24 s | Controlled synthetic | T01, T02, T12 | Static reading, local sequence, open observation |
| M02 micro-transient | 30 s | Controlled synthetic | T03 | Sub-second event, motion distractor |
| M08 long monitor | 240 s | Controlled synthetic | T08 | Long-video localization, second-event exclusion |
| M09 bottle flip | 6.91 s | Public real footage | T09, T11 | Action sequence, occlusion, competing explanations |

Three independent runs per product/task; recorded route \`deepseek-account/deepseek-flash\`, max reasoning, 32,768 max tokens, isolated processes and sessions, cold application caches, serial observations. Route is not a signed backend identity. See batch locks and [media provenance](../08/MEDIA_PROVENANCE.json). M09 is [Water bottle flipping](https://commons.wikimedia.org/wiki/File:Water_bottle_flipping.webm), LittleT889, CC BY-SA 4.0. Four sources are not seven independent videos. The current real-footage coverage is one short clip.

## 3. Complete-product Pareto frontiers

![Product Pareto frontiers: time and cost with CZ marked](pareto_product.svg)

**How to read:** lower-left is faster and cheaper; understanding is a separate maximized objective. Each point is a real run. Filled circles meet the semantic CZ condition; squares do not. Rings mark nondominated CZ points. Dashed segments guide the eye, not interpolated runs. Axes are task-local; scales differ. T03 has both restored and legacy-score panels.

| Task | Product | Mean U (review) | CZ / 3 | CZ-tool0 / 3 | Wall median (s) | Cost median (CNY) | Tool median (s) | Model wait median (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
`;
 for(let t of tasks)for(let p of ["C","P1","P2"]){let rs=g(t).filter(r=>r.product===p);md+=`| ${short(t)} | ${pnames[p]} | ${fmt(sum(rs,"understanding")/3,3)} | ${rs.filter(r=>eligible(r,"CZ")).length}/3 | ${rs.filter(r=>eligible(r,"CZ-tool0")).length}/3 | ${fmt(med(rs,"wall_seconds"),1)} | ${fmt(med(rs,"peak_proxy_cny"),4)} | ${fmt(med(rs,"tool_wall_union_s"),1)} | ${fmt(med(rs,"model_wait_seconds"),1)} |\n`;}
 md+=`\nThe medians are separate descriptive summaries, not synthetic Pareto points.

### Run-level fronts

Dominance is evaluated **within the same task**: U no lower, every minimized metric no higher, at least one objective strictly better. S includes all valid observations; Z excludes known counted semantic errors and unresolved claims; CZ adds U=1. In the review sensitivity view, explicit factual errors documented in T03/P1/R3 and T11/P2/R3 also exclude Z. CZ-tool0 is an extra reliability filter; it never replaces semantic CZ.

| Task | Archived-score CZ | Review S | Review Z | Review CZ | Review CZ-tool0 |
|---|---|---|---|---|---|
`;
 for(let t of tasks)md+=`| ${short(t)} | ${shortFront(t,"Product","CZ","archive")} | ${shortFront(t,"Product","S")} | ${shortFront(t,"Product","Z")} | ${shortFront(t,"Product")} | ${shortFront(t,"Product","CZ-tool0")} |\n`;
 md+=`\nThe archive preserves its original scores. The public review view applies the already-recorded T03 four-fact review (C: 1/1/1, P1: 1/1/0.75, P2: 0.75/0.75/0.75), not a new evaluation. T02 C/R2's pending claim was cleared in the [adjudication revision](../01-audit/ADJUDICATION_REVISION.json); T12 P2/R1 remains refuted. T03's negative-evidence criterion still needs independent review: the review includes a contradictory 1.00 s versus 0.44 s sampling-density description. The T11/P2/R3 orientation error is documented but not counted in the archive's narrow refutable-claim counter. These are explicit sensitivity choices, not silent changes to frozen scores.

## 4. Diagnostic frontiers

![Diagnostic frontier membership matrix](pareto_diagnostics.svg)

| View | Minimized objectives | Detailed plots |
|---|---|---|
| Tool economy | Tool wall time, session proxy cost | [SVG](${filenames["Tool economy"]}) |
| Model economy | Model wait, session proxy cost | [SVG](${filenames["Model economy"]}) |
| Time split | Tool wall time, model wait | [SVG](${filenames["Time split"]}) |
| Resources | CPU time, peak RSS | [SVG](${filenames.Resources}) |
| Engineering | Tool wall time, CPU time, peak RSS | [SVG](${filenames.Engineering}) |

All retain U as a maximized objective. The engineering plots are 2D projections of a three-minimized-objective CZ relation. Whole-session proxy cost is not independently attributed tool-side cost. Tool time is an interval union; cumulative parallel work is not added to wall time. A missing T01/P1/R1 resource record is excluded only from affected fronts.

| View (review CZ) | ${tasks.map(short).join(" | ")} |
|---|${tasks.map(()=>"---").join("|")}|
`;
 for(let k of Object.keys(axes))md+=`| ${k} | ${tasks.map(t=>shortFront(t,k)).join(" | ")} |\n`;
 md+=`\n## 5. Findings: different tasks, different bottlenecks

- **T01:** Watch-skill has the product CZ lead on static reading.
- **T02:** all three VisuReach runs are faster and cheaper than all six competitors at full recorded coverage.
- **T12:** VisuReach and Watch-skill occupy distinct speed/cost trade-offs. Watch-skill R1 is a one-unique-frame failure.
- **T03:** Watch-skill leads under archived scoring; VisuReach R1 leads under the restored four-fact CZ view. Both remain visible.
- **T08:** Storyboard R2 leads semantic CZ. VisuReach's median tool wall time is 103.766 s versus 26.283 s, while its median model wait is 118.453 s versus 135.825 s. Tool-side work is a clear measured bottleneck; the causal mechanism is not yet established. The additional tool0 condition removes the three Storyboard runs with tool errors, not their legitimate semantic results.
- **T09:** all nine runs satisfy the three frozen facts. Watch-skill R3 is both fastest and cheapest (167.0 s, ¥0.253525), while VisuReach's median wall time is 372.2 s. The median VisuReach tool wall is only 10.765 s; model wait is 359.753 s. This differs sharply from the T08 bottleneck.
- **T11:** VisuReach and Storyboard each achieve 3/3 full-coverage runs; Watch-skill achieves 0/3. VisuReach R3 (292.438 s, ¥0.464050) lies between Storyboard R1 (305.938 s, ¥0.458420) and R3 (279.171 s, ¥0.610000) on the complete-coverage frontier.

### Real footage: same video, different goals

| Product | T09 mean U | T11 mean U | T09 tool median | T11 tool median | T09 model wait median | T11 model wait median |
|---|---:|---:|---:|---:|---:|---:|
`;
 for(let p of ["C","P1","P2"]){let r=g(tasks.find(t=>short(t)==="T09")).filter(r=>r.product===p),s=g(tasks.find(t=>short(t)==="T11")).filter(r=>r.product===p);md+=`| ${pnames[p]} | ${fmt(sum(r,"understanding")/3,3)} | ${fmt(sum(s,"understanding")/3,3)} | ${fmt(med(r,"tool_wall_union_s"),2)} s | ${fmt(med(s,"tool_wall_union_s"),2)} s | ${fmt(med(r,"model_wait_seconds"),2)} s | ${fmt(med(s,"model_wait_seconds"),2)} s |\n`;}
 md+=`\nAll 18 runs acknowledged structural blind spots. In T11, Watch-skill R1 had no delivered frame in the release window, R2 had one, and R3 made a documented orientation error despite available evidence. The three systems changed their answer structure in response to the explicitly different task; C and P1 retained full coverage. This does not isolate an internal algorithm or demonstrate causal improvement. Evidence provenance differs: C/P2 use image matching; P1 uses declared sampling windows, not independent tile-by-tile validation. See [per-item review](../08/evaluations/THREE_FACT_REVIEW.json) and [same-video analysis](../08/SAME_VIDEO_MULTI_GOAL_ANALYSIS.md). R2's release coverage is one matched frame, not zero as an older paragraph states.

## 6. Reliability and limitations

63/63 formal runs naturally completed; 2 additional invalid attempts remain archived (one runner fault and one malformed model response). 65 attempts in total. Proxy cost for the formal observations is ¥${fmt(a.proxy_cny_total,6)}; actual billed amount unknown. Recomputed tool error counts by product: C ${counts.C.tool_errors}, P1 ${counts.P1.tool_errors}, P2 ${counts.P2.tool_errors}. BM02-01 uses \`tool_error_count\` rather than \`tool_errors\`; the source aggregate omitted the four errors on T02/P1/R3. The publication reads the original behaviour records to correct this derived metric. No raw result was changed.

The earlier batches reported 17/45 integrable contemporaneous curves. BM02-08 flags ${obs}/18 as having integrable checkpoints, but ${ints}/18 actually contain both numerical AUBT and AUBC values. No missing process scores are imputed or treated as computed curves. No global AUB ranking is reported.

Limitations: three repeats per cell, previously exposed material, only one real clip, mixed rule/semantic single-review scoring, asymmetrical evidence-provenance methods, and no independent double review. A full-clip scan does not mathematically rule out arbitrary unseen events. Tool-visible isolation is not an OS sandbox audit. No cross-task pooled single-run ranking, stitched fastest/cheapest points, or significance claims.

## 7. Reproduce this publication

Source snapshot: [${source.slice(0,12)}](https://github.com/AporiFell/EvidenWeft-Archive/tree/${source}).

From this repository, run \`node bm02/benchmark/tools/bm02_publish.mjs\` (Node.js, no external dependencies). It reads the archived aggregate, restored T03 facts, adjudication revisions, BM02-08 curve records and all four behaviour records. It rebuilds this page, diagnostic data and all SVGs without a model call or any modification to raw experiments. The existing source aggregate and historical reports remain available under their original scoring conventions.

`;
 const data={schema:"bm02-publication-v2",source,axes:Object.fromEntries(Object.entries(axes).map(([k,v])=>[k,["understanding",...v]])),score_views:{archive:"archived understanding scores and counted errors",review:"T03 restored four facts; documented T03/P1/R3 and T11/P2/R3 fact errors excluded from Z; latest BM02-01 adjudication"},eligibility:{S:"all valid observations",Z:"no counted semantic errors or pending claim (review additionally excludes documented factual errors)",CZ:"Z and full supported understanding","CZ-tool0":"CZ and zero recorded tool errors"},rows,fronts:matrix,summary:counts,corrected_tool_error_fields:changed.map(r=>({run_id:r.run_id,before:r.archived_tool_errors,after:r.tool_errors})),curves_08:{checkpoint_eligible:obs,numeric_both:ints},missing_metrics:rows.filter(r=>Object.values(axes).flat().some(k=>!Number.isFinite(r[k]))).map(r=>r.run_id)};
 files["BENCHMARK.md"]=md;files["PARETO_DIAGNOSTICS.json"]=JSON.stringify(data,null,2)+"\n";
 return {files,counts,fronts:tasks.map(t=>[short(t),shortFront(t,"Product"),shortFront(t,"Product","CZ-tool0"),shortFront(t,"Engineering")]),changed: data.corrected_tool_error_fields};
}
const source="708ff4020a62c4fa8dc737cc708392fa769e82f2";
const result=publish(inputs.map(p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"))),source);
for(const [name,content] of Object.entries(result.files))fs.writeFileSync(path.join(root,"bm02","benchmark",name),content);
console.log(JSON.stringify({summary:result.counts,fronts:result.fronts,corrections:result.changed},null,2));
