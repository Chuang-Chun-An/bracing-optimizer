"""Planning authoring only. Read proposal first; no production/test writes.
Regenerates the complete MODIFIED requirement from the current main spec.
"""
from pathlib import Path
root=Path(__file__).resolve().parents[4]
change=Path(__file__).resolve().parents[1]
src=(root/'openspec/specs/dxf-corner-brace-occluded-rail-recognition/spec.md').read_text(encoding='utf8')
title='### Requirement: 完整候選必須全部列舉並優先於遮蔽 fallback'
start=src.index(title);end=src.index('### Requirement:',start+len(title))
body=src[start:end]
old='系統 MUST 先由 exact source finite fragments 建立無方向性的 canonical direction，並由該方向產生 deterministic canonical normal。'
new='系統 MUST 先依 dxf-corner-brace-visible-finite-support R1–R5，在可證明相同工程 scope 內由 maximal exact continuous visible finite supports 建立無方向性的 canonical direction，並由該方向產生 deterministic canonical normal；不能證明同 scope 者保持原 fragments 與原方向 seed 規則。'
assert old in body;body=body.replace(old,new)
old='至少一條長度 `>=100.0 mm` 的 fragment 才可建立方向，較短 fragment 只能加入已成立的方向 hypothesis。'
new='合法 scope 內至少一條長度 `>=100.0 mm` 的 maximal exact continuous support 才可建立方向；較短 supports 只能加入已成立的方向 hypothesis。Graph intersection 分割後的小 edges MUST NOT 重新套用此 seed 門檻；任何正 gap MUST NOT 拼成 continuous support。'
assert old in body;body=body.replace(old,new)
old='每個 track 將 fragments 投影至自己的 normalized supporting line，合併 overlap 與 `<=50.0 mm` seams；union length MUST NOT 重複計算。'
new='每個 track 的 offset、width 與 midline MUST 使用 R3 所定義唯一 physical finite support 的弧長加權，不以 raw fragments 或 canonical intervals 的數量加權。每個 track 將 finite coverage 投影至自己的 normalized supporting line，合併 overlap 與 `<=50.0 mm` seams；union length MUST NOT 重複計算。此 downstream seam policy MUST NOT 延長 canonical visible geometry 或計入實際來源長度／板外 continuation。'
assert old in body;body=body.replace(old,new)
old='- **WHEN** fragment 長度恰好為 `100.0 mm`\n- **THEN** 該 fragment MAY 建立 direction hypothesis\n- **AND** 較短 fragment MUST NOT 單獨建立方向'
new='- **WHEN** 合法 scope 的 maximal exact continuous support 長度恰好為 `100.0 mm`\n- **THEN** 該 support SHALL 可建立 direction hypothesis，即使原 fragments 或 graph edges 都小於100mm\n- **AND** 較短的獨立 support MUST NOT 單獨建立方向，正 gap 不得拼成 seed；scope 未證明者仍保留原 fragment 規則'
assert old in body;body=body.replace(old,new)
body+='''#### Scenario: Canonical支持不得依raw票數改變本體
- **WHEN** 同scope相同visible support只改duplicate、covered或exact adjacent fragmentation
- **THEN** seed、width、midline及工程body結果 SHALL依 R1–R5保持表示不變性；原fragment IDs及全部來源 SHALL保留provenance
- **AND** terminal cut SHALL來自可見finite contacts，不將hidden endpoints作額外物理邊界；端板唯一歸屬及全部工程gates SHALL不變

'''
nav='''## 閱讀導航

- **P0 現在必讀**：本頁完整修改的候選列舉要求；新capability R1/R3/R4。
- **P1 實作前閱讀**：design D1–D6、tasks Phase 1–4，尤其人工identity Blocking。
- **P2 需要時再讀**：未修改的coverage、extension、ownership predicates與Solver規格可先跳過；原要求其餘scenarios完整保留如下。

## MODIFIED Requirements

'''
p=change/'specs/dxf-corner-brace-occluded-rail-recognition/spec.md'
p.parent.mkdir(parents=True,exist_ok=True);p.write_text(nav+body,encoding='utf8')
print('Complete modified requirement; scenarios:',body.count('#### Scenario:'))
