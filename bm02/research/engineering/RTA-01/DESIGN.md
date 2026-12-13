# 取证设计

研究单元为 ECR-03 B 唯一正式历史会话，路由 deepseek-account / deepseek-flash / max / 32768。依据[冻结归档](https://github.com/AporiFell/EvidenWeft-Archive/tree/4cac42644234dfbd050aa222633fe31e37194999/bm02/research/ecr-03) 的 EXPERIMENT_RESULTS、REASONING_TRACE_MANIFEST、PERFORMANCE_BREAKDOWN、CLAIM_QUERY_TRACE、运行结果和 SDK 收据，另取本机原始会话及基准代码。原清单的 unavailable 适用于其收据范围。研究只读，未执行模型、工具或视觉算法。EvidenWeft 绑定取实验锁 323df669bb806984e18c25b3a75756504d646491，产品锁 6466eebe6b618598b6e1a8c33a34f2d33ed62dbe。当前安装入口 index.js 散列 c197195a4d1afcde2f2e8da3482d879b66bdedcb0c1e77eaed5c755473692530，随包 P2_24/parameters.json 为 025f7262ab289fd492ad9faaff02af5adb9edd6621285087adf6c8816aade07a，仅作现场签名。

## 复核

[离线程序与说明](https://github.com/AporiFell/dsh-visureach/tree/d77a935f3672e9700874410905207b3623ff11ab/research/rta01) 用 Python 3.14 解压全部连续帧，严格解析每行。以会话、序号、事件类型、消息标识、工具 ID 和用量交叉核对。152 条 session.event 与两版收据逐条对齐。原始会话留在私有实验根的 runs/T09_real_bottle_flip__B__R1/data/sessions 下，文件名 session.v4.jsonl.zstd。私有派生副本放在同级研究根 rta-01/B。原件从未覆盖。公开数据不含签名、密钥、请求正文、思考正文、回答、工具载荷、会话标识、图片和绝对路径。仅公开计数、步骤索引、标签、哈希和人工归纳。发布包另经归档器投影。

[清单](REASONING_TRACE_MANIFEST.json) 按 step 对应私有 step-NN.json，结构见 [Schema](TRACE_SCHEMA.json)。history_message_seqs 指向原会话中的输入来源，前一步工具名、结果类型及摘要哈希可定位增量输入。seq 指向 assistant/message，块 0 为思考，其余为调用或回答。工具按 call_seq 和 result_seq 查原始事件，下一步即返回后的推理。首步提示散列在清单顶层。文本按 UTF-8 计算 SHA-256，结构按 Python json.dumps 排序键、保留 Unicode、默认分隔符。不能凭历史前缀还原线上请求体。

行为索引按原文 Unicode 码点左闭右开。前 25 项是全步多标签概览，其余是人工核对的局部窗口，span_ms 取与窗口相交的首末增量间隔。标签允许重叠，不能相加归因。未进行独立双人编码。原始流已恢复，故未另建在线拦截器或诊断运行。
