# 必要接點設定的人工編輯一致性

## 閱讀導航

- **P0 現在必讀**：「必要接點設定必須納入 target-scoped stale 檢查」。
- **P1 實作前閱讀**：`../../design.md` D5；主規格確認／cancel／no-op；新 `support-required-joints` 共用驗證 Requirement。
- **P2 需要時再讀**：主規格 shared layout 及前置 plural result 契約。Waler Editor 可先跳過。

## ADDED Requirements

### Requirement: 必要接點設定必須納入 target-scoped stale 檢查

Support Editor SHALL 將開啟時 target 及本次會同步的 shared member 之 canonical三槽位置／side及槽位身份納入baseline。確認時任一受影響 member 的設定改變 SHALL 判 stale 並拒絕提交，即使 pieces 相同；無關支撐設定改變 MUST NOT 單獨觸發 target stale，確認 SHALL 以目前正式 solution 重新 staging 並保留其他較新結果。必要位置或適用同區Jack側別不符的可解析draft SHALL 透過同一 evaluator 產生 invalid／完整 issues；僅使用者確認、未 stale 且 layout 有實際差異時 SHALL 沿既有流程保存。取消、關閉及 canonical no-op SHALL 保留成果、metadata、時間、dirty 與正式畫面；不得以開啟或 no-op 偷偷重驗 saved verdict。MUST NOT 從editor改寫主畫面正式三槽設定。

Staging SHALL 使用已確認的材料累積整數 mm／Gap 模型及各 lane own context；MUST NOT 從螢幕繪圖座標量測必要接點，或以 partner 的 Gap／score／issues 代替本 lane 評估。原始人工長度輸入 SHALL 先經既有 normalizer，接點與side匹配 SHALL 以該次normalized pieces及effective local piles推導的actual region／Jack endpoints進行，不能為命中位置新增 rounding／容差。自動入口對 4780 等已證明算術不可達位置的警告／停止求解 SHALL NOT 改成禁止可解析人工 engineering-invalid 布局的既有確認保存；人工缺少接點或side不符仍 SHALL 保存完整issue，不宣稱命中或物理施工位置保證。

#### Scenario: Shared 人工布局的 Gap、接點與側別 facts

- **WHEN** 兩 lane 共用相同人工 pieces，但各自有效 L 或 Gap 不同
- **THEN** SHALL 逐 lane 從自身正式 context 建立接點／cut_region／actual Jack側別及完整工程facts，不 clone 代表 lane verdict，不由 Preview 的縮放座標推斷命中

#### Scenario: Target 或 partner 設定改變

- **WHEN** Editor 開啟後 target 或會同步的 shared partner任一槽position／side變更，確認時 pieces 仍相同
- **THEN** SHALL 拒絕舊 draft 並提示重開，保留目前較新正式 state

#### Scenario: 無關支撐設定改變

- **WHEN** 無關支撐必要位置改變，而 target／partner 設定與其他 baseline 仍一致
- **THEN** SHALL 沿既有 target-scoped 及結果有效性規則重新 staging，不能只因無關設定改變判 stale

#### Scenario: 確認缺少接點的人工排列

- **WHEN** 可解析且改變了 layout 的 draft 缺少必要接點，確認未 stale
- **THEN** SHALL 保存 invalid 與每個必要位置 issue，沿既有 dirty／時間／正式 refresh 流程一次採用

#### Scenario: 開啟與取消不改 verdict

- **WHEN** 使用者開啟 Editor 查看後取消，或確認相同 layout 且設定未變
- **THEN** SHALL 保留 committed verdict、metadata、時間、dirty 及正式畫面，不因必要接點檢查改寫成果

#### Scenario: 只有側別變更也使 draft stale

- **WHEN** Editor開啟後target或同步partner的position不變、side由any改inside
- **THEN** SHALL 拒絕舊draft，不以位置相同或layout相同當成baseline未變

#### Scenario: 人工側別違規可以確認保存 invalid

- **WHEN** 可解析且有實際變更的draft命中必要接點，但該點區域的Jack跨過斷點或在指定側之外，確認未stale
- **THEN** SHALL 依同一evaluator保存invalid及side／slot／region／actual endpoints，不改side或位置、不禁止既有invalid確認保存

#### Scenario: 人工改區按 actual region 評估

- **WHEN** 人工Jack離開原target區，actual region不再等於某斷點region
- **THEN** 該槽side SHALL 變成不適用、必要接點仍驗證；MUST NOT 因target mismatch本身判invalid，其他適用槽與工程規則仍成立
