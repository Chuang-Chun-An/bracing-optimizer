"""Planning-only delta authoring; never writes main specs or implementation.

閱讀導航：P0 現在必讀 proposal／design D1–D6；P1 實作前閱讀 generated
delta specs；P2 需要時再讀 planning-evidence。此檔只供重現規劃文件產生。
"""
from pathlib import Path
import re

CHANGE = Path(__file__).resolve().parents[1]
ROOT = CHANGE.parents[2]
assert 'Modified Capabilities' in (CHANGE/'proposal.md').read_text(encoding='utf-8')


def load(cap):
    text = (ROOT/'openspec/specs'/cap/'spec.md').read_text(encoding='utf-8')
    return {b.splitlines()[0][len('### Requirement: '):]: b.strip()
            for b in re.split(r'(?=^### Requirement: )', text, flags=re.M)
            if b.startswith('### Requirement: ')}


def pick(src, prefix):
    keys = [k for k in src if k.startswith(prefix)]
    assert len(keys) == 1, (prefix, keys)
    return keys[0], src[keys[0]]


def replace(text, old, new):
    assert old in text, old
    return text.replace(old, new)


def scenario(name, when, then):
    return f'\n\n#### Scenario: {name}\n- **WHEN** {when}\n- **THEN** {then}'


def emit(cap, mods, added='', renames=()):
    text = f'''# {cap} Delta

## 閱讀導航

- **P0 現在必讀**：本頁修改的 scope／有限支持規則及新增 scenarios；候選誤差尚非正式常數，任何正 gap 仍禁止。
- **P1 實作前閱讀**：[design.md](../../design.md) D1–D6 與 [tasks.md](../../tasks.md) Stages A–E；本頁全部 Requirements 及原主規格未修改的相關 consumer 契約。
- **P2 需要時再讀**：[planning-evidence.md](../../planning-evidence.md)；未涉及的 Solver／UI 規格與 archived 量測可先跳過。

'''
    if renames:
        text += '## RENAMED Requirements\n\n'
        for old, new in renames:
            text += f'- FROM: `### Requirement: {old}`\n- TO: `### Requirement: {new}`\n\n'
    text += '## MODIFIED Requirements\n\n' + '\n\n'.join(mods) + '\n'
    if added:
        text += '\n## ADDED Requirements\n\n' + added.strip() + '\n'
    path = CHANGE/'specs'/cap/'spec.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    print(cap, len(mods), 'modified', len(re.findall(r'^#### Scenario:', text, re.M)), 'scenarios')


POLICY = '''系統 SHALL僅對同root、role、usage、elevation scope及owner/status、authority boundary、activity／excluded狀態、operation context均已證明相同的來源使用近似完整覆蓋例外；完整visibility、leaf lineage與transform仍須證明。候選誤差暫為 `ε=1 × 10⁻¹⁰ mm`，在五值全檔正負及consumer驗收前 MUST NOT視為正式常數。不同style／linetype名稱不能單獨授權或禁止此規則，未知或矛盾style不能吸收；不新增輔助線角色。

每條較短有限支持兩端到既有較長代表有限線段的最短距離 SHALL均 `<=ε`，方向相同或反向且線性方向漂移 SHALL `<=ε`；向量d/e的漂移平方定義為 `cross(d,e)²/min(d·d,e·e)`。較短線完整有限區間 SHALL被代表覆蓋，僅容許 `<=ε` 的端部偏差（等號包含），超過ε的未覆蓋尾端 SHALL拒絕。兩線沿代表方向的有限投影閉區間間任何正gap MUST拒絕，包括小於或等於ε、1 ULP及subnormal的gap，不能補線。近似partial overlap而有超ε尾端、端點只接近卻不共線、真正不同offset的獨立工程支持 SHALL保留。

每個member SHALL直接對同一最終既有完整representative通過全部條件，不得以A近B、B近C的傳遞鏈宣告A近C。代表 SHALL由既有maximal exact continuous supports按精確長度及無向geometry total order deterministic決定，不使用handle、entity order、first-match或linetype優先順序；不平均、snap、延長或合成新線。相同計算幾何保留全部來源而不選代表handle winner。計算映射不擴張任何fragment原有限authority，不能將shared representative ID視為原線相接或直接等價。

原binary64 endpoints及各finite coverage SHALL保留；MUST NOT以rounding、quantization、一般approximate collinearity、SOURCE_PRECISION_MM、50mm seam或像素授權合併。這是DXF recognition product policy，非Solver tolerance。若候選誤差內存在無法安全區分的真正獨立工程線，SHALL停止該root採用與誤差定稿並回review，不自行改數值迎合結果。'''

