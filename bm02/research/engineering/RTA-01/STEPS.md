# B 组逐步分布

等待取 SDK 单调时钟。其余时间取宿主分块时钟。后续输出含调用间隔。零跨度可能是同毫秒批量送达。

|步|等待 s|首推理前 s|推理跨度 s|后续输出跨度 s|合计输出 Token|推理 Token|工具或回答|
|---:|---:|---:|---:|---:|---:|---|---|
|1|4.562|2.293|0.914|1.263|205|UNKNOWN|video_open, observation_goal|
|2|1.656|1.466|0.066|0.064|64|UNKNOWN|catalog_search|
|3|2.734|0.966|0.961|0.794|300|UNKNOWN|source_resample|
|4|3.140|2.095|0.921|0.088|268|UNKNOWN|source_resample|
|5|6.578|1.487|4.832|0.262|1029|UNKNOWN|source_resample|
|6|3.531|2.522|0.914|0.091|247|UNKNOWN|source_resample|
|7|6.328|3.381|2.922|0.009|626|UNKNOWN|source_resample|
|8|4.766|3.102|1.190|0.479|309|UNKNOWN|source_resample|
|9|5.172|2.805|2.362|0.000|484|UNKNOWN|observer_guide|
|10|6.109|4.618|0.809|0.687|49|UNKNOWN|observer_guide|
|11|6.968|4.945|1.385|0.621|743|UNKNOWN|evidence_view_pack|
|12|13.531|10.675|2.226|0.636|581|UNKNOWN|evidence_crop, evidence_crop|
|13|13.047|4.707|7.810|0.535|1647|UNKNOWN|evidence_crop, evidence_crop|
|14|13.406|5.679|6.945|0.645|1722|UNKNOWN|evidence_view_pack|
|15|11.532|4.583|6.347|0.598|1482|UNKNOWN|evidence_crop, evidence_crop|
|16|8.297|5.614|1.873|0.773|660|UNKNOWN|evidence_crop, evidence_crop|
|17|8.906|7.545|0.904|0.450|362|UNKNOWN|evidence_crop, evidence_crop|
|18|34.375|8.451|25.681|0.237|5611|UNKNOWN|source_resample, source_resample|
|19|70.094|3.672|58.503|7.898|15561|UNKNOWN|claim_commit|
|20|19.406|4.819|4.600|9.985|3787|UNKNOWN|claim_commit|
|21|9.094|4.056|2.347|2.683|1618|UNKNOWN|claim_commit|
|22|15.938|4.744|8.461|2.730|2458|UNKNOWN|claim_commit|
|23|5.782|3.395|2.115|0.258|579|UNKNOWN|claim_revise|
|24|28.766|5.026|21.844|1.860|5229|UNKNOWN|claim_commit|
|25|25.563|5.097|12.916|7.541|4750|UNKNOWN|最终回答|
