-- 🍀 회원이 등록한 연구실이 속한 학과를 공개 정보로 등록하고, 회원 등록 연구실을 연결 (2026-12-30)
-- 담긴 것: 성균관대학교 화학공학부 35곳 · 서강대학교 화학과 17곳 · 숭실대학교 전자정보공학부 29곳 = 81곳
-- 원본 자료: data/clover-labs/member-depts-2026-12.json
--
--  ① 학과 연구실을 운영자 등록 연구실로 넣는다. 같은 학교 + 같은 교수님이 이미 운영자 등록에 있으면 건너뛴다.
--  ② 회원이 등록한 연구실 중 학교와 교수님이 같은 곳은 클로버·한줄평·소속·신고를 새 연구실로 옮기고 예전 줄을 지운다.
--     번호와 등록일이 새로 바뀌어, 어느 연구실이 회원 등록이었는지 화면에서 구분되지 않는다.
--  클로버 공개 기준(6명)은 그대로다. 여러 번 실행해도 안전하다. 문제가 있으면 전체가 취소된다.

begin;

create temp table _seed on commit drop as
select public.clover_canon_univ(t.univ) as univ, t.dept, t.name, t.topic, t.prof, t.homepage, t.source_url
from (values
  ('성균관대학교', '화학공학부', '권석준 연구실', '화학공정·소재 모델링, 반도체 소재·공정, 나노포토닉스'::text, '권석준', 'https://sites.google.com/view/spmdl/home'::text, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '권영돈 연구실', '고분자 유변학, 점탄성 유동 해석', '권영돈', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김덕준 연구실', '연료전지용 고분자 전해질 막, 이차전지용 고체 전해질', '김덕준', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김동환 연구실', '바이오 소자 표면, 현장 진단 검출', '김동환', 'https://www.bsel.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김명준 연구실', '반도체 금속 배선, 반도체 패키징, 전해도금', '김명준', 'https://sites.google.com/view/mjkim-lab/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김수찬 연구실', '기능성 고분자, 전고체 배터리', '김수찬', 'https://sites.google.com/view/kimresearchgroup', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김재윤 연구실', '나노재료, 생체재료, 약물전달, 면역치료', '김재윤', 'https://sites.google.com/site/jaeyunkimlab/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김정규 연구실', '태양광 수소, 전기화학 촉매, 반도체 나노소재', '김정규', 'https://sites.google.com/view/endl', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김종욱 연구실', null, '김종욱', 'https://sites.google.com/view/jongukkim', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김지민 연구실', null, '김지민', 'https://sites.google.com/view/limes-lab/home', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김지용 연구실', '공정 설계·최적화, 인공지능, 신재생에너지', '김지용', 'https://sites.google.com/view/ipsekimgroup', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김진웅 연구실', '콜로이드 소재, 미세유체공학, 스마트 나노유체', '김진웅', 'http://abml.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '김태일 연구실', '바이오전자소자, 유연소자, 나노공정', '김태일', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '박성준 연구실', '액체금속 기능성 소재, 유연 전자소자, 유기 반도체 고분자', '박성준', 'https://sungjunepark.wixsite.com/website', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '박재형 연구실', '나노의약품, 생체적합성 고분자, 유전자 전달체', '박재형', 'https://bmrlab.net/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '박호석 연구실', '2차원·탄소 나노소재, 이차전지, 슈퍼커패시터, 전기촉매', '박호석', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '방석호 연구실', '조직공학, 생분해성 고분자, 약물·유전자 전달', '방석호', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '방창현 연구실', '지능형 고분자, 신축성 전자소자, 생체모사 점착제', '방창현', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '배종욱 연구실', 'C1 화학, 바이오매스 전환, 불균일 촉매', '배종욱', 'http://ceel.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '배진영 연구실', '전자 잉크·페이스트, 유기·고분자 재료 합성', '배진영', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '양우석 연구실', '광전기화학, 수소 생산, 태양에너지, CO2 포집', '양우석', 'https://wooseokyang.wixsite.com/noel', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '엄숭호 연구실', '핵산 나노공학, 자연모사 생체재료', '엄숭호', 'https://abme.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '유필진 연구실', '나노구조화, 나노입자 자기조립, 이차전지 소재, 전기촉매', '유필진', 'https://www.nmndl.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '이동엽 연구실', '시스템생명공학, 합성생물학, 디지털트윈', '이동엽', 'http://pdse.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '이동현 연구실', '유동층 공학, 탄소나노튜브 합성', '이동현', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '이상욱 연구실', '전산재료과학, 전기화학 촉매, 고체전해질', '이상욱', 'http://cmschem.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '이성주 연구실', '차세대 반도체 소자, 극박막 나노소재', '이성주', 'https://sites.google.com/view/skku-ndtl/home', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '이준엽 연구실', '유기발광소자(OLED) 발광 소재', '이준엽', 'http://oled.skku.edu/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '정찬화 연구실', '연료전지, 이차전지, 도금, 전기화학 센서', '정찬화', 'http://ecs.skku.ac.kr/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '조새벽 연구실', '전자재료 광물리화학, 분자분광학', '조새벽', 'http://mo.re.kr/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '조성민 연구실', '유연 OLED, 원자층증착, 투명전극', '조성민', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '조수연 연구실', '화학·생물 센서, 분자인식, AI 신호 분석', '조수연', 'https://www.sycholab.com/', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '조슈아잭맨 연구실', '바이오센서, 지질 나노입자, 계면과학', '조슈아잭맨', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '나노공정연구실', '플라즈마 공정·진단, OLED 공정, 양자점 발광소자', '채희엽', 'https://npl.skku.edu/npl/professor.do', 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('성균관대학교', '화학공학부', '최우석 연구실', '단백질 리폴딩, 생물무기질화, 바이오센서', '최우석', null, 'https://enc.skku.edu/enc/faculty_chemical.do'),
  ('서강대학교', '화학과', '동방선 연구실', '유기합성, 전이금속 촉매, 광화학', '동방선', 'https://dongbangsun.wixsite.com/chem', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '문봉진 연구실', '유기합성, 고분자 합성', '문봉진', 'https://moonsorglab.wixsite.com/moon', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '박준우 연구실', '물리화학, 나노화학, 계면화학', '박준우', 'https://sites.google.com/view/jplab', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '서원석 연구실', '무기화학, 나노화학', '서원석', 'http://nanochem.sogang.ac.kr/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '성봉준 연구실', '물리화학, 계산화학', '성봉준', 'http://nanobiocom.sogang.ac.kr/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '바이오계면연구소', '고분자 및 생체재료, 계면화학', '신관우', 'https://sites.google.com/view/biologicalinterfaceslab/members/kwanwoo-shin', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '신운섭 연구실', '분석화학, 전기화학, 생무기화학', '신운섭', 'https://sc.sogang.ac.kr/sgbnel/2130.html', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '오한빈 연구실', '물리화학, 분자동력학, 질량분석학', '오한빈', 'https://hanbinoh.sogang.ac.kr/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '옥강민 연구실', '무기화학, 고체화학, 유기금속화학', '옥강민', 'http://inorgchem.sogang.ac.kr/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '이덕형 연구실', '유기화학, 유기합성', '이덕형', 'http://orglab.sogang.ac.kr/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '이원구 연구실', '유기화학, 유기합성', '이원구', 'http://aziridine.sogang.ac.kr/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '이현수 연구실', '생화학, 단백질화학', '이현수', 'http://proteinchem.sogang.ac.kr/proteinchem/index.html', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '장지현 연구실', '이차전지, 전기화학, 분석화학', '장지현', 'https://lees.sogang.ac.kr/bbs/board.php?bo_table=sub8_1', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '정근홍 연구실', '물리화학, 양자화학, 인공지능 활용', '정근홍', 'https://stalwart-cassata-0d784a.netlify.app/', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '조규봉 연구실', '생화학, DNA 분석', '조규봉', 'https://singlecell.sogang.ac.kr/member.php', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '한서정 연구실', '유기화학, 유기합성, 의약화학', '한서정', 'https://seojunghanlab.wixsite.com/han-lab/professor', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('서강대학교', '화학과', '홍영현 연구실', '생무기화학, 광촉매화학', '홍영현', 'https://sites.google.com/view/bclcs', 'https://chemistry.sogang.ac.kr/chemistry/10580/subview.do'),
  ('숭실대학교', '전자정보공학부', '영상이해 연구실', '의료 영상, 컴퓨터비전, 운행 로봇', '김동성', 'http://image.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'RF 시스템 및 안테나 연구실', '안테나, RF 시스템, 캘리브레이션, 알고리즘', '김솔', 'https://sites.google.com/view/rfa-lab', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '네트워크 연구실 (DCNLAB)', 'NFV, 클라우드, 이동통신 네트워크', '김영한', 'http://dcnlab.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '무선통신시스템 연구실 (WCSYS Lab)', '무선통신 및 광통신 시스템', '김종훈', null, 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '혼성신호시스템 연구실', '혼성신호 및 RF 회로 설계, 저전력 회로 설계', '문용', 'https://sites.google.com/view/msslab', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '스마트 네트워킹 시스템 연구실 (SNSLab)', '유/무선 네트워크, 머신러닝, 보안', '박민호', 'http://sns.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '지능형 마이크로웨이브 시스템 연구실 (IMS Lab)', 'RF 및 mmWave 집적회로 및 시스템', '박창근', 'http://imsl.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '통신및지능처리연구실 (CIP)', '이동통신, 통신신호처리', '신요안', 'http://www.ssu.ac.kr/web/cip', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '신경공학연구실', '생체신호, 레이더, 신호처리', '신현출', 'http://nspl.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '통신망 설계 및 분석 연구실', '미래 네트워크 기술, 클라우드 컴퓨팅, 자율주행', '유명식', 'http://anda.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'SoC 연구실', '자동차 반도체, 전력/배터리 반도체, 저전력 반도체', '이성수', 'https://soc.ssu.ac.kr/', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'ISAC Lab (지능형 시스템·컴퓨터 구조)', '컴퓨터구조, 메모리 시스템, AI 반도체', '이영서', 'https://sites.google.com/view/isac-ssu', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '통신신호처리연구실 (CSP)', '통신신호처리, 인지무선통신, 지능알고리즘', '이원철', 'http://www.icrc.re.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '정보저장 및 통신연구실', '채널코딩, 스토리지 시스템, 통신시스템', '이재진', 'http://coding.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '지능형 무선 기술 연구실', '통신이론, 통신신호처리', '이종호', 'https://sites.google.com/site/wirelesscommnet/', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'DSD 시스템 연구실', '채널 코덱 설계, 온칩 네트워크, 3D 그래픽 프로세서', '이찬호', 'http://design.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'MEDIS Lab (메타물질·디스플레이·센서)', '메타물질, 디스플레이 회로, 반도체·OLED 소자', '이호진', 'http://idsl.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '전송보상연구실 (TCLab)', '디지털·통계·통신 신호처리, AI 및 ML 응용', '임성빈', 'http://tclab.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '무선네트워크연구실 (WINET)', '이동 및 무선 네트워크', '정윤원', 'http://winet.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '영상처리연구실 (VIPL)', '영상신호처리, 딥러닝 기반 영상 복원', '홍민철', 'http://www.vipl.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '전파공학연구실 (SEMAG)', '전파공학, 레이다, 초고주파/밀리미터파 디바이스', '홍순기', 'http://www.semag.org', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'AIDL (집적회로 시스템 설계)', '아날로그/혼성신호 집적회로 및 시스템 설계', '황영하', 'https://sites.google.com/view/youngha-aidl', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '마이크로파 및 레이더 기술 연구소 (MERIT Lab)', '위성·항공·차량용 레이다, 마이크로파 분석', '김철기', 'https://sites.google.com/view/meritssu', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '차세대연결기술연구실 (ABG Lab)', '안테나, RF 시스템, 차세대 통신 시스템', '안병권', 'https://abglab.co.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'Hyperconnectivity Lab (HyperX)', 'AI 기반 통신, 6G 통신, 위성통신', '정동현', 'https://hyperx.ssu.ac.kr', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'Scalable AI Lab', '인공지능, 대형모델, 자율주행', '최혜송', 'https://sailabhomepage.github.io/SAILab/index.html', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '통합정보 및 지능형 영상 연구실 (4ILab)', '인공지능, 멀티모달, 영상처리, 의료데이터처리', '한요섭', 'https://4ilab-ssu.github.io/', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', 'Wireless INnovation LAB (WINLAB)', '차세대 무선통신 (6G, 양자통신)', '전홍배', 'https://sites.google.com/view/winlab-hbjeon/', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php'),
  ('숭실대학교', '전자정보공학부', '인간중심 로봇지능 연구실 (HuBot Lab)', '휴머노이드 로봇, 로봇 인지, 로봇학습', '정동휘', 'https://hubot-lab.github.io/', 'http://infocom.ssu.ac.kr/kor/graduateSchool/0302.php')
) as t(univ, dept, name, topic, prof, homepage, source_url);

-- 옮길 회원 등록 연구실. 학교·학과·교수님이 같으면 한 줄만 둘 수 있어서, 새 줄을 넣기 전에 예전 줄의 성함을 비워 둔다
create temp table _old on commit drop as
select m.id as old_id, s.univ, s.prof
  from public.clover_labs m join _seed s on s.univ = m.univ and public.clover_norm_prof(s.prof) = public.clover_norm_prof(m.prof)
 where m.source = 'member' and not m.hidden;
update public.clover_labs set prof = null where id in (select old_id from _old);

insert into public.clover_labs (univ, dept, name, topic, prof, source, homepage, source_url, collected_at, created_by)
select t.univ, t.dept, t.name, t.topic, t.prof, 'admin', t.homepage, t.source_url, date '2026-12-30', null
from _seed t
where not exists (select 1 from public.clover_labs x
  where x.source = 'admin'
    and lower(regexp_replace(x.univ,'\s','','g')) = lower(regexp_replace(t.univ,'\s','','g'))
    and public.clover_norm_prof(x.prof) = public.clover_norm_prof(t.prof));

do $$
declare r record; n bigint;
begin
  for r in
    select o.old_id, min(a.id) as new_id, count(a.id) as cnt
      from _old o
      left join public.clover_labs a on a.source = 'admin' and not a.hidden
       and a.univ = o.univ and public.clover_norm_prof(a.prof) = public.clover_norm_prof(o.prof)
     group by o.old_id
  loop
    if r.cnt <> 1 then raise exception '연구실 %: 짝이 하나가 아니에요', r.old_id; end if;
    update public.clover_votes    set lab_id = r.new_id where lab_id = r.old_id;
    update public.clover_comments set lab_id = r.new_id where lab_id = r.old_id;
    update public.clover_members  set lab_id = r.new_id where lab_id = r.old_id;
    update public.clover_reports  set lab_id = r.new_id where lab_id = r.old_id;
    select (select count(*) from public.clover_votes where lab_id = r.old_id)
         + (select count(*) from public.clover_comments where lab_id = r.old_id)
         + (select count(*) from public.clover_members where lab_id = r.old_id)
         + (select count(*) from public.clover_reports where lab_id = r.old_id) into n;
    if n <> 0 then raise exception '연구실 %: 옮기지 못한 기록이 있어요', r.old_id; end if;
    delete from public.clover_labs where id = r.old_id and source = 'member';
  end loop;
end $$;

commit;

-- 확인: 남은 회원 등록 연구실
select id, univ, dept, prof from public.clover_labs where source = 'member' order by id;
