# -*- coding: utf-8 -*-
"""우아전통주 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py"""
import sys, json, re, shutil, time, collections
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *

PRODS = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
BREWS = json.loads((ROOT / "data" / "breweries.json").read_text(encoding="utf-8"))

def table(heads, rows, num=()):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i in num else "", h) for i, h in enumerate(heads))
    body = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i in num else "", v) for i, v in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, body)

def chips(items): return '<div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (u, esc(t)) for t, u in items)
def sl(s): return re.sub(r"[^0-9A-Za-z가-힣]+", "-", s).strip("-") or "x"
def g(x): return ("%g" % x)
def abv_txt(p): return "/".join(g(a) for a in p["abv"]) + "도"
def vol_txt(p): return "/".join(g(v) for v in p["vol"]) + "ml" if p["vol"] else "용량 정보 없음"
def short(s, n=90): s = re.sub(r"\s+", " ", s or "").strip(); return s if len(s) <= n else s[:n].rstrip() + "…"

# ── 슬러그 부여 ──
used = set()
for p in PRODS:
    s = sl(p["name"])
    if s in used: s = s + "-" + sl(p["brewery"] or "") if p["brewery"] else s + "-2"
    n = 2
    base = s
    while s in used: s = "%s-%d" % (base, n); n += 1
    used.add(s); p["slug"] = s
bused = set()
for b in BREWS:
    s = sl(b["name"]); base = s; n = 2
    while s in bused: s = "%s-%d" % (base, n); n += 1
    bused.add(s); b["slug"] = s
BY_BREW = collections.defaultdict(list)
for p in PRODS:
    if p["brewery"]: BY_BREW[p["brewery"]].append(p)
BR = {b["name"]: b for b in BREWS}
TYPES = ["탁주", "약주", "증류주", "과실주", "리큐르"]
TYPE_DESC = {"탁주": "쌀 등을 발효해 걸러 낸 뿌연 술로 막걸리가 대표적입니다. 도수가 낮고(6~12도) 고도수 탁주도 있습니다.", "약주": "발효한 술덧을 맑게 걸러 낸 술로 청주·약주가 여기에 해당합니다. 맑고 부드러운 맛이 특징입니다.",
             "증류주": "발효주를 증류해 도수를 높인 술로 소주·위스키·브랜디 등이 있습니다. 도수가 20~45도로 높습니다.", "과실주": "포도·사과·복분자 등 과일을 발효한 술로 와인이 대표적입니다. 도수는 대체로 6~14도입니다.",
             "리큐르": "주정이나 증류주에 과일·곡물·약재 등을 넣어 향과 단맛을 더한 술입니다."}
TYPE_NAME = {"탁주": "탁주·막걸리", "약주": "약주·청주", "증류주": "증류주·소주", "과실주": "과실주·와인", "리큐르": "리큐르"}
DRINK_NOTE = "음주는 건강에 해롭습니다. 임신 중 음주는 태아에 해롭고 운전 전 음주는 법으로 금지됩니다. 청소년·미성년자는 음주할 수 없습니다."

# ── 페어링 분류 ──
PAIR = [("고기·구이", "삼겹살·고기구이", ["삼겹", "돼지", "고기", "육류", "구이", "보쌈", "갈비", "소고기", "수육", "스테이크", "족발"]), ("회·해산물", "회·해산물", ["생선회", "회 ", "회,", "회와", "회에", "회류", "횟", "광어", "우럭", "해산물", "해물", "조개", "굴", "홍어", "새우", "오징어", "생선", "참치"]),
        ("전·부침", "전·파전·부침개", ["파전", "부침", "빈대떡", "전류", "지짐", "해물전", "김치전", "모듬전", "전과", "전,", "전 ", "전이"]), ("치즈·빵", "치즈·빵·샐러드", ["치즈", "빵", "샐러드", "크래커", "카나페"]), ("치킨·튀김", "치킨·튀김", ["치킨", "튀김", "닭", "탕수육", "돈가스"]),
        ("찌개·탕", "찌개·탕·한식", ["찌개", "탕", "김치", "한식", "국밥", "나물", "전골"]), ("디저트·과일", "디저트·과일·초콜릿", ["디저트", "과일", "초콜릿", "케이크", "과자", "쿠키", "견과"]), ("안주없이", "식전주·식후주·온더록", ["식전", "식후", "온더록", "얼음", "칵테일", "스트레이트", "하이볼"])]
def pairs(p):
    t = (p["feat"] or "") + " "
    out = []
    for slug, label, kws in PAIR:
        if any(k in t for k in kws): out.append(slug)
    return out
for p in PRODS: p["pair"] = pairs(p)
PAIR_N = {slug: [p for p in PRODS if slug in p["pair"]] for slug, _, _ in PAIR}

def alc_g(p):
    v = p["vol"][0] if p["vol"] else None
    return None if v is None else round(v * p["abv"][0] / 100 * 0.8)
SOJU_G = round(360 * 0.169 * 0.8)   # 일반 소주 1병(360ml, 16.9도) 순수 알코올 약 49g

def prod_li(p, extra=""):
    return '<a href="/product/%s/">%s</a>' % (p["slug"], esc(p["name"]))

def prod_rows(lst):
    return [[prod_li(p), p["type"], abv_txt(p), vol_txt(p), ('<a href="/brewery/%s/">%s</a>' % (BR[p["brewery"]]["slug"], esc(p["brewery"]))) if p["brewery"] in BR else esc(p["brewery"] or "-")] for p in lst]

PTHEAD = ["제품", "주종", "도수", "용량", "양조장"]

DUPN = collections.Counter()
DUPT = collections.Counter((p["name"], p["type"], abv_txt(p), p["brewery"]) for p in PRODS)

