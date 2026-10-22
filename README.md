# 우아전통주 (wooasool.wooahouse.com)
한국농수산식품유통공사 전통주정보·찾아가는 양조장·체험 프로그램 공공데이터 기반 정적 사이트(약 2,000페이지).
- 원본 CSV(공공데이터포털 15048755/15048756/15089109) → `python scripts/build_data.py <원본폴더>` → `data/products.json`, `data/breweries.json`(커밋됨)
- 빌드: `python scripts/build_site.py` → `_site/`, 검증: `python scripts/check_site.py`
- 원본 다운로드: 루트 `_pubdata_dl.py <pk> <저장경로>` (data.go.kr 파일데이터), `_pubdata_find.py`로 데이터셋 검색
- 주류 콘텐츠: 애드센스 제한 콘텐츠 가능성 있음(음주 경고 문구 포함)
