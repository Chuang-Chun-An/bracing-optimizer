from pathlib import Path

path = Path('docs/ARCHITECTURE.md')
text = path.read_text(encoding='utf-8')
old = '已證明的來源→canonical 綁定共用同一筆 assignment，明確來源改值才分離。'
new = '已證明的來源→canonical 綁定共用同一筆 assignment。使用者個別高程命令只接受目前唯一的適用構件，Dialog 不提供整合前來源編輯或來源候選切換；舊版已分離來源及其高程仍按原契約恢復，不因入口移除被合併或清除。辨識用途分組沿用圍令第一／第二層，不新增其他構件層別。'
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding='utf-8')

path = Path('docs/WORKFLOW.md')
text = path.read_text(encoding='utf-8')
old = '五類角色可在工程資料個別修改；Column 無欄位。'
new = '五類角色可在工程資料個別修改，欄位固定對應目前選定構件；高程視窗不提供「整合前來源的個別高程」，工程資料也不提供來源候選切換。個別命令會先驗證目前構件資格，再解析高程；僅存在來源清冊的目標連空白或同值提交也拒絕，保留 revision、值、綁定與確認。Column 無欄位。'
assert text.count(old) == 1
text = text.replace(old, new)
old = '相同來源續作先重建並 replay 人工決策，再按既有來源／repair key 恢復高程，不按顯示 ID 或相似幾何猜配。'
new = old + '來源清冊、owner 綁定及舊版已分離來源高程繼續保存與恢復，移除編輯入口不遷移或清除資料；已恢復的目前構件仍可個別編輯。需分組的圍令沿用圖層分類的第一／第二層；其他類型不新增層別，不將任意不同 CAD 圖層視為隔離組或數值高程。'
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding='utf-8')

path = Path('openspec/changes/remove-dxf-source-elevation-editing/tasks.md')
text = path.read_text(encoding='utf-8')
for task in ('3.1', '3.2', '4.1'):
    text = text.replace(f'- [ ] {task} ', f'- [x] {task} ', 1)
path.write_text(text, encoding='utf-8')