# ───────────────────────── 제품 ─────────────────────────
def page_product(p):
    path = "/product/%s/" % p["slug"]; b = BR.get(p["brewery"])
    ag = alc_g(p); sojus = (ag / SOJU_G) if ag else None
    intro = esc(p["intro"]) if p["intro"] else ""
    reg = (p["sido"] + (" " + p["sg"] if p["sg"] else "")) if p["sido"] else "-"
    lead = (f"<p class=\"lead\"><b>{esc(p['name'])}</b>은(는) {esc(p['brewery']) or '국내 양조장'}에서 만든 <b>{p['type']}</b>(전통주)로 알코올 도수는 <b>{abv_txt(p)}</b>, 용량은 {vol_txt(p)}입니다."
            f"{(' 양조장은 ' + reg + '에 있습니다.') if p['sido'] else ''}{(' ' + short(p['feat'], 80) + '과(와) 함께 즐기기를 권하는 술입니다.') if p['feat'] else ''}</p>")
    rows = [["제품명", esc(p["name"])], ["주종", p["type"] + (" (청주)" if p["sub"] else "")], ["알코올 도수", abv_txt(p)], ["용량", vol_txt(p)], ["양조장", ('<a href="/brewery/%s/">%s</a>' % (b["slug"], esc(b["name"]))) if b else esc(p["brewery"] or "-")], ["양조장 지역", esc(reg)]]
    if p["tag"]: rows.append(["특이사항", esc(p["tag"])])
    if p["award"]: rows.append(["수상 내역", esc(p["award"])])
    if p["home"]: rows.append(["홈페이지", '<a href="%s" rel="nofollow noopener" target="_blank">%s</a>' % (esc(p["home"] if p["home"].startswith("http") else "http://" + p["home"]), esc(p["home"]))])
    t1 = table(["항목", "내용"], rows)
    alc = ""
    if ag:
        alc = (f"<h2 class=\"group-title\">🧪 알코올 양 계산</h2><p class=\"lead\">{g(p['vol'][0])}ml 한 병({g(p['abv'][0])}도)에는 순수 알코올이 약 <b>{ag}g</b> 들어 있습니다. "
               f"일반 소주 1병(360ml·16.9도, 약 {SOJU_G}g)의 약 <b>{sojus:.1f}배</b>에 해당합니다. 순수 알코올 양 = 용량(ml) × 도수(%) × 0.8(알코올 비중)입니다.</p>")
    same_b = [x for x in BY_BREW.get(p["brewery"], []) if x is not p][:6]
    sim = [x for x in PRODS if x["type"] == p["type"] and x is not p and abs(x["abv"][0] - p["abv"][0]) <= 1][:8]
    side = ""
    if same_b: side += '<h2 class="group-title">🏭 같은 양조장의 다른 술</h2>' + table(PTHEAD, prod_rows(same_b))
    if sim: side += '<h2 class="group-title">🍶 비슷한 %s</h2>' % p["type"] + table(PTHEAD, prod_rows(sim))
    pairc = chips([("%s에 어울리는 전통주" % lb, "/pairing/%s/" % s) for s, lb, _ in PAIR if s in p["pair"]])
    body = f"""
<div class="page-head"><h1>{esc(p['name'])} — {p['type']} {abv_txt(p)} {esc(vol_txt(p))}</h1><p>{esc(p['brewery'] or '전통주')} · {esc(reg)}</p></div>
{lead}
{ad()}
{('<h2 class="group-title">📖 제품 소개</h2><p class="lead">' + intro + '</p>') if intro else ''}
<h2 class="group-title">📋 기본 정보</h2>
{t1}
{alc}
{('<h2 class="group-title">🍽️ 어울리는 음식</h2><p class="lead">' + esc(p['feat']) + '</p>' + pairc) if p['feat'] else ''}
{side}
<p class="note">{DRINK_NOTE} 정보는 한국농수산식품유통공사 더술(thesool.com) 공공데이터 기준이며 가격·판매처는 제공하지 않습니다.</p>
{chips([(TYPE_NAME[p['type']], "/type/%s/" % p['type']), ("도수별 전통주", "/abv/"), ("지역별 전통주", "/region/"), ("알코올 계산기", "/calculator/")])}
"""
    faq = [(f"{p['name']}은(는) 도수가 몇 도인가요?", f"{abv_txt(p)}입니다. 용량은 {vol_txt(p)}입니다."), (f"{p['name']}은(는) 어디서 만드나요?", f"{p['brewery'] or '정보 없음'}{('(' + reg + ')') if p['sido'] else ''}에서 만듭니다."), (f"{p['name']}과 어울리는 안주는?", p["feat"] or "공공데이터에 안주 정보가 없습니다.")]
    DUPN[(p["name"], p["type"], abv_txt(p), p["brewery"], vol_txt(p))] += 1
    ordn = DUPN[(p["name"], p["type"], abv_txt(p), p["brewery"], vol_txt(p))]
    write(path, layout(path, f"{p['name']}{(' (' + str(ordn) + ')') if ordn > 1 else ''} — {p['type']} {abv_txt(p)}{(' ' + vol_txt(p)) if DUPT[(p['name'], p['type'], abv_txt(p), p['brewery'])] > 1 else ''}, {p['brewery'] or '전통주'}", f"{p['name']}({p['type']}, {abv_txt(p)}, {vol_txt(p)}). {short(p['intro'] or p['feat'], 90)}", body, faq, [("홈", "/"), (TYPE_NAME[p["type"]], "/type/%s/" % p["type"]), (p["name"], path)]), "0.6")

