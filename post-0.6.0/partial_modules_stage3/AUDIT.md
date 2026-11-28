# 阶段三执行前审计

阶段二街景 11 条手供 ROI 邻接的局部状态均为 `insufficient_direct_descriptors`。实际目标框内双向 SIFT 对应 1–6 对，训练点 0–4，留出 1–2；原配准要求至少 8 个训练与 3 个留出点。这一步没有进入仿射/位姿判断。11 次排除对象和参照 ROI 的背景拟合都通过，留出中位误差约 0.026–0.068 分析像素。找到了环境对应，却没有足够的对象刚性对应。现有证据可识别刚性输入限制，不足以单独区分目标小、局部低纹理、姿态变化和粗框污染所占比例。 [原始 11 边](../partial_modules_stage2/scope_run/street/result.json) · [正式局部拟合](../video_observer_offline060/python/local_observation.py)

阶段二自动街景检测已有 10/12 的手给目标框覆盖，显示定位候选和延续判断需要分别评价。现有 `object_candidate`、`compare_object_views`、M6 追加依赖、图2和 `evidence_routes` 已可保存或查询观测；AMR 侧可复用原回源和精确 PTS。旧研究候选由固定中位背景差产生，未把状态、参与关系、静止目标意图和未解释结构分别处理。 [阶段二自动输出](../partial_modules_stage2/automatic/street/evaluation.json) · [阶段二依赖机制](../partial_modules_stage2/ledger.py)

阶段二交替 ROI 扰动保留了 39 条局部匹配，但端点中位误差 12×8 原像素。检查中心和边界须与内部点匹配分开。阶段三研究新增角色与适用范围的关系，位置、外观、背景几何、光度、共同可见投影和命题依赖依旧各自记录。 [精确扰动反例](../partial_modules_stage2/roi_jitter_retry/comparison.json)
