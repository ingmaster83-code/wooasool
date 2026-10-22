# -*- coding: utf-8 -*-
"""한국농수산식품유통공사 전통주정보(15048755)·찾아가는 양조장 정보(15048756)·전통주 체험 프로그램(15089109) CSV → data/products.json, data/breweries.json
사용: python scripts/build_data.py <원본폴더>   (원본: sool.bin, brewery.bin, soolexp.bin — cp949/utf-8 CSV)"""
import sys, csv, io, re, json, pathlib, collections
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"

def read(fn):
    b = (SRC / fn).read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try: t = b.decode(enc); break
        except Exception: pass
    return list(csv.DictReader(io.StringIO(t)))

SIDO = {"서울": "서울특별시", "서울시": "서울특별시", "서울특별시": "서울특별시", "부산": "부산광역시", "부산광역시": "부산광역시", "대구": "대구광역시", "대구광역시": "대구광역시", "인천": "인천광역시", "인천광역시": "인천광역시",
        "광주": "광주광역시", "광주광역시": "광주광역시", "대전": "대전광역시", "대전광역시": "대전광역시", "울산": "울산광역시", "울산광역시": "울산광역시", "세종": "세종특별자치시", "세종특별자치시": "세종특별자치시",
        "경기": "경기도", "경기도": "경기도", "강원": "강원특별자치도", "강원도": "강원특별자치도", "강원특별자치도": "강원특별자치도", "충북": "충청북도", "충청북도": "충청북도", "충남": "충청남도", "충청남도": "충청남도",
        "전북": "전북특별자치도", "전라북도": "전북특별자치도", "전북특별자치도": "전북특별자치도", "전남": "전라남도", "전라남도": "전라남도", "경북": "경상북도", "경상북도": "경상북도", "경남": "경상남도", "경상남도": "경상남도",
        "제주": "제주특별자치도", "제주도": "제주특별자치도", "제주특별자치도": "제주특별자치도"}

def parse_addr(a):
    a = (a or "").strip().replace('"', "")
    if not a: return "", ""
    p = a.split()
    sido = SIDO.get(p[0], "")
    if not sido: return "", ""
    sg = p[1] if len(p) > 1 else ""
    if sg and not re.search(r"[시군구]$", sg): sg = ""
    return sido, sg

def num(x):
    x = (x or "").strip()
    try: return float(x) if "." in x else int(x)
    except Exception: return None

def norm_name(s): return re.sub(r"[\s()㈜（）주식회사농업회사법인영농조합법인]", "", s or "")

def main():
    prods, seen = [], collections.Counter()
    for r in read("sool.bin"):
        name = r["제품명"].strip()
        if not name: continue
        abv = [v for v in (num(r["알콜도수1"]), num(r["알콜도수2"]), num(r["알콜도수3"])) if v is not None]
        vol = [v for v in (num(r["용량1"]), num(r["용량2"]), num(r["용량3"])) if v is not None]
        t1 = r["성분1"].strip(); t2 = r["성분2"].strip()
        typ = {"탁주(고도)": "탁주", "탁주(저도)": "탁주", "약주": "약주", "증류주": "증류주", "과실주": "과실주", "리큐르": "리큐르"}.get(t1, "")
        if not typ or not abv: continue
        sido, sg = parse_addr(r["양조장주소"])
        prods.append(dict(name=name, intro=r["제품소개"].strip(), abv=abv, vol=vol, type=typ, sub=("청주" if t2 == "청주" else ""), tag=r["특이사항"].strip(), feat=r["특징"].strip(),
                          brewery=r["양조장"].strip(), addr=r["양조장주소"].strip().replace('"', ""), sido=sido, sg=sg, home=r["홈페이지주소"].strip(), award=r["수상내역"].strip()))
    # 로컬: 동명 제품 구분용 순번
    for p in prods:
        seen[p["name"]] += 1
    br = {}
    for p in prods:
        if not p["brewery"]: continue
        b = br.setdefault(p["brewery"], dict(name=p["brewery"], addr=p["addr"], sido=p["sido"], sg=p["sg"], home=p["home"], tour=None, visit="", reserve="", types=[], valid=""))
        if p["type"] not in b["types"]: b["types"].append(p["type"])
        if not b["addr"] and p["addr"]: b.update(addr=p["addr"], sido=p["sido"], sg=p["sg"])
    # 찾아가는 양조장
    idx = {norm_name(k): k for k in br}
    for r in read("brewery.bin"):
        nm = r["상호명"].strip(); k = idx.get(norm_name(nm))
        if not k:
            sido, sg = parse_addr(r["주소"])
            br[nm] = dict(name=nm, addr=r["주소"].strip(), sido=sido, sg=sg, home=r["홈페이지"].strip(), tour=None, visit="", reserve="", types=[x.strip() for x in r["주종"].split(",") if x.strip()], valid="")
            k = nm; idx[norm_name(nm)] = nm
        b = br[k]; b.update(visit=r["양조장상시방문가능여부"].strip(), reserve=r["양조장예약방문가능여부"].strip(), valid=r["양조장선정유효기간년도"].strip(), visit_program=True)
    for r in read("soolexp.bin"):
        nm = r["양조장명"].strip(); k = idx.get(norm_name(nm))
        if not k:
            sido, sg = parse_addr(r["양조장주소"])
            br[nm] = dict(name=nm, addr=r["양조장주소"].strip(), sido=sido, sg=sg, home=r["홈페이지"].strip(), tour=None, visit="", reserve="", types=[x.strip() for x in r["주종"].split(",") if x.strip()], valid="")
            k = nm; idx[norm_name(nm)] = nm
        b = br[k]; b.setdefault("tours", []).append(dict(prog=r["체험프로그램명"].strip(), place=r["장소"].strip(), desc=r["내용"].strip(), time=r["소요시간"].strip(), fee=num(r["투어비용(원)"]), phone=r["연락처"].strip()))
        b["visit"] = b["visit"] or r["상시방문가능여부"].strip(); b["reserve"] = b["reserve"] or r["예약방문가능여부"].strip()
    brs = sorted(br.values(), key=lambda b: b["name"])
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "products.json").write_text(json.dumps(prods, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (ROOT / "data" / "breweries.json").write_text(json.dumps(brs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("제품", len(prods), "양조장", len(brs), "투어보유", sum(1 for b in brs if b.get("tours")), "찾아가는양조장", sum(1 for b in brs if b.get("valid")), "지역확인", sum(1 for p in prods if p["sido"]))

if __name__ == "__main__":
    main()
