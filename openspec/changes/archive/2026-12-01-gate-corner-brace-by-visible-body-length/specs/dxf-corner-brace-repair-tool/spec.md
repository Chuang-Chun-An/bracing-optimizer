# dxf-corner-brace-repair-tool Spec Delta

## 閱讀導航

- **必讀**：「前段准入停止必須保留可修補證據」；它定義使用者看到什麼，以及修補後如何重算。
- **條件式閱讀**：涉及`reference_template`時讀主規格的target evidence與primary reference；涉及舊`body_relationship_selection`保存資料時讀replay Requirement。
- **可先跳過**：local template ranking、顯示ID重編與changed-content Relink細節；除非實作碰到對應路徑。

## ADDED Requirements

### Requirement: 前段准入停止必須保留可修補證據

CornerBrace provisional Body因零組finite relationship、多組finite relationships、slenderness、connection extension或visible-length admission失敗而在Terminal／Ownership前停止時，系統 SHALL保留可識別exact source subject及structured stop evidence，讓使用者可從既有CornerBrace修補、Waler工程線修補或source exclusion入口處理。Stop evidence MUST至少包含Body physical identity／selected supports、source handles、finite relationship identities與交點候選、`D`、左右visible union length、threshold、每端extension、verdict及reason；缺少某量測時 MUST明示不可取得，不得猜值。

前段多關係subject MAY在Preview或問題說明列出competing Waler／Strut source identities，但automatic recognition與repair入口 MUST NOT預選winner。對採用本change新admission的subject，系統 MUST NOT只因多組cheap relationship probes建立新的`body_relationship_selection` Apply candidates；使用者須透過合法Waler／source repair改變active facts，或使用本來就獨立合格的`reference_template` route。任何修補、排除、還原或revision改變後 MUST從physical Body admission開始完整重算，舊probe、顯示順序及暫時選取不得重播。

Visible-length不足本身 MUST NOT授權reference-template candidate。該route仍須獨立通過既有exact target direction、positional anchor、compatible automatic primary、finite target relationship及staged validation；若候選採用後重新辨識，current active facts仍 MUST通過新admission及其他正式hard gates。

本change前已保存的`body_relationship_selection` payload MUST維持可讀。Same-fingerprint replay只有在exact target、body／physical supports、保存的target identities及adopted line仍唯一核對，而且current active facts已符合新唯一relationship與visible-length admission時才 SHALL成功；仍有零組／多組relationship、visible-length不足或其他gate失敗時 MUST保留candidate-based state並要求重新處理，不得用保存的manual winner繞過新admission。不得新增persistence schema或自動轉寫舊payload。

#### Scenario: 多組Waler關係列出但不預選
- **WHEN** provisional Body對兩個active Waler identities各有finite relationship
- **THEN** Review SHALL可列出兩組Waler／Strut定位資訊
- **AND** automatic與repair UI MUST不預選、不first-match、不自動Apply

#### Scenario: 修補Waler後完整重算
- **WHEN** 使用者修補或排除其中一個competing Waler，使active facts只剩一組relationship
- **THEN** 系統 SHALL從Body admission重新計算`D`、extension、slenderness、visible lengths、Terminal、Ownership及formal relationship
- **AND** MUST NOT沿用舊probe verdict或Preview candidate order

#### Scenario: Visible-length不足顯示量測
- **WHEN** Body有唯一finite relationship但左右visible union皆未嚴格通過threshold
- **THEN** 修補入口 SHALL顯示`D`、threshold、左右visible length及「可見長度不足」
- **AND** MUST NOT僅因存在此diagnostic建立可Apply候選

#### Scenario: Reference-template仍須獨立合格
- **WHEN** visible-length不足subject另有reference-template hypothesis
- **THEN** 該hypothesis只有在既有target evidence、primary reference、finite endpoints及validation全部合格時才可進入Preview
- **AND** stop evidence MUST NOT取代缺少的direction、anchor或relationship authority

#### Scenario: 舊relationship-selection replay仍有多關係
- **WHEN** same-fingerprint saved payload曾選定一組relationship，但current active facts仍有兩組finite relationships
- **THEN** replay MUST安全拒絕並要求重新處理
- **AND** MUST NOT以保存的winner繞過新唯一關係gate

#### Scenario: 舊payload在current facts唯一時安全重播
- **WHEN** saved exact subject、physical Body、target identities及adopted line仍唯一相符，current active facts只有保存的那一組relationship且通過新admission
- **THEN** 系統 SHALL可依既有atomic replay contract重播
- **AND** 不得修改payload schema或改選另一組relationship

#### Scenario: 修補取消維持原狀
- **WHEN** 使用者只查看stop evidence或取消修補
- **THEN** formal members、unresolved subject、confirmation、revision及dirty state SHALL維持不變
