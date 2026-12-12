# 从观察意图到证据的计算依赖

下图给出 CP04 的逻辑依赖。虚线表示可选查询或查询结果反馈。一次 Agent 决策形成一张无环执行图，观察循环可以发出新的决策。签名、目录、阶段计数、排序和未知域均是外部可检查的结果。参见 [实施前的模型](DESIGN.md) 与 [固定版本](results/provenance.json)。

```mermaid
flowchart TD
  A[Agent 选择目标、范围、工具或停止] --> S[源许可、SHA、真实时钟、运行时签名]
  S --> PL[结构化需求 / 任意或全部 / 否定、排除与未知]
  PL --> CAP[兼容能力与渐进披露句柄]
  CAP -.建议.-> A
  PL -->|显式 carrier| WC[载体 PTS 与区域]
  WC --> INV[原始上下文 inventory / 谓词所需维度并集]
  INV --> K[逐 PTS 三值组合与权重]
  K --> CAP
  S --> Q[显式维度或意图路由 / 关系 / 原生 ROI / 排名域 / 时间]
  Q --> KEY{完整请求摘要与完成收据}
  KEY -->|只读缺失| UN[未计算、无源 PTS、禁用或其他未知]
  KEY -->|命中| READ[过滤 / 已知 PTS / 排序分页 / 计算域和剩余未知]
  KEY -->|允许计算| PLAN[源写锁、复核、缺失能力与相交窗]
  WC -.目录地址.-> PLAN
  PLAN --> NOM{整窗按维度、区域语义检查提名}
  NOM -->|命中| PROJECT[闭区间投影 / 保留比较根 / 同帧合并]
  NOM -->|D6| D6[源时钟的端点与覆盖锚]
  NOM -->|全局| DEC[分析栅格池 / pak / FFmpeg]
  DEC --> BGR[BGR、灰度、清晰度与质量门控]
  BGR --> MOT[相邻灰度测量缓存]
  BGR --> FG[注册邻域特征缓存]
  NOM -.新图可先查全局前景.-> FG
  FG -->|缺失| REG[每目标独立检查邻居 / 相位响应 / 平移与失配]
  REG --> ACCEPT{合格邻居数}
  ACCEPT -->|不足| AB[弃权与已比较序列]
  ACCEPT -->|充分| COL[有界颜色节点与逐边插值]
  ACCEPT -->|充分| MASK[全体平移对应的有效域交]
  COL --> MED[逐像素分通道时间中值]
  MED --> RES[最大绝对通道差 / 无效区归零]
  MASK --> RES
  RES --> CC[面积 / 连通 / 形状 / 强度 / Top K]
  CC --> CTX[若有组件则取背景边缘与最近点]
  MED --> CTX
  CTX --> ROW[有序前景行]
  AB --> ROW
  FG -->|命中| ROW
  ROW --> D13[D1 组件与近邻抑制 / D3 最近边缘支持]
  ROW --> D5[D5 相邻合格端点 / 有效间隙及替代解释]
  MOT --> PAIR[亮度、质量与配准适用性]
  PAIR --> D2[D2 双向对齐差异]
  PAIR --> D4[D4 图像视移]
  PAIR --> WIDE[D5 广域未配准变化]
  NOM -->|局部排名| ROI[全局配准与面积分母 / 防护区 / 必要时扩张]
  ROI --> SAVE[发布完整窗提名]
  D6 --> SAVE
  D13 --> SAVE
  D2 --> SAVE
  D4 --> SAVE
  D5 --> SAVE
  WIDE --> SAVE
  SAVE --> PROJECT
  PROJECT --> IDX[目录与可选 wave]
  PLAN --> REL[独立关系族 / 端点 / 局部与全局参照 / 演化]
  DEC --> REL
  IDX --> PUB[暂存目录原子发布]
  REL --> PUB
  PUB --> READ
  READ --> UN
  READ -.-> A
  S --> ACCESS[独立回源原图、重采样与裁切]
  S --> AMR[AMR 实际测量与父子域 / 比较与关系查询]
  AMR -.-> A
  ACCESS --> LED[原生 PNG、传输摘要、PTS、证据 ID、观察账本]
  LED -.-> A
```

## 执行规则与不可替代的支持

