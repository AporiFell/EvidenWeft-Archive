# Round 6 工程入口与复现

从 D:/codex/p1-transition 运行。依赖 Round 5 r5.1 安装目录、Windows 项目 Python、FFmpeg、ONNX CLIP 资产和支持 node:sqlite 的 DSH 宿主。P0–P3 使用 measure.mjs，只改挂入 system 的文字。build.py 从 r5.1 生成持久化入口。独立可发现性比较使用 discovery_corrected.mjs。A0 为完整既有离线，A1 加扁平列表，A2 加 AMR，A3 与 A2 保持同 schema、执行和访问权，普通工具结果的可见字段提供一个可选真实关联。

独立本地 profile 指定 arm、automaticPolicy: S0、authorizedSource、planPath、cacheDir、controlLog、requestAudit 和 pythonPath。使用独立缓存。恢复要求相同会话 ID、源 SHA 和计划哈希。不同会话或计划不会看到旧动态节点。不更改正式桌面。

    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.build
    node dacf_round6/check.mjs
    node dacf_round6/recovery_check.mjs
    node dacf_round6/common_regression.mjs dacf_round5/release-fixed/installed/package/transport.mjs
    node dacf_round6/check_discovery.mjs
    node dacf_round6/compare_indexes.mjs

使用独立工作副本复跑，保留 `dacf_round6` 的代码、新源、锁及已封存的评价定义，让要重跑的输出路径处于空闲状态。生成脚本以排他方式创建结果，现有历史运行会阻止同名覆盖。`node dacf_round6/check.mjs dacf_round6/engineering-rerun` 可直接在当前工程用新路径复跑节点恢复校验。原生实验会计费。

    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.native --retry
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.summarize prompt-retry
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.native --phase discovery
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.discovery_repeat
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.capability
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.wire
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.summarize prompt-retry --output summary-with-costs.json
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.summarize discovery-corrected
    .venv/Scripts/python.exe -B -X utf8 -m dacf_round6.role_receipts discovery-corrected

其余批次同样按目录名运行 `summarize`，再对 `discovery` 和 `prompt-retry` 运行 `role_receipts`。汇总 `finalize` 读取已封存的首次失败 `prompt` 摘要及新一轮的对照摘要。定向调用与请求探针分别计费。

    amr_query({start:0,end:2,page_size:4})
    amr_query({node_id:"source",detail:"wave"})
    amr_query({node_id:"source",detail:"links"})
    amr_refine({node_id:"source",mode:"time",reason:"Compare the original samples between the endpoints"})

空间细化使用同节点的两个真实整数 PTS 和合法原图 ROI，可选择裁切某个样本。误用节点 ID 时先按时间查询，误用 PTS 时检查工具返回的原始时标。端点间无可用帧时可查更宽父节点，或独立回源。时间已知、只需真实图像时直接调用 source_resample。已有 result_ref 可用 evidence_detail / evidence_reference 查计算和来源。节点深度和自动停点只反映运算状态。
