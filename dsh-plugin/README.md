# DSH 插件研究归档

这里保存曾随 dsh-VisuReach 阶段八研究快照出现在主分支上的实验源码、研究配置与复跑入口。稳定插件和安装说明见 [dsh-VisuReach](https://github.com/duahciM/dsh-visureach)，包括稳定插件在内的完整研究检出见 [modules-stage8 tag](https://github.com/duahciM/dsh-visureach/tree/modules-stage8)。

| 目录 | 内容 |
|---|---|
| [if 系列](source/modules-stage8/if16_research/) · [identity 系列](source/modules-stage8/identity_first/) | 早期视觉身份和独立提名的算法原型，部分源码由后续研究复用 |
| [partial_modules_stage8](source/modules-stage8/partial_modules_stage8/) · [partial_modules_stage7](source/modules-stage8/partial_modules_stage7/) | 分阶段验证模块和跨模块依赖的研究实现 |
| [dacf_round5](source/modules-stage8/dacf_round5/) · [dacf_round6](source/modules-stage8/dacf_round6/) · [dacf_round7](source/modules-stage8/dacf_round7/) | 可选 AMR 研究配置、持久化和工具说明实验 |
| [evidenweft_phase1](source/modules-stage8/evidenweft_phase1/) · [plugin_integration_20261124](source/modules-stage8/plugin_integration_20261124/) | 对照实验和插件桥接 |
| [SOURCE_ARCHIVE_MANIFEST.json](SOURCE_ARCHIVE_MANIFEST.json) | 从 DSH 仓库移入的文件字节数、SHA-256 与上游提交 |

公开的实验数据、操作收据和失败记录仍可从 [插件 0.6.0 验收](../post-0.6.0/plugin_offline/)、[阶段八结果](../post-0.6.0/partial_modules_stage8/)及 [历史集成记录](../integration/) 查阅。归档源码保留原始相对路径，需要复跑整套研究时优先检出对应上游 tag，并按实验协议准备媒体和缓存。

本目录迁入源码保留原 [Apache 2.0 许可](LICENSE)。