| 边界 | 合法复用与缺失处理 | 误用风险 |
|---|---|---|
| 选择与源 | 源 SHA、流、单调源帧号、PTS、时基、解码与算法签名先绑定。未指定维度的静态读数、普通变化和相机运动可分别映射到 D6、D2、D2+D4。显式请求优先。 | 已知 PTS、分页和排序只约束呈现。候选弱或数量为零不能撤走其它工具。 |
| 请求与窗 | 规范维度、关系、闭区间、波形、分析图、存储格式、局部域等形成请求键。只读缺失不启动 worker。输出与支持分列。相交的 30 秒窗以实际秒数分组，行按整数 PTS 投影。 | 看到同窗部分证据不意味着任意请求已完成。全局过滤与 ROI 局部排名不交换。局部区域还依赖形状闭包、全球面积分母和边缘上下文。 |
| 测量 | 前景与运动通过不同的完整窗特征键共享。父级目录限定版本和源，子键含栅格几何、源帧号、PTS 和时基。损坏的压缩特征重新生产。D6 单独执行不要求图。 | 运动相邻边不能填入另一方向的邻域配准。注册失败也影响哪些间隙有效。D5 即使不产生间隙，仍有独立广域候选。 |
| 关系与观察 | 关系路线与 AMR 保留实际比较端点和计算域，R4 与演化保留全局参照。原图独立按源地址获取。原生像素、压缩文件和传输附件分别检查。 | 空目录、未知、未计算、无源帧、失配弃权、没有交付和已交付但未理解均不同。二维关系不推出身份、因果或持续可见。 |
| PrediLoom | 先对表单约束和能力做结构检索。读取已有权重或返回未知。显式测量时分别求载体目录和谓词的原始上下文，再按相同 PTS 做三值组合。展开绑定会话和数据版本。 | 缺项不填零。窗口的 D1/D3 目录会截断组件，原始上下文保留更多区域，还要区分 BGR 输入、最大间隔和禁用维度。共享目录不足以重建任意 ROI 谓词。 |

## 只求必要秩的证明

对某一通道的八个合法数，把两组各四个数升序排列为 a、b。配对 a[i] 与 b[3−i]。任取两对 i、j，若 i≤j，第一对的小值不超过 a[i]，进而不超过 a[j] 和第二对的大值。若 i>j，改用 b[3−i]≤b[3−j]。于是任意小值不超过任意大值。第四秩是四个小值的最大值，第五秩是四个大值的最小值。以原 float32 顺序相加后乘精确的 1/2。原像素经 uint8 颜色转换、归一化、线性插值，输入有限非负且无负零。其它基数仍按原堆栈求中值。任意 NaN、符号零、负值、泛型数组及不同插值器没有被纳入新路径的输入契约。这里省掉通用分区和堆栈，不能从实现直接推断 CPU 指令数。

## 有效域的证明

固定 CPU 路径用单位线性部分加平移矩阵，常零边界插值全一掩膜。双线性核在 x、y 上可分。任一轴跨界且缺失非零权重时，该轴最多为 31/32，乘积不可能通过 >0.999。其余情况两轴权重和均为 1。固定点反向平移关于偏移单调，同一轴的有效集合为区间，全部区间相交只取决于两个方向的极值。直接用相同 OpenCV 采样器分别生成两个横条与两个竖条，再广播求交。无需将浮点平移自行取整。这个证明只适用于固定的纯平移和该内插路径。任意旋转、透视、不同边界、阈值或后端需重验。颜色仍以原矩阵和复制边界逐边变换。

## 实现定位

- [VisuReach 路由及域说明](https://github.com/AporiFell/dsh-visureach/blob/6466eebe6b618598b6e1a8c33a34f2d33ed62dbe/video_observer_offline060/ic01_tools.js) · [请求与发布](https://github.com/AporiFell/dsh-visureach/blob/6466eebe6b618598b6e1a8c33a34f2d33ed62dbe/video_observer_offline060/demand.js) · [测量与权重桥](https://github.com/AporiFell/dsh-visureach/blob/6466eebe6b618598b6e1a8c33a34f2d33ed62dbe/video_observer_offline060/python/ic01_bridge.py)
- [原测量和六维理由](https://github.com/AporiFell/dsh-visureach/blob/6466eebe6b618598b6e1a8c33a34f2d33ed62dbe/video_observer_offline060/vendor/P2_24/if16_research/nominate.py) · [候选入口](https://github.com/AporiFell/EvidenWeft/blob/63710d578dccbe80d2682a5c1d3a57a1b407d82f/evidenweft_runtime/indexing.py) · [秩与有效域](https://github.com/AporiFell/EvidenWeft/blob/63710d578dccbe80d2682a5c1d3a57a1b407d82f/evidenweft_runtime/registered_support.py) · [原始上下文](https://github.com/AporiFell/EvidenWeft/blob/63710d578dccbe80d2682a5c1d3a57a1b407d82f/evidenweft_runtime/resampling.py)
