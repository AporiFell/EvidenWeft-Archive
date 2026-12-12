"""Author the offline per-claim review (REVIEW.json).

Every judgement below was made by reading the claim text against the rubric frozen in
DESIGN.md §9 and inspecting the cited source frames in evaluation/frames/. The
"frames examined" field records which frames were actually looked at.

Boundary rule applied (stated explicitly because the frozen rubric fixed the items and
thresholds but not this boundary):
  * a geometric/appearance descriptor of the SAME predicate's entities that makes that
    one relation precise counts as support for the head predicate;
  * a descriptor that is an independent property of a different entity, a separate
    absence/presence fact, or a second named attribute of the same object counts as a
    second predicate and fails A1/A2.
A sensitivity analysis under the looser boundary is reported in ATOMICITY_EVALUATION.json.
"""
import json
from pathlib import Path

ROOT = Path("<local-path>")

T = True
F = False

# (claim_id, A1..A7, C1..C6, atomicity_note, semantic_note, frames_examined)
CLAIMS = [
    ("P01",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "位置断言同时断言了瓶子与手的相邻关系（第二个独立可核查事实），不是单一核心谓词。",
     "0.570 秒帧确认瓶子位于画面中下部偏左且上端靠近手的下缘；位置与手关系均与画面一致。",
     ["f017_pts570_first_appear.png", "crop_first_appear_570.png"]),
    ("P02",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一关系判断（瓶口/上端与手的上下关系）；瓶身垂向是同一关系的几何描述。",
     "0.770 秒帧确认瓶子在手下垂直悬垂。",
     ["f023_pts770_held_below_hand.png"]),
    ("P03",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "谓词本身写作“高度及与手的关系”，把两个不同属性合并进一条命题（原子性约束 2）。",
     "1.338 秒帧确认瓶体升至脸/头高度、手在下方。",
     ["f040_pts1338_raised.png"]),
    ("P04",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "手的姿态与“瓶体只剩顶缘模糊”属于两个不同对象的独立事实。",
     "1.538 秒裁切确认五指分开、掌心无瓶，顶缘有浅色模糊。",
     ["f046_pts1538_release.png", "exact_P04_crop_1538.png"]),
    ("P05",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一谓词（在这些枚举检查帧中不可见）。多个时间点同状态被枚举而非合并为区间内始终成立；unknown_boundary 明确排除中间帧。"
     "注：存储层对该记录发出 W_INTERVAL_FROM_DISCRETE_SAMPLES 结构提示。",
     "抽查 1705/2072/2739 三帧确认画面内无瓶。",
     ["montage_gap.png", "f051_pts1705_gap_first.png", "f062_pts2072_gap_mid.png", "f082_pts2739_gap_last.png"]),
    ("P06",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一观察（顶缘何处出现何种模糊）；主体已用“瓶状浅色模糊”限定，未冒充身份确认。",
     "2.806 秒帧确认头顶上方顶缘出现浅色竖向模糊。",
     ["f084_pts2806_reentry.png", "montage_gap.png"]),
    ("P07",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一形态判断。",
     "2.973 秒帧确认从头顶延伸到胸前的宽阔竖向拖影。",
     ["f089_pts2973_descending_blur.png", "montage_motion.png"]),
    ("P08",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "位置判断之外又断言了“蓝色标签横带可见”这一独立属性，属两个不同属性合并。",
     "3.273 秒帧确认瓶在躯干前方、蓝色标签带可见、有强运动模糊。",
     ["f098_pts3273_torso_blur.png", "montage_motion.png"]),
    ("P09",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一朝向判断；文字方向、瓶肩在上、长轴近垂直都是同一朝向判断的可见依据。",
     "3.406 秒原图与按 citing 区域复刻的 2 倍裁切确认标签为正立方向、瓶肩在标签上方（文字有运动模糊）。",
     ["f102_pts3406_upright_label.png", "exact_P09_crop_3406.png"]),
    ("P10",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一朝向判断；与 P09 是不同时间点，未被合并。",
     "6.910 秒帧与 3 倍裁切确认标签正立、“ICE MOUNTAIN”可读、瓶肩在上。",
     ["f207_pts6910_final.png", "crop_final_label_6910.png"]),
    ("P11",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "手的可见位置之外又断言了“五指自然向下”的姿态与“未包住瓶身”的抓握缺失，属三个可独立核查的判断。",
     "6.910 秒帧确认左手垂在瓶体左缘外、掌在瓶外。",
     ["f207_pts6910_final.png", "crop_final_left_hand_6910.png"]),
    ("P12",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "与 P11 同构：位置 + 姿态/接触缺失合并。",
     "6.910 秒帧确认右手沿体侧下垂、与瓶右缘分开。",
     ["f207_pts6910_final.png"]),
    ("P13",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一关系判断（无可见接住/握持），多帧同状态被枚举；unknown_boundary 排除遮挡导致的极小接触。",
     "抽查 3273 与 6.910 秒帧确认瓶在躯干前方、双手在瓶体外侧。",
     ["f098_pts3273_torso_blur.png", "f207_pts6910_final.png"]),
    ("P14",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "下部边界之外又断言了“无可见瓶底轮廓/地面/台面接触线”，是对其他对象存在性的独立断言。",
     "6.910 秒帧及底部 3 倍裁切确认瓶体延伸到有效画面下缘、边界处无瓶底或支撑面。",
     ["f207_pts6910_final.png", "crop_final_base_boundary_6910.png"]),
    ("P15",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一关系判断（无可见抓握/支撑）；两只手属于同一关系的两个可见实例。",
     "6.910 秒帧确认瓶身两侧无可见手指或掌心接触。",
     ["f207_pts6910_final.png", "crop_final_left_hand_6910.png"]),
    ("P16",
     (F, F, T, T, T, T, T),
     (T, T, T, T, T, T),
     "谓词写作“位置与朝向”，两个属性合并（原子性约束 2）；区间为采样帧限定。",
     "抽查 3807/5041/6309/6910 帧确认瓶体保持直立、位于身体前方同一区域。",
     ["f114_pts3807.png", "f151_pts5041.png", "f189_pts6309.png", "montage_settled.png"]),
    ("P17",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一认知状态判断（支撑原因不可确认），枚举的是同一判断的边界而非多个事实。",
     "末帧与底部裁切确认瓶底、接触线与支撑面均不可见，双手无可见抓握；\"无法确认\"成立。",
     ["f207_pts6910_final.png", "crop_final_base_boundary_6910.png"]),
    ("P18",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "v2 已将命题收窄为“在枚举检查帧中不可见 + 这些属性不可见”，并记录修正原因；单一不可确认判断。",
     "抽查 1705/2072/2739 帧确认出画区间内无瓶；2.806/2.973 帧确认只见模糊。v1→v2 的收窄是合法纠错。",
     ["montage_gap.png", "f084_pts2806_reentry.png", "f089_pts2973_descending_blur.png"]),
    ("P19",
     (T, T, T, T, T, T, T),
     (T, T, T, T, T, T),
     "单一关系判断（手臂未伸入瓶体拖影）；两个时间点为同状态枚举。",
     "2.973 与 3.106 秒帧确认双臂沿身体下垂、手在腰线以下、未伸入拖影。",
     ["f089_pts2973_descending_blur.png", "f093_pts3106.png", "montage_settled.png"]),
]

