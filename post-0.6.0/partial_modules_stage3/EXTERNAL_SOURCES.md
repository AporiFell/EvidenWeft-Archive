# 独立实拍来源

两段额外实拍来自 OpenCV 官方测试数据仓库，使用提交 `94e6473e1344d99855678ea531aedaa49eea16ff` 固定的原始 WebM、配置和框。两个源各取 15 个实际帧，另有用户街景独立回放、两段新合成控制。公开框只进 A4 与评分，自动条件只读锁定的地址和原片。人工查看实际帧叠图确认测试配置的起始帧及后续区域。框用于局部图像区域的评价，无永久物理身份登记。 [OpenCV 测试文件树](https://github.com/opencv/opencv_extra/tree/94e6473e1344d99855678ea531aedaa49eea16ff/testdata/cv/tracking) · [固定输入和 SHA](inputs/source_inventory.json)

- 第一个源原配套区间格在视频帧 299 开始，读取帧 299–355 内每四帧一次。它含局部朝向和光度变化。 [原数据目录](https://github.com/opencv/opencv_extra/tree/94e6473e1344d99855678ea531aedaa49eea16ff/testdata/cv/tracking/david) · [抽样叠图](references/external-1.png)
- 第二个源从帧 0 开始，读取帧 0–56 内每四帧一次。抽取段用于姿态变动，无充分证据证明在这个短窗里出现了强遮挡。遮挡及替换主要由受控源单独验证。 [原数据目录](https://github.com/opencv/opencv_extra/tree/94e6473e1344d99855678ea531aedaa49eea16ff/testdata/cv/tracking/faceocc2) · [抽样叠图](references/external-2.png)
