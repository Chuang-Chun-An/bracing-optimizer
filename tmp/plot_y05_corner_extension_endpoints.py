"""Plot recorded source geometry and the two measured extension endpoints."""
import math
import pickle
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from dxf_import.geometry import _line_segment_intersection_point

root = Path('tmp/y05_third_corner_diagnosis')
result = pickle.loads((root / 'result.pkl').read_bytes())
body = next(b for b in result.corner_brace_body_evidence
            if b.source_handles == ('16C5',) and abs(b.rail_separation_mm - 300) < .01)
waler = next(w for w in result.walers if w.id == 'W9')
q = _line_segment_intersection_point(body.midline,
    ((waler.start[0], 7972.), (waler.end[0], 7972.)), 2.)
r = _line_segment_intersection_point(body.midline, (waler.start, waler.end), 2.)
p = min(body.midline, key=lambda a: math.dist(a, r))
def xy(a):
    return (a[0] - q[0], a[1] - q[1])

plt.rcParams['font.family'] = ['Microsoft JhengHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
fig, ax = plt.subplots(figsize=(10, 7.8))
for g in result.source_geometry:
    if g.role != 'corner_brace' or g.source_handle != '16C5':
        continue
    pts = (*g.points, g.points[0]) if g.closed else g.points
    ax.plot([xy(a)[0] for a in pts], [xy(a)[1] for a in pts], color='#b0b8c2', lw=.7)
for track in body.rail_tracks:
    a, b = map(xy, track.supporting_line)
    ax.plot([a[0], b[0]], [a[1], b[1]], color='#16836d', lw=2)
ax.axhline(0, color='#c35119', lw=1.8)
ax.axhline(r[1]-q[1], color='#804ca6', lw=1.8, linestyle='--')
pp, qq, rr = map(xy, (p, q, r))
ax.plot([pp[0], qq[0]], [pp[1], qq[1]], color='#1869ae', lw=3)
ax.plot([qq[0], rr[0]], [qq[1], rr[1]], color='#804ca6', lw=3, linestyle='--')
for a, color in ((pp, '#16836d'), (qq, '#c35119'), (rr, '#804ca6')):
    ax.scatter(*a, s=62, color=color, edgecolors='white', zorder=8)
ax.annotate('P　本體邊線可見端的中線位置', pp, xytext=(-520, -350),
            arrowprops={'arrowstyle':'-', 'color':'#555'}, fontsize=11)
ax.annotate('Q　來源朝支撐的外緣交點\ny = 7972 mm', qq, xytext=(120, -105),
            arrowprops={'arrowstyle':'-', 'color':'#555'}, fontsize=11, color='#a03b13')
ax.annotate('R　前次重現使用的暫用圍令線交點\ny = 8179 mm', rr, xytext=(-480, 310),
            arrowprops={'arrowstyle':'-', 'color':'#555'}, fontsize=11, color='#704095')
ax.text(-205, -85, 'P → Q：約 357 mm', color='#1869ae', fontsize=12,
        rotation=45, rotation_mode='anchor')
ax.text(55, 85, 'Q → R：再多約 293 mm', color='#704095', fontsize=11,
        rotation=45, rotation_mode='anchor')
ax.set_title('前次重現案例 16C5：650 mm 的量測終點在哪裡？\nP → R = 357 + 293 ≈ 650 mm', fontsize=15, pad=20)
ax.set_xlim(-610, 610); ax.set_ylim(-560, 400); ax.set_aspect('equal')
ax.set_xlabel('相對 Q 的水平位置（mm）'); ax.set_ylabel('相對 Q 的垂直位置（mm）')
ax.grid(alpha=.15)
fig.text(.1, .025, '依 DXF 座標繪製；此為前次案例的量測對照，未將使用者截圖指定為同一個來源圖塊。', fontsize=10, color='#555')
fig.tight_layout(rect=(0, .05, 1, 1))
fig.savefig(root/'extension_endpoints_16c5.png', dpi=150)
print('P',p,'Q',q,'R',r)
print('P-Q',math.dist(p,q),'P-R',math.dist(p,r),'Q-R',math.dist(q,r))