# ───────────────────────── 주종 ─────────────────────────
def page_type(t):
    lst = sorted([p for p in PRODS if p["type"] == t], key=lambda p: p["name"])
    ab = [p["abv"][0] for p in lst]
    top = sorted(lst, key=lambda p: -p["abv"][0])[:5]
    body = f"""
<div class="page-head"><h1>{TYPE_NAME[t]} 전통주 {len(lst)}종 — 도수·용량·양조장</h1><p>도수 {g(min(ab))}~{g(max(ab))}도</p></div>
<p class="lead"><b>{TYPE_NAME[t]}</b> 전통주 {len(lst)}종을 정리했습니다. {TYPE_DESC[t]} 평균 도수는 약 {sum(ab) / len(ab):.1f}도이고 가장 높은 도수는 {g(max(ab))}도입니다. 제품을 누르면 소개와 어울리는 음식을 볼 수 있습니다.</p>
{ad()}
{table(PTHEAD, prod_rows(lst))}
<p class="note">{DRINK_NOTE}</p>
{chips([("도수별", "/abv/"), ("지역별", "/region/"), ("안주별", "/pairing/")] + [(TYPE_NAME[x], "/type/%s/" % x) for x in TYPES if x != t])}
"""
    faq = [(f"{TYPE_NAME[t]}은 무엇인가요?", TYPE_DESC[t]), (f"{t} 전통주는 몇 종이 있나요?", f"공공데이터에 등록된 {t} 전통주는 {len(lst)}종입니다.")]
    path = "/type/%s/" % t
    write(path, layout(path, f"{TYPE_NAME[t]} 전통주 {len(lst)}종 — 도수·용량·양조장 목록", f"{TYPE_NAME[t]} 전통주 {len(lst)}종의 도수({g(min(ab))}~{g(max(ab))}도)·용량·양조장. {TYPE_DESC[t][:50]}", body, faq, [("홈", "/"), ("전통주 종류", "/type/"), (TYPE_NAME[t], path)]), "0.8")

def hub_type():
    rows = [['<a href="/type/%s/">%s</a>' % (t, TYPE_NAME[t]), len([p for p in PRODS if p["type"] == t]), TYPE_DESC[t]] for t in TYPES]
    body = f"""
<div class="page-head"><h1>전통주 종류 — 탁주·약주·증류주·과실주·리큐르</h1><p>공공데이터 등록 전통주 {len(PRODS):,}종</p></div>
<p class="lead">우리나라 전통주를 주종별로 나눠 정리했습니다. 주종을 누르면 도수·용량·양조장이 있는 전체 목록을 볼 수 있습니다.</p>
{ad()}
{table(['주종', '제품 수', '설명'], rows, (1,))}
<p class="note">{DRINK_NOTE}</p>
{chips([("도수별", "/abv/"), ("지역별", "/region/"), ("안주별", "/pairing/"), ("찾아가는 양조장", "/tour/")])}
"""
    faq = [("전통주 종류에는 무엇이 있나요?", "탁주(막걸리), 약주·청주, 증류주(소주), 과실주(와인), 리큐르로 나눌 수 있습니다."), ("막걸리와 약주의 차이는?", "막걸리는 술을 걸러 뿌옇게 마시는 탁주이고 약주는 맑게 걸러 낸 술입니다.")]
    write("/type/", layout("/type/", "전통주 종류 — 탁주·약주·증류주·과실주·리큐르", f"전통주를 탁주·약주·증류주·과실주·리큐르로 나눠 {len(PRODS):,}종의 도수·용량·양조장을 정리했습니다.", body, faq, [("홈", "/"), ("전통주 종류", "/type/")], coupang=True), "0.9")

# ───────────────────────── 도수 ─────────────────────────
ABV_COUNT = collections.Counter(int(round(p["abv"][0])) for p in PRODS)
ABV_PAGES = sorted(a for a, c in ABV_COUNT.items() if c >= 4)
def page_abv(a):
    lst = sorted([p for p in PRODS if int(round(p["abv"][0])) == a], key=lambda p: p["name"])
    types = collections.Counter(p["type"] for p in lst)
    path = "/abv/%d도/" % a
    body = f"""
<div class="page-head"><h1>{a}도 전통주 {len(lst)}종 — 막걸리·소주·와인</h1><p>알코올 도수 {a}도 전후</p></div>
<p class="lead">알코올 도수 <b>{a}도</b>(반올림) 전통주는 {len(lst)}종이며 {', '.join('%s %d종' % (t, c) for t, c in types.most_common())}입니다. 같은 도수라도 주종에 따라 맛과 어울리는 음식이 다릅니다.</p>
{ad()}
{table(PTHEAD, prod_rows(lst))}
<p class="note">{DRINK_NOTE}</p>
{chips([("도수별 전통주", "/abv/"), ("전통주 종류", "/type/"), ("알코올 계산기", "/calculator/")] + [("%d도" % x, "/abv/%d도/" % x) for x in ABV_PAGES if abs(x - a) in (1, 2)])}
"""
    faq = [(f"{a}도 전통주는 어떤 것이 있나요?", f"공공데이터에 등록된 {a}도 전통주는 {len(lst)}종이며 대표 제품은 {', '.join(p['name'] for p in lst[:3])} 등입니다."), ("도수가 높으면 더 취하나요?", "순수 알코올 섭취량이 같으면 같습니다. 도수가 높은 술은 적은 양으로 많은 알코올을 마시게 되니 주의하세요.")]
    write(path, layout(path, f"{a}도 전통주 {len(lst)}종 — 도수 {a}도 막걸리·소주·와인 목록", f"알코올 도수 {a}도 전통주 {len(lst)}종 목록({', '.join(t for t, _ in types.most_common(3))}). 용량·양조장 정보.", body, faq, [("홈", "/"), ("도수별", "/abv/"), ("%d도" % a, path)]), "0.6")

