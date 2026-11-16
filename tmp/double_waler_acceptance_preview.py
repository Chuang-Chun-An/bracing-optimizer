"""Plot frozen acceptance records without re-reading or changing the DXF."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

root = Path(__file__).resolve().parent
all_records = json.loads((root / "double-waler-after.json").read_text(encoding="utf-8"))
records = next(value for value in all_records.values()
               if any("1272" in member["source_handles"] for member in value["walers"]))
children = sorted((member for member in records["walers"] if "1272" in member["source_handles"]),
                  key=lambda member: member["double_waler"]["slot"])
near, far = children
assert near["engineering_line_authority"] == "automatic"
assert far["engineering_line_authority"] == "paired_face"
supports = [member for member in records["struts"] if near["id"] in (member["from_waler"], member["to_waler"])]
assert len(supports) == 15
assert not any(far["id"] in (member["from_waler"], member["to_waler"]) for member in records["struts"])

plt.rcParams.update({"font.family": "Microsoft JhengHei", "font.size": 11,
                     "axes.unicode_minus": False,
                     "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={"height_ratios": [1, 1.6]},
                         layout="constrained")
colors = ("#047c88", "#b86b12")
for ax in axes:
    for child, color in zip(children, colors):
        faces = child["double_waler"]["outer_faces"]
        bottom = min(point[1] for face in faces for point in face)
        ax.add_patch(Rectangle((-39000., bottom), 78000., child["source_width"],
                               color=color, alpha=.16))
        for face in faces:
            ax.plot(*zip(*face), color=color, lw=.8, alpha=.65)
        ax.plot(*zip(*child["double_waler"]["source_axis"]), color=color, lw=1, ls="--")
        ax.plot(*zip(child["start"], child["end"]), color=color, lw=2.4)
    for member in supports:
        ax.plot(*zip(member["start"], member["end"]), color="#425366", lw=1.2)
    ax.set_ylim(6800., 9400.)
    ax.set_ylabel("世界 Y（mm）")
    ax.grid(axis="y", alpha=.14)
axes[0].set_xlim(-40000., 40000.)
axes[0].set_title("Y05 第三層 · 來源 1272：15 支 Strut 只連接靠近的一支（橫向壓縮示意）", loc="left")
axes[0].text(0., 9200., "原始 DXF 未修改；組寬 828 mm；兩支各 414 mm；緊貼，間隙 0", ha="center")
axes[1].set_xlim(-2000., 2000.)
axes[1].set_aspect("equal", adjustable="box")
axes[1].set_title("局部等比例：實線為各支正式工程線，虛線為各支來源軸", loc="left")
axes[1].annotate("靠近支撐者：自身接觸面 Y=7972", (-500., 7972.), xytext=(-1850., 7170.),
                 color=colors[0], arrowprops={"arrowstyle": "->", "color": colors[0]})
axes[1].annotate("另一支：自身同側外緣 Y=8386\npaired_face，沒有虛構連接", (650., 8386.),
                 xytext=(200., 9080.), color=colors[1],
                 arrowprops={"arrowstyle": "->", "color": colors[1]})
axes[1].set_xlabel("世界 X（mm）")
fig.suptitle("雙圍令來源辨識驗收 · 共用排列求解與全圖角撐驗證另計", fontsize=16, fontweight="bold")
fig.savefig(root / "double-waler-y05-1272.png", dpi=160)
fig.savefig(root / "double-waler-y05-1272.svg")
print(root / "double-waler-y05-1272.png")
