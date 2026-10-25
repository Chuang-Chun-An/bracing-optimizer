# Tasks

## 實作前閱讀

- 第1組現在必讀：`proposal.md`的「快速摘要／主要流程」以及`design.md` Decision 1、5、6；對照spec的單一surface、placeholder與完整disposal scenarios。
- 第2組現在必讀：`design.md` Decision 2、3；對照spec的commit barrier、pending refresh、viewport handoff與recovery retry scenarios。
- 第3組現在必讀：`design.md` Decision 4及「Compatibility alias白箱盤點」；對照spec的正式刷新、selection canonical validation與alias lifecycle。
- 第4組現在必讀：`design.md` Decision 1、7；對照spec的重入、stale callback、runtime failure、double failure與shutdown scenarios。
- 第5組現在必讀：`design.md` Decision 5、8及本change全部Requirements；需要時再讀`docs/ARCHITECTURE.md`的Presentation／State Ownership與`docs/WORKFLOW.md`的測試／完成定義。

## 1. 建立單一 active surface 與輕量 placeholder

- [x] 1.1 依Design Decision 4完成`main.py`全部preview aliases、`_preview_*`欄位、embedded／popout references、direct draw／limits／toolbar call sites、Tk after／idle及Matplotlib connections的六類標記；範圍限Presentation，並以review checklist確認每個call site都有唯一分類且沒有移動Project／Result／dirty／persistence truth。
- [x] 1.2 在`SupportInputApp`加入host mode、單調transition generation、projection generation／pending refresh、last committed snapshot與committed active resolver；以狀態測試驗證每個穩定mode至多一個active interactive surface，recovery／closing為零，staged與export-only target不會被resolver回傳。
- [x] 1.3 擴充`MainPreviewSurface`完整disposal boundary：inactive、generation invalidation、取消surface／toolbar after、disconnect／unbind、清除artists／targets／history、解除Figure／Axes／Canvas／Toolbar／owner與銷毀widget；以idempotence與resource assertion測試確認成功commit後不留下hidden Figure／Canvas、callback、after id或disposed reference。
- [x] 1.4 將embedded／popout建立拆成共用renderer的明確surface factory與staged target configuration，保留啟動時embedded-first；以factory測試確認staged target不可互動、一般update不會取得它，rollback只dispose target而不dispose active source。
- [x] 1.5 在persistent preview host實作純Tk normal／recovery placeholder，提供叫回、恢復／重試、重新開啟與recovery匯出入口；以widget與resource測試確認placeholder不持有Figure／Axes／Canvas／Toolbar／Matplotlib connection，並以900×600、1024×768 GUI smoke驗證操作可見；無display skip須記錄為未取得證據。

## 2. 實作 commit barrier 與 viewport handoff

- [x] 2.1 建立stage → first render → final commit validation → commit共用transition pipeline；renderer必須明確接收staged target，並以測試驗證staged surface不經active resolver、未通過barrier前不顯示／不互動、首次建立失敗保留active source與正式state。
- [x] 2.2 實作projection generation／pending refresh commit barrier：first render後若正式Project／Result／visibility改變，commit前以最新state重畫；以注入測試驗證第一次可互動畫面已是最新內容、不會先commit舊畫面、多次pending refresh合併為必要最少次數且不render source與target兩份。
- [x] 2.3 將shared selection與target registration納入final validation；以first render後改變selection及staged target set測試驗證latest target set才可canonical validate／清除selection，過期staged或source target set不得改變shared selection。
- [x] 2.4 實作embedded → popout viewport handoff：capture純值snapshot，依popout比例只擴展current viewport，以最新內容重算home並以transferred current view初始化新的toolbar history；以不同canvas aspect ratio測試containment、limits可不同、embedded切換前狀態不被修改且history不跨surface。
- [x] 2.5 實作popout → embedded正常close／restore pipeline；成功commit embedded後才完整dispose popout，失敗rollback staged embedded並保留popout active；以測試驗證current viewport／selection handoff、新home、fresh history、aliases及resource disposal順序。
- [x] 2.6 實作recovery → embedded及recovery → popout的viewport優先序：last committed snapshot →最新內容home →safe empty-preview；以有效／無效／缺少snapshot及無內容測試驗證不讀disposed surface、stale alias或舊generation callback，且目標home永遠依最新內容重算。

## 3. 收斂 active routing、selection 與 compatibility aliases