cap = 'dxf-corner-brace-visible-finite-support'
src = load(cap)
mods = []
k, b = pick(src, 'R1 ')
b = replace(b, '已解析visible style/visibility及人工authority boundary內正規化。', '已解析visible style/visibility及人工authority boundary內正規化；僅對本能力R2完整直接代表證明吸收的resolved style重畫差異允許狹義例外，其他root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage證據仍須完整一致。')
b = replace(b, '或無足夠scope資料\n- **THEN**', '且不符合R2狹義例外，或無足夠scope資料\n- **THEN**')
b += scenario('有一對近線不代表全root安全', '某root有合格近似pair，但剩餘來源仍有其他scope差異或proof缺項', 'SHALL保存逐來源證據並整root legacy，MUST NOT以單pair替代整root proof')
mods.append(b)
k, b = pick(src, 'R2 ')
new = 'R2 有限支持只允許exact聯集或嚴格近似完整覆蓋'
b = replace(b, k, new)
start = b.index('系統 SHALL')
end = b.index('\n\nVisible branch')
b = b[:start] + '系統 SHALL保留以原binary64精確幾何辨識exact duplicate／reverse／covered／partial overlap／exact adjacent閉區間union的既有行為，不跨任何正gap。新增近似例外僅依下列完整契約：\n\n' + POLICY + b[end:]
b = replace(b, '兩線僅在正式數值精度內接近而非exact共線／相接', '兩線僅在一般數值精度內接近，且沒有通過本R2完整直接代表證明')
b += scenario('候選誤差的下方等號上方', '有限距離、方向漂移及尾端偏差分別在ε下方、等號或上方', '只有全部量<=ε且其餘條件成立者可通過；任何一量>ε SHALL拒絕，不得四捨五入通過')
b += scenario('容許誤差內端部偏差而禁止任何正gap', '較短線與代表全長近似覆蓋，尾端偏差<=ε且沒有正gap，或另一測例存在極小正gap', '前者 SHALL可投影一份支持並保留原尾端及coverage；後者 MUST拒絕跨gap合併，不增加任何來源authority')
b += scenario('正反向signed zero與nested WCS', '線段反向、含signed zero／1 ULP差異或來自nested Block transform後WCS', 'SHALL依同一有限幾何邊界處理並保存原bits／方向／順序／lineage；1 ULP不自動保證通過')
b += scenario('近似鏈不能傳遞', 'A對B、B對C合格但A對最終C不合格', 'MUST NOT用連通閉包合併三者，每member SHALL直接重驗最終代表；所有輸入排列的計算分組 SHALL一致')
b += scenario('既有carrier不抹除子來源間gap', 'A、B各自直接被原本已存在完整C覆蓋，但A/B間存在正gap', 'SHALL可分別映射既有C，不新增C；MUST保留原gap／coverage／junction限制，不宣稱A/B直接等價或延長其authority')
b += scenario('真獨立工程線在誤差內', '全檔負例發現ε內會合併真獨立offset或不同工程用途支持且無法安全區分', 'SHALL停止採用及數值定稿並回review，不自行調大或縮小ε迎合Y05')
mods.append(b)
rename = (k, new)
k, b = pick(src, 'R3 ')
b = replace(b, '同scope maximal exact continuous support長度', '同scope maximal continuous physical support（exact union或R2已證明之既有代表）長度')
mods.append(b)
k, b = pick(src, 'R5 ')
b += '''

近似projection SHALL提供 `physical support → direct equivalence group → raw fragment及原有限coverage` 的可稽核mapping，保存linetype、layer、原binary64及完整Block lineage。Raw authority MUST NOT被代表coverage取代。只提供一份計算支持，MUST NOT因重畫增加direction seed、RailTrack票數、track pair、width／offset權重、raw body、terminal／contour／ownership票數或正式diagnostic。全部consumer仍須依R9保全來源。'''
b += scenario('計算去重而來源全保留', '不同或相同linetype的來源通過R2完整scope及幾何證明', 'SHALL以一致規則只計一次工程支持，全部原來源及coverage可查回，不縮減既有serializer正式來源資料或只留代表handle')
mods.append(b)
k, b = pick(src, 'R8 ')
b += '''

本次誤差定稿前 SHALL全檔比較 `1e-11、5e-11、1e-10、5e-10、1e-9 mm`，逐值列所有matching raw pairs、direct representative edges／groups、indirect-only shared-representative pairs、roots／roles／工程用途、body／terminal／ownership／formal／diagnostic差異及誤合併負例。選能涵蓋目標且不合併任何已知獨立工程支持的最小值；152已知pairs命中不是充分條件，其他pairs與原67canonical roots亦須驗。

Correctness及人工安全全部通過後，Y05第三層 SHALL至少6組fresh-process paired full-recognition runs，ABBA／BAAB交替，每組A/B各兩次並以組內median配對，保留至少24筆全部raw samples／設定／input hashes，不刪outlier。Timer SHALL含normalization／proof／provenance／core及完整downstream，排除DXF read、Tk/Canvas、observer、JSON/gzip。全體before/after median改善 SHALL至少10秒或10%，且至少4/6組after較快；不增加fallback比例換速度，不混入seed reuse或persistent cache。Correctness過而性能未達 SHALL停止review，不自行加其他優化補KPI。'''
b += scenario('五值全檔而非只驗152對', '152對全命中，但額外pairs／間接group membership或consumer差異尚未完整審核', 'MUST NOT定稿production數值或預先核准76roots，SHALL保留未通過roots原route並列缺項')
b += scenario('性能門檻失敗', 'correctness過而正常paired benchmark未同時達成median門檻與至少4/6組較快', 'SHALL停止review並保留全部樣本，不刪outlier、改golden或加入seed reuse／cache補KPI')
mods.append(b)
added = '''### Requirement: R9 近似重畫差異必須逐工程subject證明且保全consumers

系統 SHALL允許R2已證明重畫等價造成重複seed、RailTracks／pairs、raw bodies、terminal／ownership候選、unresolved／duplicate診斷減少，但每個消失subject SHALL有唯一保留engineering counterpart。SHALL保存原selected supports／body physical subject／direct pairs、width／midline、terminal full carrier及cut、ownership及全部反證、relationship、diagnostics全文／owner／handles／ordering、原source handles及coverage與逐項工程理由。多個重複表示可對應同一保留body，不得有多個可能counterpart。沒有alias來源的獨立候選、真正多端板／多宿主／ownership反證 MUST NOT消失；正式CornerBrace／relationship改變 SHALL有本政策核准的逐筆工程原因。

14筆既知差異 SHALL逐筆審查18B0×6、1941×6、19D3×2；研究支持對應不等於接受消失。若無唯一完整counterpart、依賴獨立支持或會失真反證，SHALL立即停止該root，不改expected接受。178D／18AF／19D4原31／15／25 raw competing bodies的真競爭語意 SHALL逐筆保留。

工程線／點選項、source catalogue、terminal carrier／outside continuation、contour／outline participation、ownership components及manual／elevation targets SHALL可追回原raw finite coverage。僅ordinal ID變更不是遺失證明，body總數相同亦非等價證明；移除選項 SHALL有唯一語意counterpart，roles／usage／valid_for／source／entity types不得誤失。Diagnostic ordering僅能因核准subject消失重排；不得無證據搬source／diagnostic owner、事後按code刪訊息或改terminal／ownership winner。

Legacy→tolerant人工target SHALL僅在同root／authority、當次真實raw／leaf trace、已證明physical支持／body角色及明確relationship唯一且原fingerprint有效時，沿既有consumer規則續接。MUST NOT單憑ε內geometry猜配、把protected／pending／excluded變auto-only或由saved geometry發明trace。Repair、pending/excluded/restore、elevation、confirmation、cached/disk Resume、changed-content recovery、failure atomicity及serializer SHALL全驗；無唯一證明保留原record／value／owner/status並要求review。Runtime witnesses只屬當次operation，不加schema／persistent alias／cache，不縮減既有正式來源資料。
'''
added += scenario('重複候選有完整唯一counterpart', '兩個body僅由R2支持重畫，各自工程角色及反證唯一對應同一保留body', 'SHALL允許重複body及其重複diagnostic消失，保存全部raw來源與完整counterpart理由')
added += scenario('候選或反證無counterpart', '14筆任一候選沒有完整唯一保留body，或其他消失subject有獨立支持／multi-host／ownership反證', 'SHALL停止該root採用並保留legacy證據，不能以width／midline／總數相同接受消失')
added += scenario('helper保存raw仍不足', 'normalizer有全部raw但terminal carrier／catalogue／ownership／人工consumer無法追回原coverage或角色', 'SHALL判為未通過及不可R1，不因formal body為0跳過unresolved evidence')
added += scenario('人工mapping不唯一或改檔', '舊target只有近似geometry、mapping多解或DXF fingerprint已改變', 'SHALL保留原人工／高程並沿既有review／changed-content recovery處理，不用physical key跳過fingerprint／confirmation／authority')
added += scenario('正式及diagnostic差異審核', 'formal／relationship或工程diagnostic全文／owner／handles／ordering變化', 'SHALL逐subject證明是否由核准重畫等價造成；未證明不得採用，其他原工程問題及真競爭反證保留')
emit(cap, mods, added, (rename,))

