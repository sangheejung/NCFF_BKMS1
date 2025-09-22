from typing import Union, Tuple
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import re
import numpy as np
import pandas as pd
import utils


class Filing:
    def __init__(self, db_row: Union[pd.DataFrame, pd.Series]):
        self._raw_row = db_row.astype(str)
        self.yf_code = self._init_code()
        self.corp_name = self._init_corp_name()
        self.report_cat = self._init_report_cat()
        self.report_new = self._init_report_new()
        self.report_info = self._init_report_info()
        self.report_time = self._init_adjusted_time()

    def _init_code(self):
        zero_leading_code = f"{int(self._raw_row['stock_code']):06d}"
        code_suffixes = {'Y': '.KS', # kospi 
                         'K': '.KQ'} # kosdaq
        yf_code = zero_leading_code + code_suffixes[self._raw_row['corp_cls']]
        return yf_code
    
    def _init_corp_name(self):
        return self._raw_row['corp_name']
    
    def _init_report_cat(self):
        return self._raw_row['report_cat']
    
    def _init_report_info(self):
        return self._raw_row['report_info']
    
    def _init_adjusted_time(self):
        hm = self._raw_row['report_hm']

        if hm == "nan":
            # 일단 장 종료 후 공시된 것으로 일괄적으로 가정해두자.
            report_time = self._raw_row['report_date'] + ' ' + "15:30"
            report_time = datetime.strptime(report_time, '%Y%m%d %H:%M') + timedelta(days=1)
            report_time = report_time.replace(hour=9, minute=0)
        elif hm == "after":
            report_time = self._raw_row['report_date'] + ' ' + "15:30"
            report_time = datetime.strptime(report_time, '%Y%m%d %H:%M') + timedelta(days=1)
            report_time = report_time.replace(hour=9, minute=0)
        elif hm == "before":
            report_time = self._raw_row['report_date'] + ' ' + "09:00"
            report_time = datetime.strptime(report_time, '%Y%m%d %H:%M')
        else:
            # data validation check : regex
            assert re.match(r'^(0[0-9]|1[0-9]|2[0-3]):[0-5][0-9]$', hm), f"report_hm이 유효한 시간형식이 아닙니다 ({hm})"
            report_time = self._raw_row['report_date'] + ' ' + hm
            report_time = datetime.strptime(report_time, '%Y%m%d %H:%M')

        # make timezone aware
        timezone = ZoneInfo("Asia/Seoul")
        report_time = report_time.replace(tzinfo=timezone)

        return report_time
        
    def _init_report_new(self):
        return self._raw_row['report_new']
    

