# P1.2：明确曝光反例的保守修正

日期：2026-11-16，Asia/Taipei。原P1参数、core.py、io.py、默认CLI与V baseline没有改动。新增 `p1/photometric.py`、`p1/p12.py`、`p1/photometric_diagnostics.py`，采用独立入口，输出独立目录。

## 已验证

原曝光开发反例[2,4)的P1输出为transition/likely_edit；P1.2保持原区间和源时间，降为uncertain/unknown，附 `photometric_type=global_gain_offset_supported`。10/10对变化帧获得亮度模型支持：验证残差比范围0.006406–0.017652，梯度相关最低0.999535，changed-tile支持均为1.0。它只表示全局线性亮度模型解释成立，不证明物理曝光原因，不推出语义同场景。

原11个开发用例的固定验收条件，在P1为10/11、P1.2为11/11；差异只有曝光反例由失败变为通过，硬切/溶解的likely_edit、平摇的连续运动、视差和模糊的弃权均保持。开发回归不等于独立精度。PPT极小圆点漏检仍在，原稳定性验收没有覆盖该漏检，不声称修好了。

三段实拍中模型支持亮度变化的相邻对均为0，P1.2与冻结P1.1的区间与类别完全相同；unknown总覆盖仍78.10%，唯一可测起点误差仍7.8秒。本轮缺真实曝光正例，不能宣称真实曝光修正效果。源帧、参数、原邻帧指标和V对照分数均逐项核对未变。

## 模型与弃权

在原有可信相位配准及有效重叠区内拟合 `B ≈ clip(gain * warp(A) + offset, 0, 1)`，仅2个光度参数。棋盘格一半像素用于Huber加权最小二乘拟合，另一半像素验证；4×6区域分别检查拟合残差与改善，另要求梯度结构相符。棋盘格像素留出是拟合诊断，不是独立视频留出集。

新增阈值全部在 `brightness_parameters.json`，模型代码和参数在进入实拍P1.2前由 `p12_lock.json`固定；没有据实拍降低门槛。默认gain范围0.5–2、offset绝对值≤0.3、验证MAD≤0.012、残差比≤0.35、梯度相关≥0.9、至少80%有效变化区域及80%变化帧对支持。原P1任何阈值都未调整。

相位响应或重叠不足时，不拟合并保留unknown；结构不一致、低纹理、区域拟合失败也弃权。组内有采样缺口或低清晰度时不替换原判断。亮度模型只把非连续运动的编辑/不确定候选转为带亮度证据的unknown；从不把低匹配unknown提升为连续运动或编辑，不删候选、不改边界、不删时间与局部事件。

## 检查与限制

30项检查全部通过：原11项契约，以及亮度gain/offset恢复、亮度+平移、低匹配强制弃权、硬切/溶解不被亮度解释、局部光照不充作全局模型、低纹理/不变图像弃权、原结果不变异和不提升、边界/时长/截断分母、冻结hash、同池同参同V、曝光回归与232帧源数据审计等。精确列表在 `tests.log`。

未测试非线性gamma、严重饱和、复杂自动白平衡、局部照明与大前景同时变化等自然条件。相同构图之间的真实剪辑也可能符合gain/offset，所以只弃权、不宣称已证明“非剪辑”。线性亮度模型不能修复当前实拍中的尺度变化、视差残差和稳定锚点缺失。没有引入完整单应性、全景画布、三维几何、VLM、场景图、对象重要性或因果解释；没有性能或实时性结论。

## 查看与运行

曝光修正示例：`synthetic_p12/exposure_failure/intervals.json`、`brightness_diagnostics.png`、`brightness.csv`。全部回归比较在 `synthetic_comparison.json`。真实片段两阶段结果与失败分析见 `P1_1_REPORT.md`。

```powershell
Set-Location [local path]
& .\.venv\Scripts\python.exe -m p1.p12 --video [local path] --params validation_20261116/frozen_p1/parameters.json --brightness-params validation_20261116/brightness_parameters.json --out validation_20261116/demo_p12
```

新入口也支持 `--frames`，清单规范沿用原P1。完整重放顺序见 `README.md`。下一步需要冻结的真实曝光正例与反例；若扩大亮度模型适用范围，必须同时检查是否错误压制真溶解/同构图剪辑，不以降低unknown本身为优化目标。
