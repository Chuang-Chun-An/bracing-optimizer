"""Record the actual current-version user reply without waiving regression."""
from pathlib import Path
import re

CHANGE = Path('openspec/changes/optimize-dxf-preview-pan')
link = '../../../tmp/dxf_preview_pan_closure_20261113/manual-ux.json'
manual = f'''2026-11-14 使用者針對目前 M2＋8ms 回覆：**「已檢查全部情境，體驗可接受，未發現上述問題」**。[原始回覆及版本證據]({link})。已檢查全圖持續、放大跨 prepared 區域、快速反向、大跳、release、立即第二次拖曳、角色／高程篩選、selection 與至少一種工具；回覆確認持續與 release 停頓可接受，沒有漏圖、回跳、hit／selection 錯位或操作破壞。這是使用者實際回報，非代理觀察或錄影；不代表數值達到 33／50 ms，也不抵銷 foreground 回歸失敗。'''

p = CHANGE/'performance-report.md'
s = p.read_text(encoding='utf-8')
start = s.index('**人工 UX**：')
end = s.index('\n\n', start)
s = s[:start]+'**人工 UX 已接受**：'+manual+s[end:]
s = s.replace('現行 benchmark／分段證據完成不等於人工 UX 或未解 regression 已通過；本次 apply 尚未完成，不自動 archive。',
              '現行 benchmark／分段證據及目前版本人工 UX 已完成；foreground 回歸仍在釐清，本次 apply 尚未完成，不自動 archive。',1)
p.write_text(s,encoding='utf-8')

p = CHANGE/'verification-report.md'
s = p.read_text(encoding='utf-8')
current, history = s.split('## 2026-11-11 歷史階段快照',1)
current = current.replace('## 本輪驗證（2026-11-13）','## 本輪驗證（2026-11-13 測試、2026-11-14 人工接受）',1)
current = current.replace('44/47 active checkboxes；3.5／9.4／5.5 保持未完成。', '45/47 active checkboxes；3.5 已完成，9.4／5.5 保持未完成。',1)
current = current.replace('新增目前產品人工 scenario 尚待回覆。', '目前產品人工 scenario 於 2026-11-14 取得全部情境接受回覆。',1)
current = current.replace('必要剩餘是目前 M2＋8ms 人工 UX／首步收尾接受，以及未解 foreground 回歸的 disposition；', '目前 M2＋8ms 人工 UX／首步收尾已接受；必要剩餘是 foreground 回歸的 disposition；',1)
current = re.sub(r'^- \*\*3\.5、9\.4\*\*：.*\n', '', current, count=1, flags=re.M)
current = current.replace('需整合上述接受／disposition 後', '需完成上述 foreground disposition 後',1)
current = current.replace('### 已完成與證據\n\n', '### 已完成與證據\n\n- **3.5／人工接受**：'+manual+'\n\n',1)
current = current.replace('不能只依四份 source SHA 相同就認定系統原因或認定 UX 可接受。',
                          '不能只依四份 source SHA 相同就認定系統原因；UX 接受另以 2026-11-14 的實際使用者回覆為據。',1)
p.write_text(current+'## 2026-11-11 歷史階段快照'+history,encoding='utf-8')

p=CHANGE/'proposal.md'
s=p.read_text(encoding='utf-8').replace('原因未知，人工接受尚待補。','原因未知；2026-11-14 使用者已確認目前版本全部人工情境可接受，數值未達仍如實保留。',1)
p.write_text(s,encoding='utf-8')
p=CHANGE/'design.md'
s=p.read_text(encoding='utf-8').replace('人工 UX 與未解 foreground regression disposition 尚未完成；',
    '2026-11-14 使用者已確認全部人工 UX 情境可接受，foreground regression disposition 仍待完成；',1)
p.write_text(s,encoding='utf-8')
print('Recorded current M2+8ms user acceptance; foreground gate remains open.')
