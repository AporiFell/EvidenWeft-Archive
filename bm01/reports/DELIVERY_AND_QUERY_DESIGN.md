# SO-01 · 观察交付组织与需求表达设计 (`DELIVERY_AND_QUERY_DESIGN`)

本设计严格围绕 **方向 A（多时点原生局部 ROI 组合交付）** 与 **方向 B（目标导向需求表达 + 源刻度契约平滑）** 展开，保持原片 **1:1 像素保真**、独立 `delivery_request` 原片访问权以及按需延迟计算契约。

---

## 1. 方向 A：多时点原分辨率 ROI 组合交付 (`evidence_view_pack`)

### 1.1 现状问题（来自 `index.js` / `integration.js` 实现审计）
当前 VisuReach `evidence_crop` 工具签名为单帧单框：`{ evidence_id, native_xywh: [x,y,w,h], scale, reason }`。若研究同一物体在 8 个时间点上的手/瓶接触或 LED 状态，Agent 必须并发或跨多轮提交 8 个工具调用，接收 8 个独立 PNG 附件；且模型倾向传入 `scale=3..4`，把 `200×200` 局部放大为 `600×600..720×480`（`T11__C` 累计 `4.18 MB` 裁切附件）。

### 1.2 接口契约设计：`evidence_view_pack`
保留现有单框 `evidence_crop` 与全帧 `delivery_request` **完全不变且向后兼容**，新增组合局部交付工具 `evidence_view_pack`：

```jsonc
{
  "views": [
    {
      "evidence_id": "ev-00e0b5d66a90", // 或直接传已绑定源合法 pts: 1371
      "native_xywh": [250, 20, 200, 200], // 原生像素整数矩形，越界仍严格拒绝（不静默 clamp）
      "label": "before_release"           // 可选短标签
    }
    // 单次可含 2..16 个 (pts/evidence_id, native_xywh) 视图，按 max_panel_width(1920) x max_panel_height(1080) 自动分页为 1..N 张面板
  ],
  "scale": 1,                             // 默认严格 1:1 原生像素；仅显式需要时支持整数放大
  "layout": "chronological_strip",        // 按真实 PTS 升序排布，每格独立标注真实 PTS/秒数/坐标
  "reason": "核查1.37s–2.84s瓶与手指脱离/再入画过程"
}
```

#### 保真与溯源不变量（Invariant）
1. **1:1 原生像素无失真**：默认 `scale=1`，直接从缓存原生源 PNG 按精确 `native_xywh` 逐像素贴入深色背景格栅，仅在格子 **上方预留独立 `20px` 标题栏**（绝不覆盖图像内容区任何 1 个像素）。
2. **完整结构化反查索引**：工具 JSON 文本响应逐格返回 `{ tile_index, derived_id, parent_evidence_id, parent_pts, parent_seconds, time_base, native_xywh, panel_xywh, scale }`，支持 Agent 随时对任意感兴趣格调用 `delivery_request(pts=[parent_pts])` 获取全幅未裁剪原图。
3. **不设累计上限，保留自主权**：面板分页仅受单附件尺寸保护约束（≤4096px 且 ≤12M 像素），不限制会话总看图量。

### 1.3 离线确定性重放实测（`0` 付费模型调用）

利用 `T11__C`、`T02__C`、`T04__C`、`T06__C` 的真实 `evidence_crop` 坐标与缓存原图直接执行打包原型实测（脚本 `so01_proto_replay.py`）：

| Replay Case | 原 `evidence_crop` 次 / 跨步数 | 原多张放大图总块数 / 总字节 | Scaled-crop 直接合图 | **Native 1:1 拼接面板数** | **Native 1:1 总字节 (vs 原裁切)** | **打包+PNG编码总耗时** | **像素回读检验 (`max_diff` / `MAE`)** |
|---|---:|---:|---:|---:|---:|---:|---|
| `B2:T11_m09_competing_trajectory` | 30 / **9 steps** | 30 blocks / **4,175,424 B** | 14 panels / 4.30 MB (+3.1%) | **2 panels** (-93.3% blocks) | **839,747 B (-79.9%)** | **99.1 ms** | **`0` / `0.000000`** |
| `B2:T02_corner_indicator` | 4 / 1 step | 4 blocks / 346,082 B | 1 panel / 299.9 KB | **1 panel** (-75.0%) | **37,954 B (-89.0%)** | **5.4 ms** | **`0` / `0.000000`** |
| `R1:T04_before_after_occlusion` | 4 / 2 steps | 4 blocks / 55,737 B | 1 panel / 65.0 KB | **1 panel** (-75.0%) | **13,254 B (-76.2%)** | **3.7 ms** | **`0` / `0.000000`** |
| `R1:T06_pan_vs_local` | 9 / 3 steps | 9 blocks / 408,985 B | 5 panels / 387.8 KB | **1 panel** (-88.9%) | **114,449 B (-72.0%)** | **26.5 ms** | **`0` / `0.000000`** |