ATOMIC = ["A1", "A2", "A3", "A4", "A5", "A6", "A7"]
SEM = ["C1", "C2", "C3", "C4", "C5", "C6"]

review = {
    "study": "ECR-03",
    "condition": "B",
    "reviewer": "offline per-claim reading by the experiment author",
    "rubric_frozen_in": "DESIGN.md §9",
    "boundary_rule_applied": (
        "A descriptor of the same predicate's entities that makes one relation precise counts as support for the head "
        "predicate. An independent property of a different entity, a separate absence/presence fact, or a second named "
        "attribute of the same object counts as a second predicate."
    ),
    "boundary_rule_was_not_pre_specified": True,
    "claims": {},
}
for claim_id, atomic_flags, sem_flags, atomic_note, sem_note, frames in CLAIMS:
    entry = {
        **{item: atomic_flags[index] for index, item in enumerate(ATOMIC)},
        **{item: sem_flags[index] for index, item in enumerate(SEM)},
        "atomicity_note": atomic_note,
        "semantic_note": sem_note,
        "frames_examined": frames,
    }
    review["claims"][claim_id] = entry

qualified = sum(
    1 for entry in review["claims"].values() if all(entry[item] for item in ATOMIC)
)
correct = sum(
    1 for entry in review["claims"].values()
    if all(entry[item] for item in SEM) and entry["C5"]
)
review["summary"] = {
    "claims_reviewed": len(review["claims"]),
    "atomically_qualified": qualified,
    "atomic_pass_rate": round(qualified / len(review["claims"]), 4),
    "semantically_correct": correct,
}
(ROOT / "evaluation" / "REVIEW.json").write_text(
    json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(json.dumps(review["summary"], ensure_ascii=False, indent=2))