- [x] 3.1 將`update_preview(preserve_view)`改為：穩定mode只render committed active surface、staging只標記generation／pending、recovery保留formal state且不建surface、closing no-op；以renderer call-count測試覆蓋四種mode及`preserve_view=True/False`，驗證placeholder／inactive／disposed surface不被render。
- [x] 3.2 將`self.figure`／`self.ax`／`self.canvas`／`self.preview_toolbar`／`self.preview_interaction`及surface-local`_preview_*`aliases綁定committed active surface；以mode matrix測試驗證active時一致、staging仍指來源、commit原子切換、recovery／closing為`None`或sentinel且不指向disposed object。
- [x] 3.3 逐一改造interaction、draw_idle、limits、toolbar home／update／history及drawing helper call sites，使一般入口走active resolver、staging／export接收明確target、host／cleanup使用專用reference；以spy測試驗證無active時依分類no-op或顯示可理解錯誤，且沒有`None → stale self.ax/self.canvas`fallback。
- [x] 3.4 讓canonical target validation只在commit barrier通過的最新committed target set執行；以embedded、popout、table三種selection入口及跨surface handoff測試shared stable`PreviewTargetKey`、有效selection保留、target消失／Project scope切換依既有條件清除。
- [x] 3.5 驗證selection-only update不呼叫`update_preview(preserve_view=False)`且不reset view；以viewport、home、zoom、toolbar history與renderer call-count斷言覆蓋embedded、popout及staging期間selection變更。

## 4. 實作 transition generation、failure 與 shutdown lifecycle

- [x] 4.1 讓open、restore、fallback、retry取得唯一單調transition generation，並讓staged surface、Toplevel／WM_DELETE_WINDOW、Tk after／idle、Matplotlib、resize、delayed redraw、failure、commit／rollback callback檢查generation與mode；以舊generation callback晚到測試驗證不commit、不改aliases／mode、不進renderer且不dispose新surface。
- [x] 4.2 實作`POPOUT_STAGING`／`EMBEDDED_STAGING`重入matrix；以double-click open、double restore、staged WM_DELETE_WINDOW、restore中再次close／open測試確認不建立第二個target、不破壞active source且rollback後舊callback無效。
- [x] 4.3 實作`RECOVERY_PLACEHOLDER` single retry gate；以連續／交錯點擊embedded與popout recovery action測試同時只有一個staged target、成功後才離開recovery、失敗後可再次retry且不殘留resource。
- [x] 4.4 依Decision 7實作runtime popout failure順序：立即inactive／generation invalidation → snapshot → embedded staging／barrier → commit後dispose popout；以failure injection驗證fallback期間popout不互動／refresh、selection與formal state保留、成功後只有embedded live。
- [x] 4.5 實作fallback雙重失敗：完整dispose inactive popout與staged embedded、清空aliases並進入recovery；以測試驗證retry／export仍可用、Project／Result／dirty／path／persistence不變，且同一failure lifecycle最多顯示一次錯誤。
- [x] 4.6 實作`CLOSING`專用shutdown：先使transition失效，再完整dispose active／staged resources且不執行fallback；以staging中關閉主畫面及late Tk／Matplotlib／resize／delayed redraw測試確認不commit、不重建surface、不重複cleanup或報錯。

## 5. 匯出、版面與最終驗證

- [x] 5.1 讓preview圖片匯出在embedded／popout使用其owner作dialog parent，在recovery使用主視窗；export-only renderer接收明確target且不走active resolver；以三種mode測試輸出、取消與failure後完整dispose，並驗證不建立hidden interactive surface。
- [x] 5.2 以export測試固定正式Project／Result／visibility與shared selection輸入、`preserve_view=False`完整圖面、固定temporary size及`finally`cleanup；斷言interactive viewport／home／selection／toolbar history、last snapshot、dirty與persistence均無副作用。
- [x] 5.3 執行focused preview／interaction／commit barrier／lifecycle／failure／export測試與900×600、1024×768 GUI layout smoke；記錄無display環境skip為未取得GUI證據，不得把skip當作通過、刪除測試或降低assertion。
- [x] 5.4 執行受影響的Presentation、Project switching、result visibility、selection與interface boundary tests；確認未修改PreviewTargetKey identity、drawing content、DXF Review、Domain、Solver、Project／Result／dirty／persistence contracts，只有實作形成新的長期architecture truth時才另行更新長期文件。
- [x] 5.5 執行完整測試套件並區分既有baseline failure與本change regression；驗證穩定狀態只有一個interactive Figure／Canvas、placeholder零Matplotlib resource、aliases不指disposed object、late callback不進renderer。
- [x] 5.6 執行`openspec validate use-single-active-main-preview --strict`；完成production implementation與測試後才執行`$openspec-verify-change use-single-active-main-preview`，逐項對照Proposal scope、全部Requirements／Scenarios、Design Decisions與本checklist，確認無第二套renderer或hidden active surface後才可提出archive。