def hub_abv():
    rows = [['<a href="/abv/%d도/">%d도</a>' % (a, a), ABV_COUNT[a]] for a in ABV_PAGES]
    body = f"""
<div class="page-head"><h1>도수별 전통주 — 6도 막걸리부터 40도 증류주까지</h1><p>알코올 도수별 전통주 목록</p></div>
<p class="lead">도수별로 전통주를 모아 봤습니다. 도수를 누르면 해당 도수의 전통주 목록을 볼 수 있습니다. 저도수는 6~9도 막걸리·과실주, 중도수는 10~20도 약주·와인·리큐르, 고도수는 25도 이상 증류주가 많습니다.</p>
{ad()}
{table(['도수', '제품 수'], rows, (1,))}
<p class="note">{DRINK_NOTE}</p>
{chips([("전통주 종류", "/type/"), ("알코올 계산기", "/calculator/")])}
"""
    faq = [("전통주 도수는 보통 몇 도인가요?", "막걸리는 6~12도, 약주·과실주는 10~16도, 증류주는 25~45도가 많습니다."), ("저도수 전통주는?", "6~9도 막걸리와 과실주가 대표적입니다.")]
    write("/abv/", layout("/abv/", "도수별 전통주 — 6도 막걸리부터 40도 증류주까지", "전통주를 알코올 도수별로 정리. 6도·12도·40도 등 도수별 막걸리·약주·증류주 목록.", body, faq, [("홈", "/"), ("도수별", "/abv/")], coupang=True), "0.9")

# ───────────────────────── 지역 ─────────────────────────
SIDOS = sorted({b["sido"] for b in BREWS if b["sido"]})
def region_items(sido, sg=None):
    ps = [p for p in PRODS if p["sido"] == sido and (sg is None or p["sg"] == sg)]
    bs = [b for b in BREWS if b["sido"] == sido and (sg is None or b["sg"] == sg)]
    return ps, bs

def page_region(sido, sg=None):
    ps, bs = region_items(sido, sg)
    name = sido + (" " + sg if sg else ""); path = "/region/%s/" % sido + (("%s/" % sg) if sg else "")
    sgs = collections.Counter(b["sg"] for b in bs if b["sg"])
    sub = ""
    if not sg and sgs:
        sub = '<h2 class="group-title">📍 시군구별 양조장</h2>' + chips([("%s %d곳" % (s, c), "/region/%s/%s/" % (sido, s)) for s, c in sgs.most_common() if len(region_items(sido, s)[1]) >= 2])
    brows = [['<a href="/brewery/%s/">%s</a>' % (b["slug"], esc(b["name"])), esc(b["sg"] or "-"), ", ".join(b["types"]) or "-", len(BY_BREW.get(b["name"], []))] for b in sorted(bs, key=lambda b: (-len(BY_BREW.get(b["name"], [])), b["name"]))]
    body = f"""
<div class="page-head"><h1>{name} 전통주 — 양조장 {len(bs)}곳, 제품 {len(ps)}종</h1><p>{name}에서 만든 막걸리·약주·증류주·과실주</p></div>
<p class="lead"><b>{name}</b>에는 전통주 양조장 {len(bs)}곳이 등록되어 있고 {len(ps)}종의 전통주가 있습니다. 가장 많은 주종은 {collections.Counter(p['type'] for p in ps).most_common(1)[0][0] if ps else '-'}입니다. 양조장을 누르면 만드는 술과 방문 정보를 볼 수 있습니다.</p>
{ad()}
{sub}
<h2 class="group-title">🏭 양조장</h2>
{table(['양조장', '시군구', '주종', '제품 수'], brows, (3,))}
{('<h2 class="group-title">🍶 제품</h2>' + table(PTHEAD, prod_rows(sorted(ps, key=lambda p: p['name']))[:300])) if ps else ''}
<p class="note">{DRINK_NOTE}</p>
{chips([("지역별 전통주", "/region/"), ("찾아가는 양조장", "/tour/"), ("전통주 종류", "/type/")])}
"""
    faq = [(f"{name}에는 어떤 전통주가 있나요?", f"공공데이터 기준 양조장 {len(bs)}곳, 제품 {len(ps)}종이 등록되어 있습니다."), ("전통주 양조장을 방문할 수 있나요?", "일부 양조장은 ‘찾아가는 양조장’으로 지정되어 체험·견학을 운영합니다. 예약 방문이 필요한 곳이 많습니다.")]
    crumbs = [("홈", "/"), ("지역별", "/region/"), (sido, "/region/%s/" % sido)] + ([(sg, path)] if sg else [])
    write(path, layout(path, f"{name} 전통주 — 양조장 {len(bs)}곳·제품 {len(ps)}종", f"{name} 전통주 양조장 {len(bs)}곳과 막걸리·약주·증류주 {len(ps)}종 목록. 양조장 방문·체험 정보.", body, faq, crumbs), "0.7" if not sg else "0.6")

def hub_region():
    rows = []
    for s in SIDOS:
        ps, bs = region_items(s); rows.append(['<a href="/region/%s/">%s</a>' % (s, s), len(bs), len(ps)])
    body = f"""
<div class="page-head"><h1>지역별 전통주 — 시도별 양조장과 제품</h1><p>양조장 주소 기준</p></div>
<p class="lead">전통주를 양조장이 있는 지역별로 모았습니다. 지역을 누르면 해당 지역 양조장과 대표 술을 확인할 수 있습니다. 양조장 주소가 없는 일부 제품은 지역 목록에서 빠질 수 있습니다.</p>
{ad()}
{table(['시도', '양조장', '제품'], rows, (1, 2))}
<p class="note">{DRINK_NOTE}</p>
{chips([("전통주 종류", "/type/"), ("찾아가는 양조장", "/tour/")])}
"""
    faq = [("전통주 양조장이 가장 많은 지역은?", f"공공데이터 기준 {max(SIDOS, key=lambda s: len(region_items(s)[1]))}에 양조장이 가장 많이 등록되어 있습니다."), ("지역 전통주는 어디서 사나요?", "양조장 직영몰·온라인 쇼핑몰·지역 특산물 매장에서 살 수 있고 일부는 양조장 방문 구매만 가능합니다.")]
    write("/region/", layout("/region/", "지역별 전통주 — 시도별 양조장과 막걸리·약주·증류주", f"전통주를 시도별로 정리했습니다. 양조장 {len(BREWS)}곳과 제품 {len(PRODS):,}종을 지역별로 확인하세요.", body, faq, [("홈", "/"), ("지역별", "/region/")], coupang=True), "0.9")

