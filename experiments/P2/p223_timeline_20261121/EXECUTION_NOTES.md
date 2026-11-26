# P2-23 执行记录

## 输入来源

读取了用户给出的 `素材` 目录并以 SHA 核对。历史目标继续使用里面的长／短 G2、F01、G1 等实拍或生成源。新增评估素材为两份不同来源的实拍。夹爪片是 Pin-pression Grippers 项目发布的实物夹爪示例 `object1/01-passive.mp4`。抽屉片是 Video2URDF 项目发布的 `docs/models/drawer/phone.mp4` 原录制，不使用模拟叠加版。备选的 gait 路径返回 HTTP 404，未纳入实验。目录原片、以前跑出的历史协议和已封存答案均未改写。 [Pin-pression 实物示例](http[local path]) · [Video2URDF](http[local path])

## 保留的运行修复

- 第一次正式启动在重复读取烟测夹具时发现 JSON 对象的整数度数键反序列化为字符串。现把键规范为字符串，能在保留原夹具文件的情况下重放。旧错误日志、原协议和 E0 封存均保留；原图、角色、规则及计分文件的 SHA 不变。 [错误日志](algorithm_initial_fixture_resume_error.log)
- 第一次波形诊断发现单点的首尾区间会因自适应间隙阈值未标未知。修复只涉及单点接受区间；它没有相邻边，不能进入任何 D2 导航触发。修订前波形、协议及运行日志均保留，重放逐项比较已有原图收据和所有 D 路线。 [修订前波形](wave_before_single_point_gap_fix.jsonl)
- 波形修复的第一次重放还遇到追踪记录中嵌套元组／列表的反序列化差异。更正规范化后成功重放，已有收据的源帧选择和顺序未变。 [重放错误日志](replay_initial_nested_trace_error.log) · [成功重放](algorithm_replayed.log)

## 研究边界

测试采用本地原生 PNG 接收器，M9 实际看图未运行。以后需要真实 Agent 验证时按要求使用 DeepSeek Harness 的 `deepseek-account/deepseek-flash`，推理等级为 `max`。
