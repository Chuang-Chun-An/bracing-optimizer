"""Apply the user's explicit closure scope; retain historical evidence."""
from pathlib import Path
import re

ROOT = Path('openspec/changes/optimize-dxf-preview-pan')

def save(name: str, text: str) -> None:
    (ROOT / name).write_text(text, encoding='utf-8')

closure = '''## 本次產品收尾決策（2026-11-13）

正式交付基線為 M1 reusable scene、latest-position coalescing、guarded rebuild、release 合併一次 final FULL_SCENE、viewport／Canvas／hits 同步、lifecycle／generation 保護、專用父容器游標、M2 每側 10% prepared margin、原生圖元 budget／adoption guard／fallback，以及 PAN_INTERVAL_MS = 8。DesignZone preview annotations 保持停用。

本次完成的硬 gate 是顯示／命中／filters／工具／正式資料隔離正確性、生命週期、資源釋放、必要回歸與 boundary、目前 M2＋8ms 的人工拖曳驗收及 OpenSpec implementation verification。任何真實 correctness regression 都阻擋收尾。

33 ms median／50 ms p95／同輪原始 baseline median 改善至少 75% 保留為未達的 initial engineering target，不改寫既有數據，也不作為必須新增架構的產品 Blocking。首步／ready／跨界／release 的全部數據及歷史 ready +24% 無法回溯的原因保留為已知限制；不得隱藏新發現的 correctness 或不可接受 UX 問題。

D8／D9／D10 為 Rejected，不再執行；D11 為 Deferred research／non-blocking follow-up，technical feasibility 與 product adoption 均未成立，不建置 C extension、不改產品依賴或打包。M3 未觸發。下文研究規劃、當時缺口及否決記錄保留作歷史，不能解讀為本輪工作指令。收尾後才另開全面 DXF Preview review；本輪不擴張 wheel／resize／selection／hover 等優化，也不自動 sync／archive。

'''

p = (ROOT / 'proposal.md').read_text(encoding='utf-8')
p = p.replace('確認 Tk 原生擴充僅是待驗原型，產品仍為 M2＋8ms', '確認正式產品 M2＋8ms、硬 gate 與 deferred／rejected 邊界')
p = p.replace('| P1 原型前閱讀 |', '| P2 歷史研究，現在可跳過 |').replace('| P1 本輪原型前閱讀 |', '| P2 Deferred，現在可跳過 |')
p = p.replace('## 快速摘要\n\n', closure + '## 快速摘要\n\n', 1)
p = p.replace('- **最新入口**：本輪把', '- **歷史 D11 規劃入口（現已 deferred）**：當時把', 1)
p = p.replace('持續跟隨最新位置；定位並減少剩餘 Tk 成本', '持續跟隨最新位置；數值未達明列限制，本輪只做必要驗收')
p = p.replace('**In Scope**：`dxf_import/dialog.py`、`preview.py` 及必要的小型 Presentation helper；對應測試、拖曳量測工具與紀錄。使用者已同意新增 tools／tmp 內的「拖動時影像快取」隔離可行性原型，先依 design D8／tasks 11 驗證，不直接導入產品。', '**In Scope**：目前正式 M1／M2＋8ms 的必要 correctness 修正、對應測試、現行產品量測、人工 UX、文件與最終驗證。`dxf_import/dialog.py`、`preview.py` 及 `preview_pan.py` 為既有產品範圍。\n\n### 歷史研究範圍（已結束或 deferred，非本次 apply）\n\n先前授權的 tools／tmp 影像研究保留如下；D8～D10 已否決，D11 不執行。')
p = p.replace('原型尚待後續 apply；本輪只修訂三份 planning。', '此為當時規劃；目前 deferred，不待本 change 的後續 apply。')
p = p.replace('### 量測依據\n', '### 歷史量測依據（最新收尾見 performance-report 開頭）\n')
save('proposal.md', p)

