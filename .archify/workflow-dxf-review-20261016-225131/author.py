"""Create an evidence-backed workflow artifact; project sources are read only."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SNAPSHOT = OUT / "source-snapshot"


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd).decode("utf-8").strip()


def s(path, first, last, label):
    return dict(path=path, line=first, end_line=last, label=label)


MAIN = "main.py"
DLG = "dxf_import/dialog.py"
WF = "dxf_import/review_workflow.py"
SERVICE = "bracing_optimizer/application/project_service.py"


def n(id, lane, col, type, label, sublabel, sources, tag=None, y=0):
    result = dict(id=id, lane=lane, col=col, type=type, label=label,
                  sublabel=sublabel, sources=sources, width=180, height=70)
    if tag:
        result["tag"] = tag
    if y:
        result["yOffset"] = y
    return result


nodes = [
    n("entry", "intake", 0, "frontend", "啟動 DXF 匯入", "依目前 workflow 分流", [s(MAIN, 7440, 7450, "NONE／REVIEW／COMPLETED")]),
    n("read", "intake", 1, "backend", "選檔並讀取 DXF", "ezdxf · source fingerprint", [s(MAIN, 7451, 7472, "選檔與失敗處理"), s("dxf_import/importer.py", 247, 257, "讀圖與計算 fingerprint")]),
    n("settings", "intake", 2, "frontend", "設定圖層用途", "Waler／Strut 等角色", [s(DLG, 1039, 1061, "圖層設定後啟動辨識")]),
    n("stop", "intake", 3, "external", "返回主畫面", "保留既有工程資料", [s(MAIN, 7440, 7472, "COMPLETED／取消／讀取失敗"), s(MAIN, 7518, 7528, "來源驗證失敗不採用")]),
    n("recognize", "review", 2, "backend", "辨識與衍生檢核", "WCS geometry · 安全 replay", [s(WF, 538, 575, "Importer convert 與決策 replay"), s(WF, 635, 666, "安裝 result 或回報失敗"), s(WF, 426, 469, "座標投影與 ReviewItems")]),
    n("review", "review", 3, "frontend", "人工 Review", "修正／確認／設定座標", [s(DLG, 2501, 2523, "座標設定"), s(DLG, 4566, 4626, "來源排除 staging 與確認"), s(WF, 1891, 1902, "檢核狀態")], "Project 尚未套用"),
    n("gate", "review", 4, "security", "完成匯入檢核", "無待排除／無阻擋／座標有效", [s(DLG, 8325, 8374, "完成 gate 與必要確認"), s("dxf_import/models.py", 1198, 1200, "error／critical 阻擋")], "有草稿或提醒時再確認"),
    n("record", "apply", 4, "backend", "驗證來源並記住 Review", "serialized state · world cache", [s(MAIN, 7518, 7563, "fingerprint 驗證與 outcome 分流")], "先成為 REVIEW", -100),
    n("apply", "apply", 4, "backend", "準備並採用 Project", "初始 Zoning · replace／append", [s(SERVICE, 281, 349, "staged ProjectDataModel"), s(MAIN, 7565, 7608, "採用、清理 cache 與回復")], "stage → adopt → refresh", 0),
    n("done", "apply", 4, "backend", "匯入完成", "清舊結果／cache · 標記 dirty", [s(MAIN, 7586, 7611, "成功後切換 COMPLETED"), s(SERVICE, 341, 349, "清空結果與 cache 指令")], "COMPLETED", 100),
    n("rollback", "apply", 3, "security", "套用失敗或回復", "工程資料／結果／cache 保留", [s(MAIN, 7576, 7608, "staging 與採用例外的邊界")], "仍保留 REVIEW", 100),
    n("pause", "resume", 0, "messagebus", "暫停並返回 Main", "序列化 · 驗證來源 · dirty", [s(DLG, 8376, 8413, "暫停、關閉與待排除 gate"), s(MAIN, 7518, 7559, "記住 Review 與 cache")], "無待排除才可暫停", -45),
    n("resume", "resume", 1, "security", "繼續並檢查來源", "檔案存在且 fingerprint 相符？", [s(MAIN, 7622, 7647, "檢查 managed／saved source"), s(MAIN, 7649, 7698, "繼續或 Source Recovery")], "REVIEW", -45),
    n("recovery", "resume", 2, "security", "選擇來源並恢復", "Exact／compatible recovery", [s(MAIN, 3283, 3368, "Exact 直接／compatible 先確認"), s(SERVICE, 626, 719, "隔離候選驗證"), s(SERVICE, 827, 874, "提交前重新驗證")], "不同內容須相容且同意", -45),
    n("restore", "resume", 3, "backend", "恢復 Review 畫面", "有效快取；否則重辨識＋replay", [s(MAIN, 7658, 7683, "fingerprint／layers cache gate"), s(DLG, 2392, 2414, "恢復快取與座標"), s(WF, 635, 666, "無快取時重新辨識")], "重新檢查待處理項目", -45),
    n("keep-paused", "resume", 2, "external", "保留原暫停狀態", "取消／拒絕／驗證失敗", [s(MAIN, 3294, 3343, "取消／失敗／拒絕不採用"), s(MAIN, 3354, 3368, "提交無效可重試")], "Project 與結果不變", 60),
]

edges = []
evidence = []


def e(id, source, target, label, refs, meaning, role="main", variant="default"):
    edges.append(dict(id=id, **{"from": source, "to": target}, label=label, role=role, variant=variant))
    evidence.append(dict(id=id, source=source, target=target, label=label, meaning=meaning, sources=refs))


e("new-import", "entry", "read", "NONE", [s(MAIN, 7440, 7464, "新匯入選檔")], "NONE 才選取來源並建立新的 Dialog。")
e("already-complete", "entry", "stop", "COMPLETED", [s(MAIN, 7444, 7450, "已完成不重開")], "已完成時提示使用者在主畫面修改，不重新進入 Review。", "branch")
e("source-ready", "read", "settings", "讀取成功", [s(DLG, 521, 531, "建立 Importer／Workflow")], "建立 DXFImporter 與 DXFReviewWorkflow，再由 Dialog 設定圖層角色。")
e("read-abort", "read", "stop", "取消／讀取失敗", [s(MAIN, 7456, 7472, "退出新匯入")], "選檔取消或 DXF 讀取錯誤，不套用 Project。", "error", "security")
e("recognition", "settings", "recognize", "套用圖層", [s(DLG, 1039, 1061, "commit layers"), s(DLG, 2450, 2468, "呼叫 recognize")], "圖層設定改變或尚無結果時進行辨識；相同設定且已有結果時可不重跑。")
e("present-review", "recognize", "review", "結果／診斷", [s(DLG, 2450, 2468, "顯示結果與錯誤"), s(WF, 426, 469, "投影與 ReviewItems")], "辨識成功顯示工程模型與問題；普通辨識失敗會清 world_result 並停用匯入，仍留在 Dialog 供調整。")
e("change-layers", "review", "settings", "改圖層重辨識", [s(DLG, 1039, 1061, "重套圖層"), s(WF, 635, 666, "安全 replay")], "改圖層後重新辨識並依目前來源安全 replay 人工決策。", "return", "dashed")
e("request-complete", "review", "gate", "點完成匯入", [s(DLG, 8325, 8374, "完成操作")], "取代／附加模式在 Review 設定；點完成才檢查 gate 與條件式確認。", variant="emphasis")
e("not-ready", "gate", "review", "未通過／不同意", [s(DLG, 8328, 8369, "阻擋與確認拒絕")], "有待排除來源、error／critical、座標未完成時不得匯入；若拒絕草稿／警告／未確認構件提示，也返回 Review。", "return", "security")
e("complete-outcome", "gate", "record", "檢核及必要確認通過", [s(DLG, 8335, 8374, "產出 complete"), s(MAIN, 7547, 7563, "Main 先 remember")], "有未套用端點修正須確認捨棄；有 warning 或未確認構件須再次確認。無此情況不額外詢問。", variant="emphasis")
e("fingerprint-rejected", "record", "stop", "來源驗證失敗", [s(MAIN, 7522, 7528, "fingerprint guard"), s(MAIN, 7465, 7472, "回報匯入錯誤")], "serialized state fingerprint 不符合來源時，不記住新狀態也不套用工程資料。", "error", "security")
e("apply-project", "record", "apply", "complete", [s(MAIN, 7553, 7563, "complete 分流"), s(SERVICE, 297, 349, "Project staging")], "Main 先記住 Review，再請 ProjectService 建立 initial Zoning、Project rows 及 staged state，最後由 Main 採用。")
e("commit-success", "apply", "done", "採用與畫面更新成功", [s(MAIN, 7586, 7611, "採用成功")], "替換輸入、清空舊 Solver 結果與快取，刷新畫面並標記 dirty；之後切為 COMPLETED、清 live Review cache。", variant="emphasis")
e("apply-failed", "apply", "rollback", "staging／採用例外", [s(MAIN, 7576, 7608, "失敗邊界")], "staging 失敗尚未改 Project；try 區塊採用例外時恢復先前 Project、results 與 caches，不轉為 COMPLETED。", "error", "security")
e("retry-after-apply", "rollback", "resume", "稍後繼續", [s(MAIN, 7547, 7563, "完成前先保留 Review"), s(MAIN, 7649, 7683, "由 REVIEW 繼續")], "原 Review 已記住，可回主畫面後從繼續匯入重新檢查與採用。", "return", "dashed")
e("pause-review", "review", "pause", "無待排除時暫停／關閉", [s(DLG, 8376, 8413, "Pause／close 行為")], "一般 Main 開啟的 Dialog allow_pause=True；關閉視窗若仍有待排除來源，須先同意捨棄才轉 pause。Pause 按鈕則要求先自行套用或捨棄。", "branch", "dashed")
e("continue-paused", "pause", "resume", "點繼續匯入", [s(MAIN, 7544, 7559, "paused REVIEW"), s(MAIN, 7649, 7658, "繼續 Review")], "暫停只保存 Review 與 same-session cache 並標記 dirty，不修改 Project rows 或 Solver results。", "branch")
e("existing-review", "entry", "resume", "REVIEW", [s(MAIN, 7440, 7443, "既有 REVIEW")], "目前為 REVIEW 時直接走繼續匯入流程。", "branch")
e("restore-source", "resume", "restore", "可用且相符", [s(MAIN, 7622, 7683, "來源與快取檢查")], "先驗證來源，再檢查同 session cache 的 fingerprint 與 layer_classification。", "branch")
e("restore-live", "restore", "review", "快取或重辨識後恢復", [s(DLG, 2404, 2414, "快取還原"), s(WF, 635, 666, "重辨識 replay")], "有效 cache 直接還原投影；否則重辨識並安全 replay，開啟 Review 供使用者繼續處理。", "return", "dashed")
e("need-recovery", "resume", "recovery", "來源不可用且選重試", [s(MAIN, 7684, 7698, "來源恢復入口")], "來源不存在、不同內容或其他 resume 失敗會提供重試選擇候選來源。", "branch", "security")
e("resume-cancel", "resume", "keep-paused", "取消恢復", [s(MAIN, 7684, 7698, "保留 paused")], "使用者取消 retry prompt 時保留目前 paused Review。", "branch", "dashed")
e("recovery-ok", "recovery", "resume", "驗證並採用成功", [s(MAIN, 3325, 3399, "確認／commit／繼續")], "Exact Match 不另行確認；不同內容先隔離辨識與 compatibility 檢查，使用者接受摘要後再 revalidate／commit，接回 resume。", "return", "emphasis")
e("recovery-not-applied", "recovery", "keep-paused", "取消／拒絕／失敗", [s(MAIN, 3294, 3343, "不採用分支"), s(MAIN, 3354, 3368, "失效 plan")], "拒絕或不成功不採用候選；驗證失敗也可重選候選，不會把候選部分資料寫入 Project。", "error", "security")

paths = sorted({r["path"] for node in nodes for r in node["sources"]}
               | {r["path"] for edge in evidence for r in edge["sources"]})
files = []
for path in paths:
    source, target = ROOT / path, SNAPSHOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    files.append(dict(path=path, sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
git("init", "--quiet", cwd=SNAPSHOT)
git("config", "core.autocrlf", "false", cwd=SNAPSHOT)
git("add", "--", *paths, cwd=SNAPSHOT)
git("-c", "user.name=Archify Evidence", "-c", "user.email=archify-evidence@localhost",
    "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Freeze DXF workflow working-tree evidence", cwd=SNAPSHOT)
origin = git("remote", "get-url", "origin")
from urllib.parse import urlsplit, urlunsplit
u = urlsplit(origin)
if u.scheme in ("http", "https"):
    origin = urlunsplit((u.scheme, u.netloc.rsplit("@", 1)[-1], u.path, u.query, u.fragment))
git("remote", "add", "origin", origin, cwd=SNAPSHOT)
revision = git("rev-parse", "HEAD", cwd=SNAPSHOT)

candidate = {
    "schema_version": 2, "diagram_type": "workflow",
    "meta": dict(title="DXF 匯入與 Review｜目前程式碼工作流程", locale="en",
                 output=OUT.relative_to(ROOT).as_posix() + "/dxf-review.html", quality_profile="showcase",
                 repository=dict(url=origin, revision=revision, link_mode="local-only")),
    "lanes": [dict(id="intake", label="Main／Dialog｜匯入入口與圖層設定"),
              dict(id="review", label="DXFImportDialog／DXFReviewWorkflow｜辨識、人工決策與完成檢核"),
              dict(id="apply", label="Main／ProjectService｜先記住 Review，再準備並採用工程資料"),
              dict(id="resume", label="Main｜暫停、繼續與來源恢復", variant="exception")],
    "mainPath": ["entry", "read", "settings", "recognize", "review", "gate", "record", "apply", "done"],
    "nodes": nodes, "edges": edges,
    "semanticChecks": dict(allowedRoots=["entry"], allowedTerminals=["done", "stop", "keep-paused"],
                           requiredPaths=[dict(**{"from": "entry", "to": "done"}), dict(**{"from": "pause", "to": "review"})]),
    "cards": [
        dict(dot="cyan", title="先讀主線，再看暫停與回復支線", items=[
            "主線：NONE → 選檔 → 圖層設定 → 辨識與 Review → 完成檢核 → 驗證並記住 Review → staged Project 採用 → COMPLETED。",
            "一般 Main 開啟的 Review 關閉視窗會暫停；COMPLETED 不會重開 Review。匯入流程只建立工程資料，不會自動執行 Solver。",
            "節點 SRC 可檢視程式碼來源；下方關聯依據與 evidence.json 保存每個分支的確切行號。固定 Viewer 控制項使用英文，流程內容為繁體中文。"]),
        dict(dot="amber", title="完成 gate 的精確意思", items=[
            "無待排除來源、result 存在、沒有 error／critical、coordinate_valid=True 才能完成。Warning 與未人工確認構件不一定阻擋，但須使用者同意提示。",
            "若選取構件的待套用端點不同於正式端點，先詢問是否捨棄本次端點草稿；不同意就留在 Review。這個草稿 gate 不代表所有工具草稿都採相同處理。",
            "依據：dxf_import/dialog.py:8325–8374；dxf_import/models.py:1198–1200。"]),
        dict(dot="emerald", title="人工操作與來源排除", items=[
            "Review 中可調整座標、材料、工程端點、構件關聯或確認狀態；正式資料由 Workflow 擁有，Dialog 保存選取、顯示與待套用草稿。",
            "來源排除先逐筆標記；執行重新辨識並套用時建立完整 staged result，顯示影響摘要，使用者確認後才提交。失敗或拒絕不替換目前正式 Review。",
            "無待排除才可執行一般辨識、完成與 Pause；關閉視窗可以先明確捨棄待排除草稿再暫停。",
            "依據：dxf_import/dialog.py:4566–4626、8376–8413；dxf_import/review_workflow.py:635–636、1498–1506。"]),
        dict(dot="violet", title="暫停、快取與 Source Recovery", items=[
            "Pause 會序列化 Review state、驗證 source fingerprint、保存 same-session world_result，標記 Project dirty；這不是自動把 Project 寫入磁碟。Review 可隨後由 Project Save 保存。",
            "Resume：來源存在且內容相符 → fingerprint／layers 相符的 cache 直接恢復；無有效 cache 則重新辨識，再安全 replay 保存的人工決策。",
            "來源恢復：Exact SHA-256 只換來源參照、不再確認；不同內容先隔離辨識與安全重綁，顯示 preserved／requires_review／disabled 摘要，使用者接受後才 revalidate／commit。失敗仍可重試。",
            "依據：main.py:7518–7559、7622–7698、3283–3399；project_service.py:626–719、827–874。"]),
        dict(dot="rose", title="Project 採用與失敗邊界", items=[
            "Main 對 complete 與 pause outcome 都先 remember；complete 才呼叫 stage_dxf_review_apply。完成 Dialog 本身不等於已更新正式 Project。",
            "ProjectService 在完成後才建立 initial Zoning suggestion，依 replace／append 映射 rows，保留 inventory／material_specs，回傳新的 ProjectDataModel 與空結果模型。",
            "Main 採用並刷新成功後才切到 COMPLETED。Staging 失敗不改 Project；採用 try 區塊例外會恢復 Project／results／solver memory／support cache。先前已記住的 Review 保留供重試。",
            "依據：main.py:7547–7611；bracing_optimizer/application/project_service.py:281–349。"]),
        dict(dot="slate", title="版本與驗證範圍", items=[
            "依 2026-10-16 的目前 working tree 分析；原 repository HEAD：" + git("rev-parse", "HEAD"),
            "工作目錄已有未提交內容，因此建立僅含已檢視來源的獨立 source-snapshot，並以 local-only 證據驗證；圖內 revision 是快照 commit，並非 GitHub 已發布版本。",
            "來源快照 revision：" + revision,
            "snapshot-manifest.json 保存來源檔 SHA-256 與原工作目錄狀態；evidence.json 保存每條關聯的程式碼依據。",
            "本次是靜態程式碼流程分析及 HTML 產物驗證，未實際操作 Tkinter／工程 DXF，也未驗證個別圖檔的辨識品質。"]),
    ] + [dict(dot="slate", title="分支依據｜" + title, items=[
        x["id"] + "｜" + x["meaning"] + " 依據：" + "；".join(
            a["path"] + ":" + str(a["line"]) + "–" + str(a["end_line"]) for a in x["sources"])
        for x in evidence[first:last]]) for title, first, last in [("入口與 Review", 0, 10), ("採用與回復", 10, 18), ("暫停與恢復", 18, 24)]]
}
manifest = dict(captured_at=datetime.now().astimezone().isoformat(), original_head=git("rev-parse", "HEAD"),
                repository_url=origin, snapshot_revision=revision, files=files,
                working_tree_status=git("-c", "core.quotepath=false", "status", "--short", "--untracked-files=no").splitlines())
for name, data in [("candidate.json", candidate), ("evidence.json", dict(nodes=nodes, relationships=evidence)),
                   ("snapshot-manifest.json", manifest)]:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(dict(folder=str(OUT), nodes=len(nodes), edges=len(edges), snapshot_revision=revision), ensure_ascii=False))