class RealtimeVolatility:
    def __init__(self, file: Filing) -> None:
        timezone = ZoneInfo("Asia/Seoul")
        assert file.report_time > datetime.now(tz=timezone) - timedelta(days=30), \
            f"Too old (more than 1 month) report. Unable to analyze realtime volatility."
        self._file = file

    def volatility_percentile_and_median_multiple(self, current_datetime: datetime = None) -> Tuple[float, float]:
        if current_datetime:
            if current_datetime < self._file.report_time:
                percentile = 0
                median_multiple = 0
                return percentile, median_multiple
        else:
            timezone = ZoneInfo("Asia/Seoul")
            current_datetime = datetime.now(tz=timezone)
        
        # get yahoo finance data
        data_before_after = utils.yf_download_custom(
            tickers=self._file.yf_code,
            end=current_datetime,
            interval="2m"
        )
        volume_before_after = data_before_after["Volume"]
        volume_before = volume_before_after[volume_before_after.index < self._file.report_time][1:]
        volume_after = volume_before_after[volume_before_after.index >= self._file.report_time]
        volume_after_sum = volume_after.sum()
        
        if volume_after_sum > 0:
            # construct distribution
            volume_after_dist = utils.time_window_resample(volume_after, 2)
            window = len(volume_after_dist)
            volume_before_dist = utils.time_window_resample(volume_before, 2)
            volume_before_dist = volume_before_dist.rolling(window).sum()[window-1::window]
            
            # calculate percentile
            count = np.searchsorted(volume_before_dist.sort_values(), volume_after_sum)
            percentile = count / len(volume_before_dist)
            # calculate median multiple
            median = np.median(volume_before_dist)
            median_multiple = volume_after_sum / median
        else:
            percentile = 0
            median_multiple = 0

        return percentile, median_multiple

    # def volume_after_report(self, current_datetime: datetime = None) -> Tuple[int, int]:
    #     if current_datetime:
    #         assert current_datetime > self._file.report_time, \
    #             f"`current_time` must be after the report time."
    #     else:
    #         timezone = ZoneInfo("Asia/Seoul")
    #         current_datetime = datetime.now(tz=timezone)
        
    #     data_after_report = yf_download_custom(
    #         tickers=self._file.yf_code,
    #         start=self._file.report_time,
    #         end=current_datetime,
    #         interval="2m"
    #     )

    #     volume = data_after_report["Volume"].sum()
    #     view_window = len(data_after_report["Volume"]) * 2

    #     return volume, view_window
    
    # def volume_distribution_before_report(self, view_window) -> pd.Series:
    #     data_before_report = yf_download_custom(
    #         tickers=self._file.yf_code,
    #         end=self._file.report_time,
    #         interval="2m"
    #     )
    #     volume_2min = data_before_report["Volume"]
    #     volume_2min = time_window_resample(volume_2min, 2)
    #     volume_view_window = volume_2min.rolling(window=view_window).sum()[view_window-1::view_window]
    #     # volume_time_window = RealtimeVolatility.time_window_resample(volume_2min, view_window)
    #     return volume_view_window
    
    # def volatility(self, current_datetime: datetime = None) -> float:
    #     volume, time_window = self.volume_after_report(current_datetime)
    #     dist = self.volume_distribution_before_report(time_window)

    #     count = np.searchsorted(dist.sort_values(), volume)
    #     percentiles = count / len(dist)
    #     return percentiles
    
    # def is_volatile(self, volatility_cut: Union[float, int], current_datetime: datetime = None) -> bool:
    #     """
    #     volatility_cut (float or integer) : 백분위수 커트라인. 0~100 사이의 값
    #     """
    #     assert 0 <= volatility_cut <= 100, "`cut_percentile`은 0과 100 사이의 값이어야 합니다."
    #     volume, time_window = self.volume_after_report(current_datetime)
    #     dist = self.volume_distribution_before_report(time_window)

    #     cut_percentile = np.percentile(dist, volatility_cut)
    #     # print(cut_percentile)
    #     return volume > cut_percentile


class HistoricalVolatility:
    def __init__(self, file: Filing) -> None:
        timezone = ZoneInfo("Asia/Seoul")
        assert file.report_time < datetime.now(tz=timezone) - timedelta(days=2), \
            f"Too new (less than 2 days) report. Unable to analyze historical volatility."
        
        self._file = file
    
    def volume_after_report(self):
        data_after_report = utils.yf_download_custom(
            tickers=self._file.yf_code,
            start=self._file.report_time,
            end=utils.get_next_n_business_day(self._file.report_time, n=3)
        )
        volume_2day = data_after_report["Volume"][:2].mean()
        return volume_2day
    
    def volume_distribution_before_report(self, ref_period_days: int = 60) -> pd.Series:
        data_before_report = utils.yf_download_custom(
            tickers=self._file.yf_code,
            start=self._file.report_time - timedelta(days=ref_period_days),
            end=self._file.report_time
        )
        volume = data_before_report["Volume"]
        # 영업일인데도 거래량이 없어서 기록되지 못한 경우가 있을 수 있는데, 일단은 skip
        # 엄밀하게는, 영업일이라면 volume = 0으로 채워줘야 한다. (만약 yf에서 자체적으로 채워서 데이터를 준다면 문제없음)
        return volume
    
    def volatility(self, ref_period_days: int = 60):
        volume = self.volume_after_report()
        dist = self.volume_distribution_before_report(ref_period_days)

        count = np.searchsorted(dist.sort_values(), volume)
        percentiles = count / len(dist)
        return percentiles
    
    def is_volatile(self, volatility_cut: Union[float, int]):
        """
        volatility_cut (float or integer) : 0~100 사이의 값
        """
        assert 0 <= volatility_cut <= 100, "`cut_percentile`은 0과 100 사이의 값이어야 합니다."
        volume = self.volume_after_report()
        dist = self.volume_distribution_before_report()
        cut_percentile = np.percentile(dist, volatility_cut)
        print(cut_percentile)
        return volume > cut_percentile