d = (ROOT / 'design.md').read_text(encoding='utf-8')
d = d.replace('「方案摘要」、D11 的「範圍與流程」「階段出口」。Tk C 擴充尚未實作；D8～D10 截圖失敗的詳細時序可先跳過。', '「本次產品收尾決策」「方案摘要」；D8～D11 歷史研究可先跳過。')
d = d.replace('**P1 本輪原型前閱讀**', '**P2 Deferred 研究，需要時再讀**')
d = d.replace('## 方案摘要\n', closure + '## 方案摘要\n', 1)
d = d.replace('D11 現規劃工具內的 Tk C 擴充', 'D11 保留先前規劃、目前 deferred：工具內的 Tk C 擴充', 1)
d = d.replace('| D11 | 工具 C 擴充研究', '| D11（Deferred，非完成前置） | 工具 C 擴充研究', 1)
d = d.replace('33／50 ms、75% 及 D6 的硬邊界繼續適用。', '歷史階段曾以 33／50 ms、75% 驅動調查；2026-11-13 收尾決策將未達數值保留為已知限制。D6 的正確性、無 full fast path 與如實分組量測硬邊界繼續適用。')
d = d.replace('### D11 Tk 繪製中世界影像的有限原型計畫\n', '### D11 Tk 繪製中世界影像的有限原型計畫（Deferred／non-blocking）\n\n2026-11-13：以下保留未執行研究計畫，不屬本次 apply；technical feasibility／product adoption 均未成立，14.1～14.5 不勾完成。\n', 1)
d = d.replace('#### 指標分組及驗收級別\n', '#### 指標分組及驗收級別\n\n2026-11-13 收尾說明：下表初始數值目標保留且未達；它們不是本次交付 Blocking。不得漏圖／錯 hit、latest／單次收尾、生命週期與正式資料保護仍是硬 gate，並須取得目前 M2＋8ms 的人工接受結果。\n', 1)
d = d.replace('### D7 M1 實測後的調查與 M2 規劃\n', '### D7 M1 實測後的調查與 M2 規劃（歷史決策及已採用產品）\n\n以下調查順序保留為歷史，已採用的 cursor／M2／8ms 決策仍有效；本輪不重新執行候選研究。\n', 1)
save('design.md', d)

s = (ROOT / 'specs/dxf-review-preview-pan/spec.md').read_text(encoding='utf-8')
needle = '#### Scenario: 一般連續拖動\n'
s = s.replace(needle, '''本 change 的收尾 SHALL 以目前採用產品的 correctness、生命週期、回歸、正式資料隔離與人工拖曳接受結果為完成條件。Planning 的初始 33 ms median／50 ms p95／原始配對改善 75% 未達時 SHALL 如實列為已知限制，MUST NOT 宣稱達標；該數值本身不強制引入 image cache、C extension、spatial renderer 或新 backend。D8～D10 已否決、D11 deferred 與未觸發的 M3 均不構成本次必要產品功能；這不放寬下列任何畫面、命中或生命週期要求。

#### Scenario: 目前產品的人工拖曳收尾驗收

- **WHEN** 驗收本次已採用的正式產品版本
- **THEN** SHALL 分開保存該版本 benchmark 與人工操作回饋，不沿用其他排程版本的回覆充當目前驗收
- **AND** SHALL 涵蓋全圖／放大、連續／跨界／反向／大跳、release／立即新手勢、篩選／選取及至少一種工具；畫面、hits 與操作不得被破壞，持續拖動及收尾停頓須可接受

''' + needle, 1)
save('specs/dxf-review-preview-pan/spec.md', s)