# ───────────────────────── 양조장·체험 ─────────────────────────
def page_brewery(b):
    path = "/brewery/%s/" % b["slug"]; ps = BY_BREW.get(b["name"], [])
    reg = (b["sido"] + (" " + b["sg"] if b["sg"] else "")) if b["sido"] else ""
    tours = b.get("tours", [])
    visit = []
    if b.get("valid"): visit.append("‘찾아가는 양조장’으로 지정(선정 유효기간 %s년)" % b["valid"])
    if b.get("visit") == "Y": visit.append("상시 방문 가능")
    if b.get("reserve") == "Y": visit.append("예약 방문 가능")
    lead = (f"<p class=\"lead\"><b>{esc(b['name'])}</b>{(' (' + esc(reg) + ')') if reg else ''}은(는) {', '.join(b['types']) if b['types'] else '전통주'}를 만드는 양조장으로 공공데이터에 제품 {len(ps)}종이 등록되어 있습니다."
            f"{(' ' + ', '.join(visit) + '입니다.') if visit else ''}</p>")
    info = [["양조장", esc(b["name"])], ["주소", esc(b["addr"] or "-")], ["만드는 술", esc(", ".join(b["types"]) or "-")]]
    if b["home"]: info.append(["홈페이지", '<a href="%s" rel="nofollow noopener" target="_blank">%s</a>' % (esc(b["home"] if b["home"].startswith("http") else "http://" + b["home"]), esc(b["home"]))])
    if visit: info.append(["방문", esc(", ".join(visit))])
    tbl = ""
    if tours:
        tbl = '<h2 class="group-title">🎟️ 체험 프로그램</h2>' + table(["프로그램", "장소", "소요시간", "비용"], [[esc(t["prog"]), esc(t["place"] or "-"), esc(t["time"] or "-"), ("%s원" % won(t["fee"])) if t["fee"] else "문의"] for t in tours]) + "".join('<p class="lead"><b>%s</b> — %s%s</p>' % (esc(t["prog"]), esc(t["desc"]), (" (문의 " + esc(t["phone"]) + ")") if t["phone"] else "") for t in tours if t["desc"])
    body = f"""
<div class="page-head"><h1>{esc(b['name'])} — {esc(reg) or '전통주 양조장'} 전통주 {len(ps)}종</h1><p>{esc(', '.join(b['types']))}</p></div>
{lead}
{ad()}
<h2 class="group-title">📋 기본 정보</h2>
{table(['항목', '내용'], info)}
{tbl}
{('<h2 class="group-title">🍶 만드는 전통주</h2>' + table(PTHEAD, prod_rows(ps))) if ps else ''}
<p class="note">{DRINK_NOTE} 방문·체험은 운영 상황에 따라 달라지니 양조장에 먼저 문의하세요.</p>
{chips([(reg + " 전통주", "/region/%s/" % b["sido"]) if b["sido"] else ("지역별", "/region/"), ("찾아가는 양조장", "/tour/"), ("전통주 종류", "/type/")])}
"""
    faq = [(f"{b['name']}은(는) 어디에 있나요?", b["addr"] or "주소 정보가 없습니다."), (f"{b['name']}에서 만드는 술은?", ", ".join(p["name"] for p in ps[:5]) or ", ".join(b["types"]) or "정보가 없습니다."), ("양조장 방문이 가능한가요?", ", ".join(visit) if visit else "방문 가능 여부는 양조장에 문의하세요.")]
    write(path, layout(path, f"{b['name']} — {reg or '전통주 양조장'}, 전통주 {len(ps)}종", f"{b['name']}({reg or '양조장'}): {', '.join(b['types']) or '전통주'} {len(ps)}종 제품 정보와 방문·체험 안내.", body, faq, [("홈", "/"), ("양조장", "/brewery/"), (b["name"], path)]), "0.5")

def hub_brewery():
    by_sido = collections.defaultdict(list)
    for b in BREWS: by_sido[b["sido"] or "기타"].append(b)
    secs = ""
    for s in sorted(by_sido, key=lambda s: (s == "기타", s)):
        lst = sorted(by_sido[s], key=lambda b: b["name"])
        secs += '<h2 class="group-title">%s (%d곳)</h2>' % (s, len(lst)) + '<div class="chips">%s</div>' % "".join('<a class="chip" href="/brewery/%s/">%s</a>' % (b["slug"], esc(b["name"])) for b in lst)
    body = f"""
<div class="page-head"><h1>전통주 양조장 {len(BREWS)}곳 — 지역별 목록</h1><p>공공데이터에 등록된 양조장</p></div>
<p class="lead">전통주를 만드는 양조장 {len(BREWS)}곳을 지역별로 모았습니다. 양조장을 누르면 만드는 술과 방문·체험 정보를 볼 수 있습니다.</p>
{ad()}
{secs}
{chips([("찾아가는 양조장", "/tour/"), ("지역별 전통주", "/region/")])}
"""
    write("/brewery/", layout("/brewery/", f"전통주 양조장 {len(BREWS)}곳 — 지역별 목록", f"전통주 양조장 {len(BREWS)}곳을 지역별로 정리했습니다. 만드는 술과 방문·체험 정보.", body, [("전통주 양조장은 몇 곳인가요?", f"공공데이터에 {len(BREWS)}곳이 등록되어 있습니다.")], [("홈", "/"), ("양조장", "/brewery/")], coupang=True), "0.8")