cap = 'dxf-corner-brace-canonical-finite-support-core'
src = load(cap)
mods = []
k, b = pick(src, 'R1 ')
b = replace(b, 'resolved style/visibility或authority MUST NOT合併。', 'resolved style/visibility或authority MUST NOT合併；唯一style例外須有visible-finite-support R2完整直接代表證明且符合normalization-scope-proof R2／R5，其他root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage邊界不變。')
mods.append(b)
k, b = pick(src, 'R2 ')
new = 'R2 計算支持僅允許exact聯集及已證明的近似完整覆蓋'
b = replace(b, k, new)
b = replace(b, '任何正gap與真正不同的supporting line MUST保留；MUST NOT以rounding、quantization、approximate collinearity、SOURCE_PRECISION_MM、bbox、50mm seam或像素授權union。', '任何正gap與真正獨立的supporting line MUST保留。唯一近似例外 SHALL完整遵守visible-finite-support R2的同scope、finite distance／方向漂移<=ε、完整覆蓋（端部偏差<=ε）、exact零gap、每member直接對最終既有代表及deterministic geometry規則；ε目前為待驗證1e-10 mm候選。MUST NOT以rounding、quantization、一般approximate collinearity、SOURCE_PRECISION_MM、bbox、50mm seam或像素授權union。')
b = replace(b, '兩線僅在既有數值容差內接近，而原精確幾何不是同一條直線', '兩線僅在既有數值容差內接近，未通過visible-finite-support R2完整直接代表證明')
b += scenario('嚴格近似代表只計一次', '每member直接對同scope既有最終代表通過visible R2且來源完整', '核心 SHALL只計一份physical support，raw geometry／provenance不改，不增加seed／track／pair／width／body／terminal／ownership票數')
b += scenario('近似鏈及正gap不造支持', 'A/B、B/C合格但A/C不合格，或有正gap、超ε尾端或真獨立offset', 'MUST NOT以傳遞性、代表ID或seam補成連續支持；原有限來源及反證保持')
mods.append(b)
rename = (k, new)
k, b = pick(src, 'R3 ')
b = replace(b, 'maximal exact continuous support提供方向seed', 'maximal continuous physical support（exact union或visible-finite-support R2已證明之既有代表）提供方向seed')
mods.append(b)
k, b = pick(src, 'R5 ')
b += '''

Tolerant witnesses SHALL保存原linetype／layer、raw→direct representative投影／偏差及原coverage。原authority以各自原有限geometry為準，shared representative不授權原分離來源相接。Finite junction仍依實際有限接觸；terminal full carrier／cut、contours／outlines、outside continuation、全部body支持／ownership反證及source catalogue SHALL可回查同一witness，不得只有normalizer sidecar保存raw就宣告完整consumer證明。'''
b += scenario('Carrier及工程選項來源保全', '去重計算後下游建立terminal／boundary／工程線點選項或ownership component', 'SHALL保留原carrier／原coverage／角色及真continuation，選項移除須有visible R9唯一語意counterpart，不依ordinal ID判等')
mods.append(b)
k, b = pick(src, 'R9 ')
b = replace(b, '最後驗正式輸出不變。', '最後依原branch契約及visible-finite-support R9逐項驗收正式輸出；只有完整證明的重畫等價差異可接受。')
b = replace(b, '未來正式activation、人工相容、diagnostic expected及正常wall-time效能驗收不屬本change的完成宣告。', '近似完整覆蓋政策 SHALL另依visible-finite-support R8／R9完成五值全檔負例、全部affected roots、14筆counterpart、人工／高程／diagnostic及正常wall-time驗收，不能沿用exact oracle直接宣稱通過。')
b = replace(b, '完成core需改scope guard、D2/D3、ownership/selection工程政策、人工權限、schema或正式route', '實作超出visible-finite-support R2及normalization-scope-proof R2／R5狹義例外而需改scope guard、D2/D3、ownership/selection工程政策、人工權限、schema或正式route')
b = replace(b, '不擴scope、不用近似、cache或刪候選補驗收', '不擴scope、不擴大近似政策、不用cache或刪未核准候選補驗收')
b += scenario('三路counterfactual不變更scope', '比較legacy、exact canonical及tolerant canonical', 'SHALL保存完整supports／tracks／pairs／bodies／terminal／ownership／formal／relationships／diagnostics／catalogue／provenance，正式scope decisions保持控制組，isolated core成功不授權canonical')
mods.append(b)
emit(cap, mods, renames=(rename,))

