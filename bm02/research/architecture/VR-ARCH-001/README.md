# VR-ARCH-001

[研究报告](REPORT.md) · [依赖图与证明](DEPENDENCIES.md) · [事前设计](DESIGN.md) · [版本与素材](results/provenance.json) · [结果](results/summary.json)

## 复核

在包含此目录及同一提交下 engineering 目录的 Archive 检出上，执行下列命令。Python 3.12 标准库即可核查已提交的测量。

```bash
study=$(realpath bm02/research/architecture/VR-ARCH-001)
python3 -B "$study/verify.py" "$study/results" > check.json
diff -u "$study/results/summary.json" check.json
```

## 独立复跑

需要 Linux、可读 cgroup v2、Git、Node、Python 3.12 venv、FFmpeg、ffprobe、访问 GitHub 与 Python 包源。参见 [环境版本](results/provenance.json)。用新的空目录执行，应用缓存每次重新创建，系统页缓存自然。历史输入从固定提交导出，不需要个人文件、模型密钥或会话。

```bash
study=$(realpath bm02/research/architecture/VR-ARCH-001)
work=$(mktemp -d)
cd "$work"
bash "$study/reproduce.sh"
```

- [history.py](history.py) 沿用 ENG-006 入口和 ENG-001 独立回源校验，在计时外追加逐文件检查。每轮创建空的私有租约目录。若并行条件不成立，核验器拒绝把串行回落记作并行结果。
- [matrix.py](matrix.py) 单独运行不同素材和需求，按实际交付 PTS 规范会话引用。保留支持和目录的摘要、未知说明与传输哈希。目录路径和瞬时 ID 规范化，缓存命中与计算计数另列。M02 前七次使用历史参数。其他调用均为工程控制。
- [closure.py](closure.py) 核验独立假设，仅读取已测全窗的摘要作为比较对象。小样本消融各臂共享相同已解码输入。不能把这里的局部耗时加在 MCP 结果上。
- [verify.py](verify.py) 比较每次完整结果。主门槛在 summary 的 history.gate。次级实验只做描述。重跑计时与主机状态相关。验证脚本依赖 Python 断言，请保留默认非优化模式。
- [trajectory.py](trajectory.py) 在主计时和需求矩阵之后另跑完整公开 T08 R3 工具轨迹。[路径控制](path_control.py) 验证旧摘要对位置敏感，复跑使用同一源位置比较两臂。与 [closure.py](closure.py) 同期运行，只检查语义，不取这次速度。原始会话引用不入库。
- [transient.py](transient.py) 在独立会话用各臂返回的 M02 过滤页与紧邻源帧做原图验证。没有直接使用事件答案选帧。
- [carrier.py](carrier.py) 从实际 D5 完整候选页求 D1/D3 依赖的时间区间，按 CP04 原上下文计算并对比全量原生快照和载体证据。和前两项一样属于补充验证，可能与整轨重放共享 CPU，不报告产品加速比。

## 归档边界

本轮按独立分支交付。逐件来源与许可见 [审核清单](reviewed.json)，分类校验值见 [包索引](archive-index.json)。在完整历史检出上执行 `python3 -B audit.py`，可从固定提交核对文件并重建分类包。可选参数为新的包输出目录。使用 Archive 原工具做第二次脱敏，因此 ZIP 与分支 JSON 的字节可能不同，回归核对以分支文件为准。代码和复跑脚本留在各自的研究分支。没有另建公开 Release、标签或改动既有研究索引。