def hub_tour():
    lst = [b for b in BREWS if b.get("valid") or b.get("tours")]
    rows = []
    for b in sorted(lst, key=lambda b: (b["sido"], b["name"])):
        tp = ", ".join(t["prog"] for t in b.get("tours", [])[:2]) or "-"
        fees = [t["fee"] for t in b.get("tours", []) if t["fee"]]
        rows.append(['<a href="/brewery/%s/">%s</a>' % (b["slug"], esc(b["name"])), esc(b["sido"] or "-"), esc(", ".join(b["types"]) or "-"), esc(tp), ("%s원~" % won(min(fees))) if fees else "-", "상시" if b.get("visit") == "Y" else ("예약" if b.get("reserve") == "Y" else "-")])
    body = f"""
<div class="page-head"><h1>찾아가는 양조장 {len(lst)}곳 — 전통주 체험·견학</h1><p>농림축산식품부 지정 · 체험 프로그램·비용</p></div>
<p class="lead">‘찾아가는 양조장’은 농림축산식품부가 지정한 방문·체험형 전통주 양조장입니다. 술 빚기 체험, 양조장 견학, 시음 프로그램을 운영합니다. 아래 표에서 지역·주종·체험 프로그램과 최저 비용을 확인하세요. 예약 방문이 필요한 곳이 많으니 방문 전 문의하세요.</p>
{ad()}
{table(['양조장', '지역', '주종', '체험 프로그램', '비용', '방문'], rows, (4,))}
<p class="note">{DRINK_NOTE} 운영 시간·비용은 변경될 수 있습니다.</p>
{chips([("전통주 양조장", "/brewery/"), ("지역별 전통주", "/region/")])}
"""
    faq = [("찾아가는 양조장이란?", "농림축산식품부가 선정한 방문·체험형 전통주 양조장으로 술 빚기 체험과 견학, 시음을 운영합니다."), ("체험 비용은 얼마인가요?", "양조장과 프로그램에 따라 다르며 공공데이터 기준 수천 원에서 수만 원대입니다.")]
    write("/tour/", layout("/tour/", f"찾아가는 양조장 {len(lst)}곳 — 전통주 체험·견학 안내", "농림축산식품부 지정 찾아가는 양조장 목록. 술 빚기 체험·견학 프로그램과 비용, 예약 방문 여부.", body, faq, [("홈", "/"), ("체험", "/tour/")], coupang=True), "0.9")

# ───────────────────────── 안주·수상 ─────────────────────────
def page_pair(slug, label, lst):
    path = "/pairing/%s/" % slug
    lst = sorted(lst, key=lambda p: (p["type"], p["name"]))
    tc = collections.Counter(p["type"] for p in lst)
    rows = [[prod_li(p), p["type"], abv_txt(p), esc(short(p["feat"], 70))] for p in lst]
    body = f"""
<div class="page-head"><h1>{label}에 어울리는 전통주 {len(lst)}종</h1><p>양조장이 추천한 안주 기준</p></div>
<p class="lead"><b>{label}</b>과(와) 함께 즐기기 좋다고 소개된 전통주 {len(lst)}종입니다. {', '.join('%s %d종' % (t, c) for t, c in tc.most_common())}이 있습니다. 어울리는 음식 설명은 양조장·더술의 제품 소개를 바탕으로 했습니다.</p>
{ad()}
{table(['제품', '주종', '도수', '어울리는 음식(설명)'], rows)}
<p class="note">{DRINK_NOTE}</p>
{chips([("안주별 전통주", "/pairing/"), ("전통주 종류", "/type/"), ("도수별", "/abv/")])}
"""
    faq = [(f"{label}에 어울리는 전통주는?", f"{', '.join(p['name'] for p in lst[:4])} 등이 소개되어 있습니다."), ("전통주 안주는 어떻게 고르나요?", "탁주는 전·찌개, 약주는 한식·해산물, 증류주는 고기·진한 안주, 과실주는 치즈·샐러드와 잘 어울린다고 알려져 있습니다.")]
    write(path, layout(path, f"{label}에 어울리는 전통주 {len(lst)}종 — 막걸리·약주·증류주 추천", f"{label}과(와) 함께 마시기 좋은 전통주 {len(lst)}종. 도수·주종별 목록과 양조장 추천 안주.", body, faq, [("홈", "/"), ("안주별", "/pairing/"), (label, path)]), "0.8")

def hub_pair():
    rows = [['<a href="/pairing/%s/">%s</a>' % (s, lb), len(PAIR_N[s])] for s, lb, _ in PAIR if len(PAIR_N[s]) >= 5]
    body = f"""
<div class="page-head"><h1>안주별 전통주 — 삼겹살·회·전에 어울리는 술</h1><p>양조장 추천 안주 기준</p></div>
<p class="lead">전통주 제품 소개에 적힌 어울리는 음식을 기준으로 안주별로 모았습니다. 안주를 누르면 해당 안주와 함께 즐기기 좋은 전통주 목록을 볼 수 있습니다.</p>
{ad()}
{table(['안주', '전통주 수'], rows, (1,))}
<p class="note">{DRINK_NOTE}</p>
{chips([("전통주 종류", "/type/"), ("수상 전통주", "/award/")])}
"""
    write("/pairing/", layout("/pairing/", "안주별 전통주 — 삼겹살·회·전·치즈에 어울리는 술", "삼겹살·회·전·치즈·치킨 등 안주별로 어울리는 전통주 목록. 양조장 추천 음식 기준.", body, [("삼겹살에 어울리는 전통주는?", "증류주나 도수가 있는 약주가 고기구이의 기름기를 잡아 준다고 소개됩니다.")], [("홈", "/"), ("안주별", "/pairing/")], coupang=True), "0.9")

