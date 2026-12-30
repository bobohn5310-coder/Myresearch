# 연구실 페이지와 논문 자동 수집

- 화면: `index.html` 의 `page-lab` (주소 `#lab-연구실번호`). 연구실 정보와 클로버는 기존 `clover_lab_detail`, 논문 경향은 `data/lab-research/번호.json` 에서 읽는다. DB 변경은 없다.
- 수집: `.github/workflows/collect-lab-papers.yml` 이 매주 월요일 새벽 4시(한국 시간)에 `scripts/collect_lab_papers.py` 를 돌려 결과를 저장한다.
- 교수님 연결: `data/clover-labs/openalex-authors.json`. 동명이인을 피하려고 소속과 분야를 사람이 확인한 연구실만 넣는다. 새 연구실은 여기에 OpenAlex 저자 번호를 추가하면 다음 수집부터 채워진다.
- 세는 논문: 그 학교 소속으로 교신저자이거나 마지막 저자인 논문만. 5년 합계가 아니라 최근 2년 논문이 기준이며, 자료가 적은 연구실은 파일을 만들지 않는다. 이때 화면에는 "정리하고 있어요"가 나온다.
- 주제 분류: `scripts/lab_topics.py` 의 낱말 규칙. 잘못 분류되면 규칙을 고친다.
- 연구 과제: 논문 사사에 적힌 국내 과제번호와 지원기관. 과제명은 NTIS OpenAPI 인증키를 받은 뒤 붙일 예정이다.
- 구성원이 직접 등록한 연구실에는 교수님 이름과 논문 정보를 보여 주지 않는다.