cap = 'dxf-corner-brace-normalization-scope-proof'
src = load(cap)
mods = []
k, b = pick(src, 'R2 ')
b = replace(b, '不同role、usage、visibility或resolved style MUST NOT合併為一個同scope證明。', '不同role、usage、visibility或resolved style MUST NOT直接合併為同scope證明。唯一style例外：同operation／root／role／usage／elevation owner/status／authority／activity且lineage／transform／visibility完整，全部style差異被visible-finite-support R2 direct groups吸收、剩餘來源完整scope一致時，SHALL可依R5形成整root證明。原style解析／partitions／每raw到代表coverage MUST保留，不能只清style_unresolved／distinct_scope_partitions或按linetype名稱特判。已可靠解析非空pattern SHALL與真正未知／placeholder／矛盾style區分，後者不可吸收。不得全域移除style guard。')
b += scenario('已解析patterned重畫的狹義證明', '非空pattern有完整解析來源，所有style差異被R2直接代表吸收，剩餘完整scope一致', 'SHALL保留原style／partitions及全部raw映射並提供proof，不按隱藏或continuous名稱給特殊角色')
b += scenario('未知style不能靠近線解除', 'style缺欄位／BYLAYER或BYBLOCK未解析／矛盾，或visibility不明，即使geometry相同', 'SHALL保留具名理由並整root legacy，不能以兩未知值或一對近線替代完整proof')
mods.append(b)
k, b = pick(src, 'R5 ')
b += '''

對resolved style狹義例外，proof SHALL明列被吸收的原partitions／groups、每raw的direct representative及原coverage、剩餘scope一致性、完整authority／elevation／activity owners/status及有效operation context。76個Block roots SHALL逐root分類：R1為全部style差異吸收且剩餘scope、所有候選counterpart／反證／diagnostics／人工高程與當次proof完整通過；R2為部分近似成立但仍有其他scope差異；R3為獨立工程證據遺失；R4為資料不足。僅R1可新增canonical，R2–R4整root legacy，不預填143／6或把舊T2直接視為R1。

6個composite roots SHALL整組legacy且不屬第一階段啟用範圍；只讀盤點可記錄既有共同owner事實並提未來建議，MUST NOT創造joined owner、改grouping、拆leaf或partial canonical／legacy，也不能因body=0跳過unresolved／source evidence。'''
b += scenario('整root直接代表及剩餘scope完整', '所有resolved style差異由合格groups吸收，全部raw coverage／剩餘scope／人工高程及operation gates通過', 'SHALL可分類R1並提供逐項proof，正式caller仍須遵守R6整合gates')
b += scenario('部分合格或缺資料', '仍有scope差異、獨立反證遺失或consumer資料不足', 'SHALL分別分類R2／R3／R4、列具體原因並整root legacy，不做部分啟用')
b += scenario('Composites保持共同evidence', '65／59／8／20／2／2 constituents六組缺完整aggregate proof，即使whole core零body或geometry連通', 'SHALL保持整組legacy及跨來源body／terminal／ownership／unresolved／source evidence，不創造owner或拆leaf啟用')
mods.append(b)
k, b = pick(src, 'R6 ')
b = replace(b, 'Eligibility、metadata producer 與 R1–R5 的 authority 政策 MUST保持。', '除R2／R5明列近似重畫style吸收例外外，Eligibility、metadata producer與R1–R5 authority政策 MUST保持。新增tolerant路徑 SHALL先通過誤差、完整counterpart／consumer及人工高程gates，只允許當次完整R1；不能用152pairs、67／82或預計143／6當資格。')
b += scenario('Fallback沒有core呼叫', 'root為R2／R3／R4、composite、protected／pending／excluded／unknown或缺當次完整proof', 'SHALL整root legacy且canonical core calls為0，原geometry／候選／terminal／ownership／relationship／diagnostics保持原branch契約')
b += scenario('新政策不繞runtime及持久boundary', 'Resume或caller遇到不符tolerant政策／context的derived cache', 'SHALL沿原guard拒絕並隔離rebuild/replay、保留人工高程，不加schema／persistent alias／cache；core correctness failure仍停止staged adoption，不轉成功fallback')
mods.append(b)
emit(cap, mods)

cap = 'dxf-corner-brace-occluded-rail-recognition'
src = load(cap)
k, b = pick(src, '完整候選必須全部列舉並優先於遮蔽 fallback')
b = replace(b, 'maximal exact continuous visible finite supports', 'maximal continuous physical finite supports（exact union或visible-finite-support R2嚴格證明之既有近似重畫代表）')
b = replace(b, 'maximal exact continuous support', 'maximal continuous physical support（同上R2）')
b += scenario('嚴格近似重畫不增加支持票數', '同scope來源通過visible-finite-support R2完整direct representative且root operation proof完整', 'SHALL只提供一次direction／RailTrack／pair／width／raw body及terminal／ownership計算支持，原identity／coverage全保留；消失候選依R9唯一counterpart逐筆驗收，不擴大2°／25mm／50mm或其他工程gates、不近似body／terminal／ownership或刪真反證')
emit(cap, [b])
