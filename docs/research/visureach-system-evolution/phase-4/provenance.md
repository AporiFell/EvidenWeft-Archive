# 第四阶段 · 分开复核问题、证据与成本

本次收录复核方法和研究说明。仅使用原创合成开发片，不加入历史素材、正式观察或留出分母。遵循[复现边界](../../../../REPRODUCIBILITY.md)和[第三阶段留存约定](../phase-3/provenance.md)。本地临时记录没有独立发行用途。没有新建归档 Release、标签、外部附件或更改 INDEX。

## 来源与分母

产品 `88d7bfed8f00f789d9249eb2f57b89075ee62c41`，插件树 `e96d93da65894ae874970df38c42c74f0abcd8a1`。在上一阶段产品交接 `66f642e0ac4e58dcad72bc6c01e79e350db26748` 上新增的[复跑源码 7e95b56](https://github.com/AporiFell/dsh-visureach/tree/7e95b5669a67bde3d84d3c80b48830e0f5f53e96/research/visureach-system-evolution/phase-4)是本实验来源。产品第四阶段交接记录各仓实现提交、生成参数、源码及计算环境。用该交接的固定版本生成记录，独立复查不读取视频和运行时缓存。

- 七个先导场景调试了空目录、跨窗口和回查逻辑。加入一个首帧即有见证的场景后，固定八个任务重跑。只统计后一组，每个任务五种策略、五轮，共 200 个独立会话。轮次按任务轮换起始策略。重复不增加任务数。
- 对照需要同一输入、对象、原生区域、时间窗、来源时钟与合成判读规则。原图批次可能重新排序，按回执对应图片。对照不同策略时，允许调用及观察序列不同。相同结论、相同引用、相同已查原图集合分别核查。
- rc.5 集成线只作工具发现和按需范围的分离验证。其 29 个属性、动态权重、披露宿主与调用耗时均不混入基线计数。计时取本机串行 RPC 往返区间。开片与目标设定另计。字节与成本、模型等待、视觉理解分别对待。

## 运行源代码的逐文件标识

均位于各仓 `research/visureach-system-evolution/phase-4`，按 Git 源文件字节计 SHA-256。只用于核对复跑版本。沿用原仓许可。dsh-visureach、EvidenWeft 为 Apache-2.0，PrediLoom 及本仓检查工具为 MIT。清单不包含第三方资产。

| 仓库与提交 | 文件 | SHA-256 |
|---|---|---|
| dsh-visureach 7e95b56 | trials.py | `e15370fb53a000b550e8756de2d8218aed892eef514110e235075133d72fb76c` |
| 同上 | lab.py | `a9dc237cafca61191e371c9099387dae0bb1b3c007a4daf84061bc4af13c2d96` |
| 同上 | discovery.py | `c467ec63bc9b545fb8e27d6687cbb0eaa5bfdc33a890ab5be8fe67627cc66a49` |
| 同上 | exercise.py | `62d88ddef0ae61e17ff98eedd1ec1d8aea116368c6c0522cc87e5d57ca29d4a1` |
| [PrediLoom 92ba412](https://github.com/AporiFell/PrediLoom/tree/92ba4128f3ffb2a328408923cefff536b4d17df1) | advisor.py | `45a2bfabb785ac2983996c1ad54907186e6bdc8e774a5f939a8970ac828f309b` |
| [EvidenWeft 44bb951](https://github.com/AporiFell/EvidenWeft/tree/44bb951d51fbf0de272376a2d13255f0f52adc73) | evidence_state.py | `26eaf35efeb479b8456ac9907759e7ab0048084dab026c5bd165319aa510366d` |

## 本地复核

从本仓根目录，将 `report` 指向产品研究目录中 `python -B trials.py --detail --repeats 5` 的本地标准输出，保留整个 JSONL。不要将其提交。

```sh
dir=docs/research/visureach-system-evolution/phase-4
python -B "$dir/check_local.py" "$report"
python -B "$dir/test_local.py" "$report" -v
```

[检查器](check_local.py) 只接收此实验版的八场景明细，核查任务与策略笛卡尔积、唯一轮次、观察集合与缺口互补、可判前缀、重放稳定性、原图数、引用范围、计时和逐轮汇总中位数。[负例](test_local.py) 分别移走一行、重复一行、损坏未知范围、改图像数、改引用点、改耗时中位数。拒绝格式或内部不一致不代表能从汇总验证原片、运行真实性、语义准确性或发布许可。

| 类别 | 研究分支可记录 | 留在临时环境 |
|---|---|---|
| 来源 | 固定源码、原创建片参数、合成源 SHA、时钟单位 | 原片、路径、音轨、字体文件、PNG 与索引 |
| 规划与现象 | 工具名、功能条件、场景级调用计数、缺口规则、已脱敏失败说明 | 逐步工具参数和响应、会话标识、句柄、日志、原始账本 |
| 语义与量纲 | 按问题、引用、视觉覆盖分别汇总，单列未知和慢例 | 逐帧状态、单次运行明细、证据载荷、任何真实答案键 |
| 发布 | 仅本次研究代码和使用说明 | 模型及其输出、私有记录、凭据和许可不明内容不进入归档 |

产品说明中的数值用于解释上述可复跑研究。若另行授权分发独立归档，须依 [WORKFLOW](../../../../WORKFLOW.md) 逐文件审阅来源、许可、脱敏与下载校验。本检查器不会代为批准或上传。