def page_award():
    lst = sorted([p for p in PRODS if p["award"]], key=lambda p: p["name"])
    rows = [[prod_li(p), p["type"], abv_txt(p), esc(short(p["award"], 120))] for p in lst]
    body = f"""
<div class="page-head"><h1>수상 전통주 {len(lst)}종 — 우리술품평회·주류대상</h1><p>수상 내역이 등록된 전통주</p></div>
<p class="lead">우리술품평회, 대한민국 주류대상 등 대회 수상 내역이 등록된 전통주 {len(lst)}종입니다. 제품을 누르면 상세 수상 내역과 소개를 볼 수 있습니다.</p>
{ad()}
{table(['제품', '주종', '도수', '수상 내역'], rows)}
<p class="note">{DRINK_NOTE}</p>
{chips([("전통주 종류", "/type/"), ("안주별", "/pairing/")])}
"""
    write("/award/", layout("/award/", f"수상 전통주 {len(lst)}종 — 우리술품평회·주류대상 수상 목록", f"대회 수상 내역이 있는 전통주 {len(lst)}종의 주종·도수·수상 이력.", body, [("전통주 수상 대회에는 무엇이 있나요?", "대한민국 우리술품평회, 대한민국 주류대상, 국제 와인 대회 등이 있습니다.")], [("홈", "/"), ("수상 전통주", "/award/")]), "0.7")

# ───────────────────────── 계산기·기타 ─────────────────────────
def page_calc():
    body = """
<div class="page-head"><h1>술 알코올 양 계산기 — 순수 알코올 g·소주 몇 병</h1><p>입력한 값은 서버로 전송되지 않습니다</p></div>
<p class="lead">술의 용량과 도수를 넣으면 <b>순수 알코올 양(g)</b>과 소주 1병(360ml·16.9도) 대비 몇 병 분량인지 계산합니다. 알코올 양 = 용량(ml) × 도수(%) × 0.8입니다.</p>
<div class="tool-box"><div class="tool-row"><div><label for="a-v">용량(ml)</label><input id="a-v" type="number" value="750" style="width:110px"></div><div><label for="a-d">도수(%)</label><input id="a-d" type="number" step="0.1" value="13" style="width:90px"></div><button class="btn-p" id="a-go">계산</button></div><div class="tool-out" id="a-out">계산 결과가 여기에 표시됩니다.</div></div>
""" + ad() + """
<p class="note">""" + DRINK_NOTE + """</p>
<script src="/assets/js/calc.js"></script>
"""
    faq = [("순수 알코올 양은 어떻게 계산하나요?", "용량(ml) × 도수(%) ÷ 100 × 0.8(알코올 비중)입니다."), ("소주 1병의 알코올은?", "360ml·16.9도 기준 약 49g입니다.")]
    write("/calculator/", layout("/calculator/", "술 알코올 양 계산기 — 순수 알코올 g·소주 몇 병", "용량과 도수로 술의 순수 알코올 양(g)과 소주 몇 병 분량인지 계산합니다.", body, faq, [("홈", "/"), ("계산기", "/calculator/")]), "0.7")

def page_home():
    pop = sorted([p for p in PRODS if p["award"]], key=lambda p: -len(p["award"]))[:12]
    body = f"""
<div class="hero"><h1>🍶 전통주 {len(PRODS):,}종 · 양조장 {len(BREWS)}곳</h1><p>막걸리·약주·증류주·과실주·리큐르를 도수·지역·안주별로 찾아보세요.</p></div>
{ad()}
<div class="card-grid">
<a class="card" href="/type/"><b>🍶 종류별</b><span>탁주·약주·증류주·과실주·리큐르</span></a>
<a class="card" href="/abv/"><b>🌡️ 도수별</b><span>6도 막걸리부터 40도 증류주</span></a>
<a class="card" href="/region/"><b>📍 지역별</b><span>시도·시군구 양조장</span></a>
<a class="card" href="/pairing/"><b>🍽️ 안주별</b><span>삼겹살·회·전에 어울리는 술</span></a>
<a class="card" href="/tour/"><b>🎟️ 찾아가는 양조장</b><span>체험·견학 프로그램</span></a>
<a class="card" href="/award/"><b>🏅 수상 전통주</b><span>품평회·주류대상</span></a>
</div>
<h2 class="group-title">🏅 수상 이력이 있는 전통주</h2>
{chips([(p["name"], "/product/%s/" % p["slug"]) for p in pop])}
<p class="lead">우아전통주는 한국농수산식품유통공사 더술의 공공데이터로 전통주의 도수·용량·원료·양조장 정보를 정리한 사이트입니다. 제품 소개와 어울리는 음식은 양조장 제공 정보를 기반으로 하며 가격·판매처는 다루지 않습니다. 자세한 기준은 <a href="/about/">데이터 설명</a>을 참고하세요.</p>
<p class="note">{DRINK_NOTE}</p>
"""
    faq = [("전통주란 무엇인가요?", "국내 농산물을 주원료로 전통 방식으로 빚은 술로 막걸리·약주·증류주·과실주·리큐르 등이 있습니다."), ("정보는 어디서 가져오나요?", "한국농수산식품유통공사 더술(thesool.com)의 공공데이터와 농림축산식품부 찾아가는 양조장 데이터를 사용합니다.")]
    write("/", layout("/", f"우아전통주 — 전통주 {len(PRODS):,}종 도수·양조장·안주 정보", f"전통주 {len(PRODS):,}종과 양조장 {len(BREWS)}곳을 종류·도수·지역·안주별로 정리했습니다. 찾아가는 양조장 체험 정보 포함.", body, faq), "1.0")