t = (ROOT / 'tasks.md').read_text(encoding='utf-8')
t = t.replace('D11「範圍與流程」「階段出口」；本文件「目前進度與恢復順序」與第 14 組', '「本次產品收尾決策」、D1～D7；本文件「目前進度與恢復順序」與第 5／9 組')
t = t.replace('| P1 原型前閱讀：第 11 組 |', '| P2 Rejected 歷史：第 11 組 |').replace('| P1 調查前閱讀：第 12 組 |', '| P2 Rejected 歷史：第 12 組 |').replace('| P1 本輪原型：第 14 組 |', '| P2 Deferred：第 14 組 |')
start=t.index('可先跳過 M3 技術細節')
end=t.index('## 1. M1 基準', start)
t=t[:start]+'''可先跳過 D8～D11、M3、Solver、辨識、Main 及匯出實作。正式產品基線及硬 gate 見 proposal／design「本次產品收尾決策」。

## 目前進度與恢復順序

2026-11-13 依使用者明確收尾決策：原清單 42/54；11.2／11.3 為 Rejected（未通過），14.1～14.5 為 Deferred（未執行），改以非 checkbox 記錄原編號及完整工作，不冒充完成、不列產品 apply 待辦。其餘清單起始為 42/47，剩餘 3.5、6.2、9.4、5.4、5.5。

**A 本次必要**：現行 correctness／三類非空 hits／filters／工具／release／lifecycle／Pause-Resume／destroy／session／正式資料／fallback／資源測試 → focused／boundary／final regression → 現行產品 benchmark 與 M2＋8ms 人工驗收 → 長期 docs／verification／strict validation。

**B Known limitations／Deferred**：33／50 ms／75% 未達、剩餘 Tk/native/event 成本、歷史 ready +24% 無法歸因、非 correctness 的首步／尾端波動；D11 technical feasibility 與 product adoption 未成立；M3 未觸發。都不要求本輪新增架構。

**C Rejected，不再執行**：D8 不可靠 image capture、D9 離屏 capture、D10 正常 Canvas capture，以及 performance-report 已否決候選。已完成的調查 checkbox 僅代表調查完成，不代表候選通過或產品採用。

不得降低任何 correctness assertion；若發現真正 correctness regression，停止收尾並報告。M2＋16ms 的既有人工回饋不可代替目前 8ms；9.4 負責本次完整人工 gate。未取得實際回覆時保持未完成。未達工程目標如實列限制，不自動 sync／archive。

''' + t[end:]
lines=t.splitlines()
for i,line in enumerate(lines):
    m=re.match(r'- \[ \] (11\.[23]|14\.[1-5]) (.*)',line)
    if m:
        label='Rejected／未通過或未進入後續 gate' if m[1].startswith('11.') else 'Deferred／未執行；非本次 completion gate'
        lines[i]=f'- **{m[1]} — {label}**：{m[2]}'
    elif line.startswith('- [ ] 3.5 '):
        lines[i]='- [ ] 3.5 完成現行 M2＋8ms 首步／ready 證據驗收：保存直接時間線、press／cursor／hover／首次 motion／flush／Tk drain，確認 press 不建 scene/index；分列讀檔／辨識、cached Dialog 與各路徑 ready。原第三對 ready +24% 歷史原因未定位須明列 known limitation，不冒充已修復；現行數據與 9.4 人工接受結果共同判斷，不要求新架構。（D6、D7；spec：第一幀與跨界成本須納入驗收）'
    elif line.startswith('- [ ] 6.2 '):
        lines[i]='- [ ] 6.2 核對並更新現行三輪直接 press-to-first／motion-to-applied／ready／release 與分段原始紀錄，保留 instrumentation／環境／source hashes；不相加 medians、不把 Tk drain 稱為 display FPS。既有 flush／scheduler 診斷與主量測分開；無法回溯的歷史 ready +24% 及 native 歸因明列限制，本輪不再做深度研究。（D6、D7；spec：第一幀與跨界成本須納入驗收）'
    elif line.startswith('- [ ] 9.4 '):
        lines[i]='- [ ] 9.4 對目前正式 M2＋8ms 完成必要 focused／boundary／final regression、同版本 hashes／三輪五路徑 benchmark、正常 full 獨立等價與原生 burst。人工實際操作須涵蓋全圖持續、放大、prepared crossing、快速反向、大跳、release、立即第二次拖曳、角色／高程篩選、selection、至少一工具；記錄是否改善、持續／release 停頓是否可接受、無漏圖／回跳／hit 錯位／操作破壞。人工與合成事件分開，先前 16ms 回饋不充當 8ms。數值未達如實列限制。（D1～D7；全部 correctness 及人工收尾 scenario）'
    elif line.startswith('- [ ] 5.5 '):
        lines[i]='- [ ] 5.5 對照收斂後 proposal、全部適用 spec scenarios、D1～D7 已採用決策、tasks、performance／verification 完成 OpenSpec implementation verification；執行 openspec validate optimize-dxf-preview-pan --type change --strict --no-interactive，核對本輪 scoped diff。真正產品 correctness／人工 gate 未過保持未完成；工程數值未達列 known limitation，D8～D10 rejected、D11 deferred、M3 未觸發不算未實作產品。已知無關回歸失敗如實報告，不刪 test／skip／降 assertion；不自動 sync／archive。'
