import os
import sys
from typing import Union
from datetime import date, datetime, timedelta
import time
import psycopg2
from sqlalchemy import create_engine
import yfinance as yf
import pandas as pd

# Disable
def blockPrint():
    sys.stdout = open(os.devnull, 'w')

# Restore
def enablePrint():
    sys.stdout = sys.__stdout__

def get_table_from_db(table_name: str, limit: int = None) -> pd.DataFrame:
    did = False
    for _ in range(2):  # try twice
        # PostgreSQL 연결
        connection_info = "host=147.47.200.145 dbname=teamdb5 user=team5 password=4gsds5 port=34543 connect_timeout=3"
        conn = psycopg2.connect(connection_info)

        try:
            # 테이블을 Pandas.Dataframe으로 추출
            query = f"SELECT * FROM {table_name}"
            if limit:
                assert type(limit) == int, "The parameter `limit` should be integer."
                query += f" limit {limit}"
            df = pd.read_sql(query, conn)
            did = True
            time.sleep(0.5)

        except psycopg2.Error as e:
            # 데이터베이스 에러 처리
            print("DB error: ", e)
            time.sleep(0.5)
            
        finally:
            # 데이터베이스 연결 해제 필수!!
            conn.close()
            time.sleep(0.5)
        
        if did: break
    
    return df

def write_table_to_db(table_name: str, df: pd.DataFrame, dtypes_dict: dict, replace: bool = True) -> int:
    did = False
    for _ in range(2):  # try twice
        try:
            # SQLAlchemy 엔진 생성
            engine = create_engine('postgresql://team5:4gsds5@147.47.200.145:34543/teamdb5')
            if replace:
                cnt_updated_row = df.to_sql(table_name, engine, if_exists='replace', index=False, dtype=dtypes_dict)
            else:
                cnt_updated_row = df.to_sql(table_name, engine, if_exists='append', index=False, dtype=dtypes_dict)
            did = True
            time.sleep(0.5)
        except psycopg2.Error as e:
            # 데이터베이스 에러 처리
            print("DB error: ", e)
            time.sleep(0.5)
        finally:
            # 데이터베이스 연결 해제 필수!!
            engine.dispose()
            time.sleep(0.5)
        
        if did: break
    return cnt_updated_row


def yf_download_custom(*args, **kwargs):
    # 1분 단위 조회 금지!
    if "interval" in kwargs:
        lookupable_period_day = {
            # "1m" : 30, 
            "2m" : 60, 
            "5m" : 60, 
            "15m" : 60, 
            "30m" : 60, 
            "60m" : 730, 
            "90m" : 60, 
            "1h" : 730, 
            "1d" : 10000, 
            "5d" : 10000, 
            "1wk" : 10000, 
            "1mo" : 10000, 
            "3mo" : 10000, 
            }
        assert kwargs["interval"] in lookupable_period_day, \
            f"`interval` option must be one of {list(lookupable_period_day.keys())}"
        
        lookupable_period_day = lookupable_period_day[kwargs["interval"]]
        lookupable_period_day = timedelta(lookupable_period_day)
        if "start" in kwargs:
            if kwargs["start"].date() < datetime.now().date() - lookupable_period_day:
                kwargs["start"] = datetime.now().date() - lookupable_period_day + timedelta(days=1)
        else:
            kwargs["start"] = datetime.now().date() - lookupable_period_day + timedelta(days=1)

    if "progress" not in kwargs:
        kwargs["progress"] = False
    
    yf_data = yf.download(*args, **kwargs)
    if len(yf_data.index) == 0:
        raise EOFError("yfinance download failed")

    return yf_data

BUSINESS_DATES = pd.Series(yf_download_custom("005930.KS").index).apply(lambda dt:dt.date())

def get_previous_business_days(fromdate: Union[datetime, date], todate: Union[datetime, date]) -> pd.Series:
    # input data type validation : must be datetime.datetime or datetime.date
    if (type(fromdate) == datetime) or (type(fromdate) == pd.Timestamp):
        fromdate = fromdate.date()
    else:
        assert type(fromdate) == date
    if (type(todate) == datetime) or (type(todate) == pd.Timestamp):
        todate = todate.date()
    else:
        assert type(todate) == date
    
    previous_business_days = BUSINESS_DATES[(BUSINESS_DATES >= fromdate) & (BUSINESS_DATES <= todate)]
    return previous_business_days

def get_previous_n_business_day(datetime: datetime, n: int) -> date:
    previous_business_days = BUSINESS_DATES[BUSINESS_DATES < datetime.date()]
    assert n > 0
    previous_n_business_day = previous_business_days.iloc[-n]
    return previous_n_business_day

def get_next_n_business_day(datetime: datetime, n: int) -> date:
    next_business_days = BUSINESS_DATES[BUSINESS_DATES > datetime.date()]
    assert n > 0
    next_n_business_day = next_business_days.iloc[n-1]
    return next_n_business_day

def time_window_resample(historical_volume: pd.Series, time_window_minutes: int) -> pd.Series:
    """
    Params
    - ref_period (timedelta) : reference period, historical volatility 를 어느 기간동안 고려할건지
    """
    time_window_minutes = f"{time_window_minutes}min"
    # 시간간격으로 나누기
    distribution = historical_volume.resample(time_window_minutes).sum()
    # 필터링 (09시~15시30분 only)
    market_open = pd.to_datetime('09:00:00').time()
    market_close = pd.to_datetime('15:30:00').time()
    filter_opening_hours = (distribution.index.time >= market_open) & (distribution.index.time < market_close)
    distribution = distribution[filter_opening_hours]
    # 필터링 (영업일)
    fromdate = distribution.index[0]
    todate = distribution.index[-1]
    business_days = get_previous_business_days(fromdate=fromdate, todate=todate)
    filter_business_days = distribution.index.to_series().dt.date.isin(business_days)
    distribution = distribution[filter_business_days]
    return distribution
