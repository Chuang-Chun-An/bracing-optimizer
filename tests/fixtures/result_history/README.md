# Schema 4 結果歷史適配輸入

這兩份檔案於移除舊成果路徑前，以 production serializer 產生並通過
`ProjectSerializer.validate_for_load`。後續測試直接讀取，不再由修改後的
設定交易重建舊資料。

- `schema4_material_issues.json`：`SupportDesignMaterialChangesTests.setUp/change("乙")`
  加 `SupportDesignRoundtripTests.payload`。兩個獨立候選、六個實體方案，包含
  hidden、manual 來源、`invalid_steel_length` 與原求解時間。
- `schema4_shared_split.json`：`SupportDesignRegroupingTests.setUp/shared/prepare`
  加同一 payload builder。四個容器、六個實體方案、兩個獨立 retained set；
  每組的 shared lanes 分處不同分區。

兩份均含原值 `support_design_settings` v1。UUID 與保存時間是產生當時的值，
測試不得重新產生、重編或因新程式輸出不同而更新這些 fixture。
