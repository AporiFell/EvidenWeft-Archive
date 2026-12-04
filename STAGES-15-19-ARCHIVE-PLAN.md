# 阶段 15–19：归档候选与复跑边界

> 新归档规则：测试或算法生成的数据，与生成、运行或评估该实验的专用工具，一并归入 EWA 的同一阶段目录。下文的 Release 审查包仅保留为已完成的审查记录，不是这批数据的发布方案。

此清单以算法仓五个固定提交的 Git 文件树和各阶段复跑说明为准。它是迁移计划，不是已迁移或已通过公开审查的清单。Archive 现有的四个 Release 没有单列阶段 15–19 的附件；这不代表历史包中没有同内容文件。旧包和分支均保持原样。

## 固定源与范围

| 阶段 | 固定入口 | 阶段目录文件 | `results/` 文件 |
|---|---|---:|---:|
| 阶段 15 / CR-01 | [`fb94fb0`](https://github.com/AporiFell/EvidenWeft/tree/fb94fb0047e40420102c82f4ed447027de5c3df6/research/cloud-cr01) | 75 | 46 |
| 阶段 16 / CR-02 | [`b041c76`](https://github.com/AporiFell/EvidenWeft/tree/b041c76c49bf9dfe3843d4d4313446313c270641/research/cloud-cr02) | 55 | 27 |
| 阶段 17 / CR-03 | [`679ed3e`](https://github.com/AporiFell/EvidenWeft/tree/679ed3eca910bb4d6278c6f260b3ef841b842dd9/research/cloud-cr03) | 61 | 36 |
| 阶段 18 | [`6966b19`](https://github.com/AporiFell/EvidenWeft/tree/6966b1980f04a566a1e9aa407c7de8a61a8b273a/research/stage18) | 5 | 0 |
| 阶段 19 | [`0d82df2`](https://github.com/AporiFell/EvidenWeft/tree/0d82df20b56cfb677b93774154954e7bf9ba3628/research/stage19) | 3 | 0 |

同名比较结果和说明不会跨阶段合并。文件数只计该阶段目录的 Git blob，不代表实际实验总量，也不代表文件可重复发布。

## 第一批候选：阶段 15–17 的报告与摘要

- **优先打包：** 每阶段的 `STAGE15_REPORT.md`、`STAGE16_REPORT.md` 或 `STAGE17_REPORT.md`，以及各自的 `results/summary.json`。保留完整原路径、来源提交、文件 SHA-256 和许可。依赖其他报告、图或数据的引用，优先指向相同固定提交，避免解压后变成断链。
- **延后单独审查：** `results/` 下的明细账、压缩记录及见证图片。三个阶段检出 66 个见证图片文件；不因 Git 已可浏览就把它们纳入新归档包。压缩记录需要核查解包后的字段，图像需要确认来源与许可。
- **迁移过渡：** `reproduce.sh`、阶段专用测试和锁文件随对应数据在 EWA 保存；现有 EW 副本在干净检出验证前保留。正式运行依赖仍留在算法仓。CR-02 复用 CR-01；CR-03 复用 CR-01/02，并依赖固定的 VisuReach v0.6.0 及 AMR 研究实现。任何源分支删减之前，必须从干净检出跑通三个复现入口，并确认历史引用不受影响；本次未运行这些实验。

## 阶段 18–19：公开导航与本地输入分开

- **阶段 18：** 已公开的 `README.md` 和 `VALIDATION.md` 可直接引用；`candidate.py`、`evaluate.py`、`review.py` 留在原仓。报告明确说明源视频集合和完整收据仍在本地。没有原片、固定标签和历史运行时，不能承诺完全复跑。
- **阶段 19：** 保留 `README.md`、`audit.py`、`review_images.py` 的固定引用。初始额度拒绝与后续完成的四次观察属于两次记录；公开摘要应同时保留两者，不把补跑写回最初记录。原始观察、原图、费用和封存评分输入不迁。
- **不发布** 私有原片、截图、未脱敏模型日志、手工答案、凭证、个人信息或机器绝对路径。后续如有新归档，以新增 Release 和逐文件清单记录，不覆盖旧附件。

## 首批六项：文件级比对

已复核下列六个 Git 文件的固定来源，并将它们的 Git blob 散列与现有 17 个 ZIP 的 731 个包内文件逐一比对；未发现字节相同的成员。此结论不排除内容经过改写或脱敏后的相似项。三个 `summary.json` 包含按实验组的结构化细节，仍需检查字段，不能仅凭文件名按汇总直接发布。

| 固定源文件 | Git blob |
|---|---|
| [`research/cloud-cr01/STAGE15_REPORT.md`](https://github.com/AporiFell/EvidenWeft/blob/fb94fb0047e40420102c82f4ed447027de5c3df6/research/cloud-cr01/STAGE15_REPORT.md) | `dff077c72a2ebf9c944057e0f055accc51d902e8` |
| [`research/cloud-cr01/results/summary.json`](https://github.com/AporiFell/EvidenWeft/blob/fb94fb0047e40420102c82f4ed447027de5c3df6/research/cloud-cr01/results/summary.json) | `a7ebdbf038849315598cb17f9b6b5044fbb76902` |
| [`research/cloud-cr02/STAGE16_REPORT.md`](https://github.com/AporiFell/EvidenWeft/blob/b041c76c49bf9dfe3843d4d4313446313c270641/research/cloud-cr02/STAGE16_REPORT.md) | `913d1846a2e645a96dc01867cc616f4558fe1e9d` |
| [`research/cloud-cr02/results/summary.json`](https://github.com/AporiFell/EvidenWeft/blob/b041c76c49bf9dfe3843d4d4313446313c270641/research/cloud-cr02/results/summary.json) | `6ff9e1617b8a5ed70ca35cf5fa81cbcc9619405b` |
| [`research/cloud-cr03/STAGE17_REPORT.md`](https://github.com/AporiFell/EvidenWeft/blob/679ed3eca910bb4d6278c6f260b3ef841b842dd9/research/cloud-cr03/STAGE17_REPORT.md) | `b603bff80bc717f04d557f59b0c13e4e4b14cf1d` |
| [`research/cloud-cr03/results/summary.json`](https://github.com/AporiFell/EvidenWeft/blob/679ed3eca910bb4d6278c6f260b3ef841b842dd9/research/cloud-cr03/results/summary.json) | `52e97789697a36a9fa729deffea805709f67a77a` |

## 发布前检查

1. 逐项核对许可、内容和相对链接；新增任何候选时，与现有 ZIP 成员重新比对。
2. 从审核通过的清单构建新包，比较包内清单、源路径与源提交；下载 Release 草稿的附件复验。
3. 先保留原仓文件和各历史 tag。真正需要迁出的目录必须先通过依赖和复跑验证，不做整理式删除。

## 旧方案的本地审查包（未上传、未发布）

已将三份阶段报告的 32 个相对链接改为固定提交地址，并逐个确认目标可打开。三份原始 `summary.json` 含有分场景、单案例或见证定位等细节，**不随包复制**。改为从原汇总提取三份留出组的整数指标：阶段 15 的角色／有序组合覆盖，阶段 16 的近跨度关系根／关联错误，阶段 17 的验证序列及地址预算。保留组别与分母，不新增实验结论。阶段 18–20 不在这一批内。

每包附算法仓的 Apache 2.0 许可；来源清单记录原文件固定链接、Git blob 和变换方式。用当前归档工具两次构建，结果逐字节一致；已核对 ZIP 完整性、内层逐文件 SHA-256 和外层文件 SHA-256。条目数包含许可，不含内部清单。

| 资产 | 条目 | SHA-256 |
|---|---:|---|
| `evaluations.zip` | 4 | `faa08d41228da2c2d8f2a930b6e2fe4448d201d860c9872c2ad545342307de3c` |
| `provenance.zip` | 2 | `3b371e3acb56cce6261fbd550503e64be259cc4f0c7b9e489fe97491f15cd9d0` |
| `reports.zip` | 4 | `5b12f93ff5d9f910c2db2bc902ef9d5f0df2e9b2f8be8f5a6046c50813273c19` |

未创建 GitHub Release，未迁出原文件。上面的散列仅描述本地审查包，不是远端附件的校验记录。