t='\n'.join(lines)+'\n'
t=t.replace('## 14. Tk 繪製中世界影像的 C 原型（已同意規劃，未實作）','## 14. Deferred research：Tk C 原型（非本次 completion gate）')
t=t.replace('M2 的核心與 focused tests 已完成，產品三對量測另列 performance report；9.4 及原最終驗收仍保留缺口。M3 仍只是候選方向，不以已勾選 checkbox 表示略過。只有具體證據與方案寫入既有 artifacts 後才加入相應產品小任務；所有產品／UX 缺口解決才結案。','M3 未觸發、非本次 completion gate；不得因數值未達自動啟動。本次只完成 3.5／6.2／9.4／5.4／5.5 的正式產品收尾，不新增研究任務。')
save('tasks.md',t)

p=(ROOT/'performance-report.md').read_text(encoding='utf-8')
p=p.replace('## 目前結論\n','## 歷史：M1 階段結論\n',1)
p=p.replace('## 後續建議與驗收缺口\n','## 歷史：當時後續建議與驗收缺口\n',1)
p=p.replace('### 最終 disposition 與待決範圍\n','### 歷史：8ms 階段的 disposition 與研究建議\n',1)
pos=p.index('## 歷史：M1 階段結論')
p=p[:pos]+closure+'''### 本輪證據狀態

產品與既有最後 M2＋8ms raw 的四份 source hashes 相同。本輪 focused／boundary／final regression、現行 benchmark 與人工 UX 結果完成後更新本節；當前不宣告驗收完成。舊 raw／配對／負面結果全部保留，下列歷史「未達／下一步」不覆蓋本輪收尾決策。

'''+p[pos:]
save('performance-report.md',p)

v=(ROOT/'verification-report.md').read_text(encoding='utf-8')
v=v.replace('最新第 13 組另讀 [正常來源研究](displayed-cache-report.md)「結論與下一步」；D9 需要追溯再讀。本文件是缺口清單，並非結案證明。','本輪只看開頭「本次產品收尾決策／本輪驗證」；D8～D11 歷史可先跳過。')
idx=v.index('## 驗證結論')
history=v[idx:]
history=re.sub(r'^(#{2,3}) (.+)$',r'\1 歷史：\2',history,flags=re.M)
v=v[:idx]+closure+'''## 本輪驗證（待測試及目前版本人工回覆）

目前尚未宣告 apply 完成。D11 deferred、D8～D10 rejected、M3 未觸發均非產品 Blocking；correctness、生命週期與 M2＋8ms 人工接受仍是硬 gate。完成測試後更新 Completeness／Correctness／Coherence 及具體證據。

## 2026-11-11 歷史階段快照（以下非目前完成判定）

'''+history
save('verification-report.md',v)
print('Reconciled proposal/design/spec/tasks/performance/verification; retained historical evidence.')
