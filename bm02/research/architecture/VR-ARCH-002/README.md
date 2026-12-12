# VR-ARCH-002

[完整报告](REPORT.md) · [依赖图与协议](DEPENDENCIES.md) · [原始与汇总记录](results/) · [失败](FAILURES.md) · [锁](results/lock.json)

主比较为 ARCH-001 对 I。J 另测跨路径回退。预先设计在 8c30eb37，追加假设在 5ae11956。使用本分支 Archive 整仓，包括历史提交，及 Git、Python 3.12、Node 和 FFmpeg。精确版本见来源锁。在新的空目录运行，路径指向已检出本研究的归档仓库。

```bash
study="$ARCHIVE/bm02/research/architecture/VR-ARCH-002"
bash "$study/reproduce.sh"
```

脚本从公开 Git 提交取得开发片、工具、产品、算法和 PL，生成 VFR 控制并校验 SHA。分析素材和审计中间文件只存在运行目录。最终结果在 published。工具链不同可能改变 VFR 编码，脚本会拒绝误用另一份素材。所有查询均为固定工程回放，未调用 Agent、付费模型或正式评测。不同负载会改变耗时、采样峰值、FFmpeg 超读尾长和缓存元数据字节。

只核验归档数据可在本目录执行以下命令。

```bash
python3 verify.py results | cmp - results/summary.json
python3 costs.py results/summary.json | cmp - results/sparse.json
python3 -B audit.py
```

[run.py](run.py) 生成每个工具的原始统计和本地完整审计对象。[collect.py](collect.py) 在本地校验全量对象与摘要的一致性，发布无图的调用统计、作用域、提名角色、部分支持收据与摘要。[oracle.py](oracle.py) 独立重算新增素材的完整 vendor 节点。[verify.py](verify.py) 对归档逐项核验并汇总，独立重跑才能从像素重新生成证据。目录中没有原片、图像、私人路径、模型原始输出、令牌或答案键。reviewed.json 逐文件记录来源和摘要，工具脚本在 Git 保持可执行源文本，五类文本包可在本地核验。本次仅交付独立研究分支。
