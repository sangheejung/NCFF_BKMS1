# Noteworthy Corporate Filing Finder

### BKMS 1, Spring 2023

갑자기 떠오르는 주식 종목에 근거가 있을까? → 공시에 주목할 것!

- Team5_project_final.pdf - 발표자료

- 1차 필터: 공시 종류 별, 과거 공시 history database 구축

    /update - 주기적 DART 공시 확인, DB update

    /analysis/domain_knowledge.csv - 공시 종류 별 통계량 모음 -> 1차 필터


- 2차 필터: 실시간 거래량 비교
    
    /analysis/impact.py - 실시간 공시, 거래량 정보 구조화

    /analysis/simulate.py - 필터 거친 후 주목할 만한 공시 추출

- 다른 기업과 관계가 존재하는 공시의 경우 그래프 데이터베이스 활용

    /rel - 합병, 주식 매수 등 관계 공시 xml 분석 후 저장

- frontend 
    
    /streamlit - 공시, 시장 정보, Graph DB (Neo4j) 시각화