> **可确定的确定性收益**：每个 ROI 切片经 PNG 保存后重载比对 `int16` 像素差 **`max_abs_diff = 0`、`MAE = 0.000000`（完全比特无损）**，且单场打包编码开销均低于 `100 ms`，显著降低图像块数量（`T11` 30 → 2 块）与附件体积（`-72.0% ~ -89.0%`）。
> **待实测部分**：真实运行中 LLM 是否能通过较少轮次（例如将 9 步压缩为 1–3 步）完成同等裁切核查以及实际 `model_wait` 降幅，需由真实 Agent 对照实验检验。

---

## 2. 方向 B：目标导向观察需求入口 (`observation_query`) 与近邻帧容错

### 2.1 认知负担溯源
当前 `C` 条件要求 Agent 在动态树中通过 `observer_guide`、`requirement_query`（29 个布尔属性子句）、`change_search`、`evidence_views`（9 种视图 × 10 种 CR-05 策略）之间切换。实际表现显示：
- `T02__C` 调用了 7 次 `observer_guide`，仍误触发全套 `D1–D6`（`50.9s CPU / 877.6 MB RSS`）；
- 而 `T12__C` 仅取单一 **`D2`** 就以 **`15.0s CPU / 442.4 MB RSS / 123.1s / 0.1766 CNY`** 完成全部发现。

### 2.2 紧凑目标导向查询入口：`observation_query`
在不废弃底层高级工具、不预设固定观察路线的前提下，提供一个统一只读（零图像）入口 `observation_query`：

```jsonc
{
  "intent": "boundary_localization | state_change_screen | relation_evolution | static_readout",
  "window_seconds": [10.5, 16.5],   // 可选作用域；不传时先给极简时钟/覆盖概览，绝不自动全量计算
  "roi": [620, 88, 340, 190],       // 可选原生关注区域
  "known_pts": [12000, 12500]       // 可选已读 PTS（结合方向 C 避开重复推荐）
}
```

内部能力绑定映射保持 **最小化与可解释性**：
1. `state_change_screen` / `boundary_localization` → 默认仅激活 **`D2`** 局部对比扫描（对应 `T12` 实测路径：`15.0s CPU` 级别），而非强制 `D1–D6`；当且仅当局部无结果或 Agent 显式传入 `"need_camera_separation": true` 时再增算 `D4 / D1`。
2. `relation_evolution` → 仅在指定 `bounds` 内按 `T05` 所需计算关系维度，避免全片无范围初始化。
3. `static_readout` → 直接返回时钟密度与等距锚点 (`D6`, 零视觉计算)，引导快速 `source_resample` 或 `delivery_request`。
4. 随结果同步附带 **1 条兼容高级工具解锁指针**（保持 Agent 完全自由切换到 `visual_compare`、`compare_object_views` 等任何底层原语）。

### 2.3 `delivery_request` 非整帧 PTS 的确定性恢复契约
审计 `T07a__C` (`pts=7900`, 最近真实源帧 `7880`, 差 `-20 ticks = 20 ms`) 与 `T02__C` (`pts=4900`, 最近 `4880`, 差 `-20 ticks`) 显示：严苛拒收会引发一整轮高成本重推理（`T07a__C` 单次消耗 **`CNY 0.0960 / 89.6s`**）。

提出双模式确定性契约：
- **默认保守建议模式 (`snap_mode: "strict_with_suggestion"`，向后兼容)**：若 `pts` 非精确源帧，报错载荷中 **直接附带 `nearest_valid_pts` 与 `delta_ms`**（如 `{"bad_pts": 7900, "nearest_valid_pts": 7880, "delta_ms": -20, "source_frame": 197}`），消除 Agent 再调 `catalog_search` 反查帧号的整轮往返；
- **可选近邻对齐模式 (`snap_mode: "nearest_source"`)**：由 Agent 显式请求时自动取最近合法源帧，同时台账与信封严格写明 **`requested_pts=7900 -> delivered_source_pts=7880 (snap_delta_ms=-20)`**，杜绝伪造精确时间戳。
- 在离线 `manifest.pool`（500–800 帧）上实测最近帧检索时间 **`< 0.1 ms`**。
