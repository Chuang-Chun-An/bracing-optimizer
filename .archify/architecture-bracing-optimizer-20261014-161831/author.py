"""Author a repository-backed diagram without changing project source files."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SNAPSHOT = OUT / "source-snapshot"


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd).decode("utf-8").strip()


def ref(path, line, end, label):
    return {"path": path, "line": line, "end_line": end, "label": label}


def node(id, kind, label, sublabel, pos, sources, tag):
    return dict(id=id, type=kind, label=label, sublabel=sublabel, pos=pos,
                size=[230, 90], sources=sources, tag=tag)


nodes = [
    node("desktop", "frontend", "桌面 UI 與預覽", "Tkinter · Matplotlib", [420, 70], [
        ref("main.py", 10331, 10347, "桌面入口（檔案末段）"),
        ref("main.py", 623, 646, "注入協作者"),
        ref("main.py", 9586, 9600, "可見結果預覽")], "Presentation"),
    node("dxf-review", "backend", "DXF 匯入與 Review", "讀圖 · 辨識 · 檢核 · 人工決策", [30, 70], [
        ref("dxf_import/dialog.py", 521, 531, "建立 Importer 與 Workflow"),
        ref("dxf_import/importer.py", 247, 257, "ezdxf 讀取來源"),
        ref("dxf_import/dialog.py", 8282, 8331, "匯入前確認與阻擋")], "dxf_import"),
    node("results", "backend", "結果與材料統計", "ProjectResultModel", [810, 70], [
        ref("bracing_optimizer/application/project_results.py", 91, 100, "結果狀態 owner"),
        ref("main.py", 3503, 3525, "staged adoption 與顯示"),
        ref("main.py", 3892, 3909, "可見材料明細投影")], "Application"),
    node("project", "backend", "Project 資料管理", "ProjectService · ProjectDataModel", [30, 390], [
        ref("bracing_optimizer/application/project_data.py", 238, 259, "輸入資料 owner"),
        ref("bracing_optimizer/application/project_service.py", 281, 345, "Review 轉 Project rows"),
        ref("bracing_optimizer/application/project_service.py", 501, 535, "讀取 JSON 與 hydrate")], "Application"),
    node("solver-flow", "backend", "最佳化流程", "InputBuilder · Optimize use cases", [420, 390], [
        ref("bracing_optimizer/application/solver_input_builder.py", 305, 365, "建立 Support 輸入"),
        ref("bracing_optimizer/application/optimize_support_zone.py", 60, 110, "Support use case"),
        ref("bracing_optimizer/application/optimize_waler_global.py", 214, 225, "全域 Waler 選擇")], "Application"),
    node("exports", "backend", "成果檔案輸出", "Excel（XLSX）· R2018 DXF", [810, 390], [
        ref("bracing_optimizer/infrastructure/excel_result_export.py", 448, 471, "XLSX staging 與替換"),
        ref("bracing_optimizer/infrastructure/dxf_result_export.py", 1740, 1747, "DXF saveas 與替換"),
        ref("bracing_optimizer/infrastructure/dxf_result_export.py", 1837, 1871, "DXF 匯出入口")], "Infrastructure"),
    node("persistence", "database", "Project 保存與 DXF asset", "project.json · source/source.dxf", [30, 710], [
        ref("bracing_optimizer/infrastructure/project_persistence.py", 682, 705, "DxfAssetManager 儲存入口"),
        ref("bracing_optimizer/infrastructure/project_persistence.py", 738, 795, "DXF 複製與 JSON replace"),
        ref("bracing_optimizer/application/project_service.py", 460, 475, "Service 呼叫 persistence")], "本機檔案"),
    node("algorithms", "backend", "最佳化演算法", "Support · Waler · Global Waler", [420, 710], [
        ref("bracing_optimizer/algorithms/support.py", 2710, 2745, "單支 Support 候選"),
        ref("bracing_optimizer/algorithms/wales.py", 1593, 1620, "Waler evolve"),
        ref("bracing_optimizer/algorithms/waler_global.py", 329, 370, "全域 Waler 求解")], "Algorithms"),
    node("domain", "backend", "工程模型與材料政策", "Waler · Strut · 材料分類／比例", [810, 710], [
        ref("bracing_optimizer/domain/project_domain.py", 21, 97, "工程 entity"),
        ref("bracing_optimizer/domain/material_rules.py", 20, 74, "共同材料政策"),
        ref("bracing_optimizer/application/solver_input_builder.py", 14, 24, "Builder 使用 Domain")], "Domain"),
]

# The entry location is derived from the inspected current file, not a guessed line.
main_lines = (ROOT / "main.py").read_text(encoding="utf-8").splitlines()
entry = next(i for i, s in enumerate(main_lines, 1) if s == "def main():")
nodes[0]["sources"][0].update(line=entry, end_line=len(main_lines))

edges = [
    ("open-review", "desktop", "dxf-review", "Review／回傳", "default", [ref("main.py", 7474, 7500, "UI 啟動 DXF Dialog")],
     "UI 呼叫 DXFImportDialog.show；Dialog 回傳 outcome，不直接更新 Project。"),
    ("manage-project", "desktop", "project", "資料操作／採用", "default", [ref("main.py", 3412, 3442, "儲存並採用 outcome"), ref("main.py", 7576, 7599, "採用 Review staged data")],
     "UI 呼叫 ProjectService；完成 DXF Review 後，UI 採用 service 產生的 ProjectDataModel 並清除舊結果。"),
    ("save-project", "project", "persistence", "保存／DXF 檢查", "default", [ref("bracing_optimizer/application/project_service.py", 447, 475, "保存與 inspect")],
     "ProjectService 委派 DxfAssetManager 保存；JSON load 的 read_text 則仍直接位於 ProjectService.load_project。"),
    ("run-solver", "desktop", "solver-flow", "建構輸入／Worker", "emphasis", [ref("main.py", 10201, 10246, "Builder 與 Dialog"), ref("bracing_optimizer/presentation/dialogs/support_solver_dialog.py", 438, 447, "Worker 執行 use case")],
     "Main 呼叫 Builder，再把輸入交给 Solver Dialog；Dialog 的 worker 執行 Optimize use case。Builder 不主動啟動求解。"),
    ("read-input", "solver-flow", "project", "Builder 讀取", "default", [ref("bracing_optimizer/application/solver_input_builder.py", 308, 320, "Support 讀取 Project"), ref("bracing_optimizer/application/solver_input_builder.py", 586, 590, "Waler 讀取 Project")],
     "SolverInputBuilder 讀取 ProjectDataModel，透過 to_domain 建立 typed input，不修改 Project rows。"),
    ("execute-search", "solver-flow", "algorithms", "候選／搜尋／評分", "emphasis", [ref("bracing_optimizer/application/optimize_support_zone.py", 273, 304, "Support 候選"), ref("bracing_optimizer/application/optimize_waler.py", 202, 226, "Waler evolve"), ref("bracing_optimizer/application/optimize_waler_global.py", 214, 225, "Global Waler exact selection")],
     "Optimize use cases 呼叫 Support candidate generation、Waler evolve 與 Global Waler selection；Support Phase 2 呼叫 build_global_solution（optimize_support_zone.py:489–496）。"),
    ("material-policy", "algorithms", "domain", "共用材料政策", "default", [ref("bracing_optimizer/algorithms/support.py", 10, 17, "Support Domain imports"), ref("bracing_optimizer/algorithms/wales.py", 9, 16, "Waler Domain imports")],
     "Algorithms 依賴 Domain 的材料長度、比例政策及 Jack region 正規化；工程合法性與 score 實作仍有一部分位於 Algorithms。"),
    ("typed-input", "solver-flow", "domain", "工程模型／檢核", "default", [ref("bracing_optimizer/application/solver_input_builder.py", 315, 340, "Domain mapping 與 geometry checks")],
     "Builder 透過 ProjectDataModel.to_domain 與 Domain support_adjacency 建立工程幾何檢核。"),
    ("adopt-result", "desktop", "results", "有效回呼／預覽", "default", [ref("bracing_optimizer/presentation/dialogs/support_solver_dialog.py", 489, 519, "STALE／取消／guard 擋採用"), ref("main.py", 10250, 10270, "Support 結果 callback"), ref("main.py", 9586, 9600, "讀取可見結果繪圖")],
     "有效且未 stale 的 completion callback 才採用新結果；UI 讀取 visible results 繪製 overlay 與統計。"),
    ("request-export", "desktop", "exports", "指定路徑／匯出", "default", [ref("main.py", 3930, 3936, "Excel adapter 呼叫"), ref("main.py", 4069, 4081, "DXF adapter 呼叫")],
     "Main 先檢核可見範圍及輸出條件，再呼叫 ExcelResultExporter.export 或 export_results_to_dxf。"),
    ("export-projection", "results", "exports", "UI 交付可見方案", "dashed", [ref("main.py", 3892, 3909, "材料 rows 投影"), ref("main.py", 3930, 3936, "UI 交付 Excel rows"), ref("main.py", 3970, 3977, "UI 建立 DXF plans")],
     "此虛線表示資料傳遞：ProjectResultModel 的材料投影與可見 plans 經 Main 傳入 exporters，不表示 ResultModel 主動呼叫 export。"),
]
connections = [dict(id=i, **{"from": f, "to": t}, label=l, variant=v)
               for i, f, t, l, v, refs, desc in edges]

# Preserve only inspected, cited source files in an independent evidence repository.
extra_files = ["bootstrap.py", "app_dependencies.py", "bracing_optimizer/application/project_mapper.py",
               "dxf_import/review_workflow.py", "dxf_import/models.py",
               "bracing_optimizer/algorithms/solver_search.py", "bracing_optimizer/presentation/main_preview_surface.py"]
paths = sorted(set(extra_files + [s["path"] for n in nodes for s in n["sources"]]
                   + [s["path"] for e in edges for s in e[5]]))
original_head = git("rev-parse", "HEAD")
status = git("-c", "core.quotepath=false", "status", "--short", "--untracked-files=normal")
files = []
for path in paths:
    source = ROOT / path
    target = SNAPSHOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    files.append(dict(path=path, sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
git("init", "--quiet", cwd=SNAPSHOT)
git("add", "--", *paths, cwd=SNAPSHOT)
git("-c", "user.name=Archify Evidence", "-c", "user.email=archify-evidence@localhost",
    "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Freeze inspected working-tree evidence", cwd=SNAPSHOT)
revision = git("rev-parse", "HEAD", cwd=SNAPSHOT)

candidate = {
    "schema_version": 1, "diagram_type": "architecture",
    "meta": {"title": "bracing-optimizer｜目前程式碼的系統架構", "locale": "en",
             "output": OUT.relative_to(ROOT).as_posix() + "/bracing-optimizer.html",
             "quality_profile": "showcase",
             "repository": {"url": "https://github.com/Chuang-Chun-An/bracing-optimizer.git",
                            "revision": revision, "link_mode": "local-only"}},
    "components": nodes, "connections": connections,
    "cards": [
        {"dot": "cyan", "title": "閱讀方式與分析範圍", "items": [
            "9 個核心元件；實線為跨元件呼叫／讀取，虛線為明確標示的 UI 中介資料傳遞。所有箭頭的來源見下方依據卡。",
            "Main UI 合併 Tkinter shell、Solver Dialog 與 Matplotlib preview；DXF 匯入合併該垂直子系統的 Dialog、Workflow、Importer、recognition、validation。",
            "ProjectService 協調 lifecycle；ProjectDataModel 擁有正式輸入資料；ProjectResultModel 擁有結果。它們不是同一個 state owner。",
            "目前 Main／Dialog 仍承擔 workflow 採用與顯示；圖為實際程式碼概覽，不把理想分層當成現況。",
            "標題、元件與說明為繁體中文；Archify 固定工具列使用英文。"]},
        {"dot": "amber", "title": "版本與證據邊界", "items": [
            "依 2026-10-14 目前 working tree 分析；原 repository HEAD：" + original_head,
            "工作目錄已有未提交變更。source-snapshot 是僅複製已檢視檔案的獨立證據快照；圖內 revision 是快照 commit，並非 GitHub 已發布版本。",
            "快照 revision：" + revision,
            "每個元件附來源行號；每條關聯的精確檔案、行號與說明亦保存於 evidence.json。snapshot-manifest.json 保存 SHA-256 與原始 dirty paths。",
            "已驗證靜態呼叫與檔案 I/O。未啟動工程 GUI 或 Solver，實際 DXF recognition 品質、外部 CAD 可用性及特定專案結果不在本次驗證範圍。"]},
        {"dot": "emerald", "title": "輸入與求解｜關聯的程式碼依據", "items": [
            e[0] + "｜" + e[6] + " 依據：" + "；".join(s["path"] + ":" + str(s["line"]) + "–" + str(s["end_line"]) for s in e[5])
            for e in edges[:8]]},
        {"dot": "violet", "title": "結果與輸出｜關聯的程式碼依據", "items": [
            e[0] + "｜" + e[6] + " 依據：" + "；".join(s["path"] + ":" + str(s["line"]) + "–" + str(s["end_line"]) for s in e[5])
            for e in edges[8:]]},
        {"dot": "slate", "title": "高層次摘要保留的細節", "items": [
            "DXF 完成 gate：result.can_import 且 coordinate_valid；pending exclusion 會阻擋，warnings 或未確認構件需使用者再確認（dxf_import/dialog.py:8282–8331）。",
            "ProjectService.load_project 直接 read_text／json.loads；save 委派 DxfAssetManager，並非所有檔案存取都經同一 Repository interface（project_service.py:447–475、501–535）。",
            "Solver result 透過 Dialog completion 與 Main callback 採用；不是 Algorithms 直接寫入 ProjectResultModel（support_solver_dialog.py:489–519；main.py:10250–10270）。",
            "PNG／JPEG 由 Main 建立 export preview surface 並呼叫 figure.savefig，屬 UI 預覽輸出；Excel 與 DXF 使用 Infrastructure adapters（main.py:6356–6404）。",
            "bootstrap.build_dependencies 注入實體與 optimizer factories；預設庫存由 JsonInventoryRepository 載入（bootstrap.py:69–109；main.py:3401–3405）。"]},
    ]
}
manifest = dict(original_repository=str(ROOT), original_head=original_head,
                captured_at="2026-10-14T16:18:31+08:00", snapshot_revision=revision,
                working_tree_status=status.splitlines(), files=files,
                note="Subset evidence snapshot of inspected current working-tree bytes; not original HEAD.")
evidence = dict(components=nodes, relationships=[dict(id=e[0], source=e[1], target=e[2],
                                                     label=e[3], meaning=e[6], sources=e[5]) for e in edges])
for name, data in [("candidate.json", candidate), ("snapshot-manifest.json", manifest), ("evidence.json", evidence)]:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(dict(folder=str(OUT), components=len(nodes), relationships=len(edges),
                      snapshot_revision=revision, source_files=len(paths)), ensure_ascii=False))
