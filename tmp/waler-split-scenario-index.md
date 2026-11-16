### dxf-double-support-recognition

| Scenario | Evidence |
|---|---|
| [兩支支撐連到不同子段](specs/dxf-double-support-recognition/spec.md#L15) | [test_dxf_waler_split_workflow.py:105](../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [兩支都連到同一子段](specs/dxf-double-support-recognition/spec.md#L20) | [test_dxf_waler_split_workflow.py:105](../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [切點在有效雙路兩接點之間](specs/dxf-double-support-recognition/spec.md#L35) | [test_dxf_waler_split_workflow.py:105](../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [自動與人工同樣受到保護](specs/dxf-double-support-recognition/spec.md#L40) | [test_dxf_waler_split_workflow.py:105](../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [兩支留在同側可保留配對](specs/dxf-double-support-recognition/spec.md#L45) | [test_dxf_waler_split_workflow.py:105](../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [無關既有失效紀錄](specs/dxf-double-support-recognition/spec.md#L50) | [test_dxf_manual_double_support.py:380](../../../tests/test_dxf_manual_double_support.py#L380) |
| [Pair 同名不能掩蓋錯 child topology](specs/dxf-double-support-recognition/spec.md#L55) | [test_dxf_waler_split_workflow.py:105](../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [取消不能以 child pair 消失免除保護](specs/dxf-double-support-recognition/spec.md#L60) | [test_dxf_waler_split_workflow.py:126](../../../tests/test_dxf_waler_split_workflow.py#L126) |

### dxf-source-exclusion-workflow

| Scenario | Evidence |
|---|---|
| [標記任一子段會排除全部同源段](specs/dxf-source-exclusion-workflow/spec.md#L19) | [test_dxf_waler_split_lifecycle.py:102](../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [同源 siblings 標記去重](specs/dxf-source-exclusion-workflow/spec.md#L24) | [test_dxf_waler_split_lifecycle.py:102](../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [相同 handles 沒有血緣證明](specs/dxf-source-exclusion-workflow/spec.md#L29) | [test_dxf_source_exclusion.py:362](../../../tests/test_dxf_source_exclusion.py#L362) |
| [還原重播但不重新合併](specs/dxf-source-exclusion-workflow/spec.md#L34) | [test_dxf_waler_split_lifecycle.py:102](../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [排除期間取消切割不還原來源](specs/dxf-source-exclusion-workflow/spec.md#L39) | [test_dxf_waler_split_lifecycle.py:182](../../../tests/test_dxf_waler_split_lifecycle.py#L182) |

### dxf-waler-splitting

| Scenario | Evidence |
|---|---|
| [輸入距離直接分成兩段](specs/dxf-waler-splitting/spec.md#L21) | [test_dxf_waler_split_workflow.py:140](../../../tests/test_dxf_waler_split_workflow.py#L140) |
| [尚未正式化或沒有唯一目標](specs/dxf-waler-splitting/spec.md#L27) | [test_dxf_waler_split.py:71](../../../tests/test_dxf_waler_split.py#L71) |
| [開窗後改變選取或正式資料](specs/dxf-waler-splitting/spec.md#L32) | [test_dxf_waler_split_workflow.py:165](../../../tests/test_dxf_waler_split_workflow.py#L165) |
| [只有合法正式 Parent 才進入後續檢查](specs/dxf-waler-splitting/spec.md#L49) | [test_dxf_waler_split.py:27](../../../tests/test_dxf_waler_split.py#L27) |
| [Parent 原有問題不得靠切割修復](specs/dxf-waler-splitting/spec.md#L54) | [test_dxf_waler_split.py:71](../../../tests/test_dxf_waler_split.py#L71) |
| [無關來源有 blocker 但目標 Parent 合法](specs/dxf-waler-splitting/spec.md#L59) | [test_dxf_waler_split.py:71](../../../tests/test_dxf_waler_split.py#L71) |
| [新 child relation 不補 Parent 缺失事實](specs/dxf-waler-splitting/spec.md#L64) | [test_dxf_waler_split.py:71](../../../tests/test_dxf_waler_split.py#L71) |
| [禁止點 300 mm 邊界](specs/dxf-waler-splitting/spec.md#L79) | [test_dxf_waler_split.py:37](../../../tests/test_dxf_waler_split.py#L37) |
| [檢查角撐衍生點](specs/dxf-waler-splitting/spec.md#L84) | [test_dxf_waler_split_lifecycle.py:64](../../../tests/test_dxf_waler_split_lifecycle.py#L64) |
| [最小長度等號與無材料解](specs/dxf-waler-splitting/spec.md#L89) | [test_dxf_waler_split.py:27](../../../tests/test_dxf_waler_split.py#L27) |
| [旋轉座標與斜向圍令](specs/dxf-waler-splitting/spec.md#L95) | [test_dxf_waler_split.py:92](../../../tests/test_dxf_waler_split.py#L92) |
| [切割不得先消除禁止點再通過](specs/dxf-waler-splitting/spec.md#L100) | [test_dxf_waler_split_lifecycle.py:214](../../../tests/test_dxf_waler_split_lifecycle.py#L214) |
| [Pre-split 通過但 post-split relation 不合法](specs/dxf-waler-splitting/spec.md#L115) | [test_dxf_waler_split_lifecycle.py:198](../../../tests/test_dxf_waler_split_lifecycle.py#L198) |
| [Post-split relation 消失或改指不能削弱保護](specs/dxf-waler-splitting/spec.md#L120) | [test_dxf_waler_split_lifecycle.py:198](../../../tests/test_dxf_waler_split_lifecycle.py#L198) |
| [保護資料改變必須整批重新規劃](specs/dxf-waler-splitting/spec.md#L125) | [test_dxf_waler_split_workflow.py:45](../../../tests/test_dxf_waler_split_workflow.py#L45) |
| [Post-split 新限制仍須檢查切口](specs/dxf-waler-splitting/spec.md#L130) | [test_dxf_waler_split_lifecycle.py:198](../../../tests/test_dxf_waler_split_lifecycle.py#L198) |
| [Parent station 與 child-local station 正確轉換](specs/dxf-waler-splitting/spec.md#L141) | [test_dxf_waler_split_lifecycle.py:148](../../../tests/test_dxf_waler_split_lifecycle.py#L148) |
| [再切後段使用後段自身基準](specs/dxf-waler-splitting/spec.md#L146) | [test_dxf_waler_split_lifecycle.py:148](../../../tests/test_dxf_waler_split_lifecycle.py#L148) |
| [相同 handles 的兩段各自確認](specs/dxf-waler-splitting/spec.md#L157) | [test_dxf_waler_split_identity.py:37](../../../tests/test_dxf_waler_split_identity.py#L37) |
| [改號與辨識順序變動](specs/dxf-waler-splitting/spec.md#L162) | [test_dxf_waler_split_identity.py:25](../../../tests/test_dxf_waler_split_identity.py#L25) |
| [已人工正式化且有尺寸設定](specs/dxf-waler-splitting/spec.md#L175) | [test_dxf_waler_split_lifecycle.py:26](../../../tests/test_dxf_waler_split_lifecycle.py#L26) |
| [接點重對應但不改支撐分區](specs/dxf-waler-splitting/spec.md#L180) | [test_dxf_waler_split_project.py:71](../../../tests/test_dxf_waler_split_project.py#L71) |
| [只有選取的一層被切割](specs/dxf-waler-splitting/spec.md#L185) | [test_dxf_waler_split_lifecycle.py:85](../../../tests/test_dxf_waler_split_lifecycle.py#L85) |
| [後續修改使既存切口不再合法](specs/dxf-waler-splitting/spec.md#L190) | [test_dxf_waler_split_lifecycle.py:169](../../../tests/test_dxf_waler_split_lifecycle.py#L169) |
| [三段逐次回復](specs/dxf-waler-splitting/spec.md#L208) | [test_dxf_waler_split_workflow.py:140](../../../tests/test_dxf_waler_split_workflow.py#L140) |
| [不同原來源共用成功順序](specs/dxf-waler-splitting/spec.md#L213) | [test_dxf_waler_split_lifecycle.py:234](../../../tests/test_dxf_waler_split_lifecycle.py#L234) |
| [保留其他來源後來的編輯](specs/dxf-waler-splitting/spec.md#L218) | [test_dxf_waler_split_lifecycle.py:234](../../../tests/test_dxf_waler_split_lifecycle.py#L234) |
| [Cancel 不得先消除 child dependency 再放行](specs/dxf-waler-splitting/spec.md#L223) | [test_dxf_waler_split_workflow.py:126](../../../tests/test_dxf_waler_split_workflow.py#L126) |
| [已失效切割可安全撤回](specs/dxf-waler-splitting/spec.md#L228) | [test_dxf_waler_split_lifecycle.py:158](../../../tests/test_dxf_waler_split_lifecycle.py#L158) |
| [雙路或重建失敗零副作用](specs/dxf-waler-splitting/spec.md#L241) | [test_dxf_waler_split_workflow.py:58](../../../tests/test_dxf_waler_split_workflow.py#L58) |
| [待排除期間不能切割](specs/dxf-waler-splitting/spec.md#L246) | [test_dxf_waler_split_lifecycle.py:102](../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [同一提交不重複執行](specs/dxf-waler-splitting/spec.md#L251) | [test_dxf_waler_split_workflow.py:140](../../../tests/test_dxf_waler_split_workflow.py#L140) |
| [Disk Resume 與目前 session 等價](specs/dxf-waler-splitting/spec.md#L262) | [test_dxf_waler_split_workflow.py:75](../../../tests/test_dxf_waler_split_workflow.py#L75) |
| [新區塊缺省與毀損](specs/dxf-waler-splitting/spec.md#L267) | [test_dxf_waler_split_state.py:47](../../../tests/test_dxf_waler_split_state.py#L47) |
| [附加匯入重新配置正式 ID](specs/dxf-waler-splitting/spec.md#L278) | [test_dxf_waler_split_project.py:71](../../../tests/test_dxf_waler_split_project.py#L71) |
| [Completed 保存不重建](specs/dxf-waler-splitting/spec.md#L283) | [test_dxf_waler_split_project.py:123](../../../tests/test_dxf_waler_split_project.py#L123) |

### paused-dxf-review-source-relink

| Scenario | Evidence |
|---|---|
| [Handle 改變但幾何唯一對應](specs/paused-dxf-review-source-relink/spec.md#L17) | [test_dxf_review_recovery.py:277](../../../tests/test_dxf_review_recovery.py#L277) |
| [候選增加關鍵構件](specs/paused-dxf-review-source-relink/spec.md#L22) | [test_dxf_review_recovery.py:355](../../../tests/test_dxf_review_recovery.py#L355) |
| [既有關鍵構件缺少配對](specs/paused-dxf-review-source-relink/spec.md#L27) | [test_dxf_review_recovery.py:320](../../../tests/test_dxf_review_recovery.py#L320) |
| [既有關鍵構件配對歧義](specs/paused-dxf-review-source-relink/spec.md#L32) | [test_dxf_review_recovery.py:337](../../../tests/test_dxf_review_recovery.py#L337) |
| [合法切割血緣使用一個 root 配對](specs/paused-dxf-review-source-relink/spec.md#L37) | [test_dxf_waler_split_lifecycle.py:223](../../../tests/test_dxf_waler_split_lifecycle.py#L223) |
| [改路徑但內容相同](specs/paused-dxf-review-source-relink/spec.md#L49) | [test_project_service.py:426](../../../tests/test_project_service.py#L426) |
| [無 cache 恢復](specs/paused-dxf-review-source-relink/spec.md#L54) | [test_dxf_waler_split_workflow.py:75](../../../tests/test_dxf_waler_split_workflow.py#L75) |
| [人工三段不是三個原始 critical sources](specs/paused-dxf-review-source-relink/spec.md#L67) | [test_dxf_waler_split_lifecycle.py:223](../../../tests/test_dxf_waler_split_lifecycle.py#L223) |
| [相同 exact subject 但內容不同](specs/paused-dxf-review-source-relink/spec.md#L73) | [test_dxf_waler_split_lifecycle.py:280](../../../tests/test_dxf_waler_split_lifecycle.py#L280) |
| [原來源只能幾何重配](specs/paused-dxf-review-source-relink/spec.md#L78) | [test_dxf_waler_split_lifecycle.py:246](../../../tests/test_dxf_waler_split_lifecycle.py#L246) |
| [原來源本身配對歧義](specs/paused-dxf-review-source-relink/spec.md#L83) | [test_dxf_review_recovery.py:442](../../../tests/test_dxf_review_recovery.py#L442) |