def page_about():
    body = f"""
<div class="page-head"><h1>데이터 설명</h1><p>정보의 출처와 한계</p></div>
<h2 class="group-title">📚 출처</h2><p class="lead">한국농수산식품유통공사 ‘전통주정보’(더술 thesool.com, 공공데이터포털 15048755), ‘찾아가는 양조장 정보’(15048756), ‘전통주 체험 프로그램’(15089109)을 사용했습니다. 제품 {len(PRODS):,}종, 양조장 {len(BREWS)}곳이 반영되어 있습니다.</p>
<h2 class="group-title">🧪 계산 값</h2><p class="lead">순수 알코올 양(g) = 용량(ml) × 도수(%) ÷ 100 × 0.8, 소주 1병은 360ml·16.9도(약 49g)로 가정했습니다. 용량이 여러 개인 제품은 첫 번째 용량 기준입니다.</p>
<h2 class="group-title">⚠️ 한계</h2><p class="lead">가격·판매처·재고는 제공하지 않으며 제품 정보는 갱신 시차가 있을 수 있습니다. 양조장 지역은 양조장 주소를 기준으로 하고 주소가 없는 제품은 지역 목록에서 빠집니다. {DRINK_NOTE}</p>
<h2 class="group-title">📬 문의·정정</h2><p class="lead">오류 제보는 <a href="mailto:ingmaster83@gmail.com">ingmaster83@gmail.com</a> 으로 보내 주세요.</p>
"""
    write("/about/", layout("/about/", "데이터 설명 — 출처와 계산 기준", "우아전통주 데이터 출처(더술 공공데이터)와 알코올 양 계산 기준, 한계를 공개합니다.", body, None, [("홈", "/"), ("데이터 설명", "/about/")]), "0.5")

def page_privacy():
    body = """
<div class="page-head"><h1>개인정보처리방침</h1></div>
<p class="lead">우아전통주(wooasool.wooahouse.com, 이하 “서비스”)는 회원가입·로그인을 요구하지 않으며 이용자의 개인정보를 직접 수집하지 않습니다. 계산기에 입력한 값은 브라우저 안에서만 처리되고 서버로 전송되지 않습니다.</p>
<h3>자동 수집 정보</h3><p class="lead">서비스 개선을 위해 Google Analytics로 방문자 수·페이지뷰 등 익명 통계를 수집하며, Google AdSense와 쿠팡 파트너스는 맞춤 광고를 위해 쿠키를 사용할 수 있습니다. 쿠키는 브라우저 설정에서 비활성화할 수 있습니다. (<a href="https://policies.google.com/privacy">Google 개인정보처리방침</a>, <a href="https://policies.google.com/technologies/ads">Google 광고 정책</a>)</p>
<h3>쿠팡 파트너스</h3><p class="lead">일부 페이지에는 쿠팡 파트너스 활동의 일환으로 광고가 포함되어 있으며 이에 따른 수수료를 제공받을 수 있습니다.</p>
<h3>문의</h3><p class="lead"><a href="mailto:ingmaster83@gmail.com">ingmaster83@gmail.com</a></p>
<p class="note">최종 수정일: 2026년 10월 22일</p>
"""
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "우아전통주 개인정보처리방침", body, None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), sitemap=False)

def make_og():
    f = ROOT / "assets" / "og-image.png"
    if f.exists(): return
    try: from PIL import Image, ImageDraw, ImageFont
    except Exception: return
    im = Image.new("RGB", (1200, 630), (146, 64, 14)); dr = ImageDraw.Draw(im)
    def font(sz):
        for n in ("malgunbd.ttf", "malgun.ttf", "NanumGothicBold.ttf"):
            try: return ImageFont.truetype(n, sz)
            except Exception: pass
        return ImageFont.load_default()
    dr.rounded_rectangle((90, 90, 1110, 540), 40, fill=(255, 251, 235))
    dr.text((150, 150), "우아전통주", font=font(110), fill=(120, 53, 15))
    dr.text((150, 300), "전통주 도수 · 양조장 · 안주 정보", font=font(54), fill=(31, 41, 55))
    dr.text((150, 380), "막걸리 약주 증류주 과실주", font=font(54), fill=(31, 41, 55))
    dr.text((150, 470), "wooasool.wooahouse.com", font=font(34), fill=(107, 114, 128))
    im.save(f)

def main():
    t0 = time.time(); make_og()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for nf in ROOT.glob("naver*.html"): shutil.copy(nf, OUT / nf.name)
    for p in PRODS: page_product(p)
    for t in TYPES: page_type(t)
    hub_type()
    for a in ABV_PAGES: page_abv(a)
    hub_abv()
    for s in SIDOS:
        page_region(s)
        for sg in sorted({b["sg"] for b in BREWS if b["sido"] == s and b["sg"]}):
            if len(region_items(s, sg)[1]) >= 2: page_region(s, sg)
    hub_region()
    for b in BREWS: page_brewery(b)
    hub_brewery(); hub_tour()
    for s, lb, _ in PAIR:
        if len(PAIR_N[s]) >= 5: page_pair(s, lb, PAIR_N[s])
    hub_pair(); page_award(); page_calc(); page_home(); page_about(); page_privacy()
    today = time.strftime("%Y-%m-%d")
    urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr) for p, pr in WRITTEN)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text("wooasool.wooahouse.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    nf = layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><div class="chips"><a class="chip" href="/">홈</a><a class="chip" href="/type/">전통주 종류</a></div>', None, None, noindex=True)
    (OUT / "404.html").write_text(nf, encoding="utf-8")
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")

if __name__ == "__main__":
    main()
