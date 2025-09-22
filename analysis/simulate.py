from typing import List, Union
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import impact
import utils

FILING_HISTORY = utils.get_table_from_db("filing_history")

class NoteworthyFilings:

    excluded_new = []
    contained_correction = []

    def __init__(self, pseudo_current_datetime: datetime = None, tracking_period: int = 1) -> None:
        if pseudo_current_datetime is None:
            self.current_datetime = datetime.now(tz=ZoneInfo("Asia/Seoul"))
            self.candidates = utils.get_table_from_db("filing_updates")
        else:
            self.current_datetime = pseudo_current_datetime.replace(tzinfo=ZoneInfo("Asia/Seoul"))
            self.candidates = NoteworthyFilings.make_pseudo_db_candidate(self.current_datetime, tracking_period)
        self._h_filtered = self._hvola_filter()
        self._noteworthy = None
    
    @classmethod
    def _modify_row_after_before(cls, row):
        if row["report_hm"] == "after":
            report_date_str = str(row["report_date"])
            report_date_datetime = datetime.strptime(report_date_str, "%Y%m%d")
            next_1_business_day_date = utils.get_next_n_business_day(report_date_datetime, 1)
            next_1_business_day_str = next_1_business_day_date.strftime("%Y%m%d")
            row["report_date"] = next_1_business_day_str
            row["report_hm"] = "09:00"
        elif row["report_hm"] == "before":
            row["report_hm"] = "09:00"
        return row
    
    @classmethod
    def _recover_original_datetime(cls, row):
        report_no = row["report_no"]
        original_row = FILING_HISTORY[FILING_HISTORY["report_no"] == report_no]
        row["report_date"] = original_row["report_date"].values[0]
        row["report_hm"] = original_row["report_hm"].values[0]
        return row
    
    @classmethod
    def make_pseudo_db_candidate(cls, pseudo_current_datetime: datetime, tracking_period: int = 1) -> pd.DataFrame:
        if pseudo_current_datetime.tzinfo is None:
            pseudo_current_datetime = pseudo_current_datetime.replace(tzinfo=ZoneInfo("Asia/Seoul"))
        
        db = FILING_HISTORY[FILING_HISTORY["report_hm"] != "nan"]
        db = db.apply(cls._modify_row_after_before, axis="columns")

        # before current datetime
        condition1 = db.apply(lambda r: datetime.strptime(f"{r['report_date']} {r['report_hm']}", "%Y%m%d %H:%M").replace(tzinfo=ZoneInfo("Asia/Seoul")) <= pseudo_current_datetime, axis="columns")
        # after n business day ago
        date_track_from = utils.get_previous_n_business_day(pseudo_current_datetime, tracking_period)
        datetime_track_from = datetime.combine(date=date_track_from, time=pseudo_current_datetime.time())
        condition2 = db.apply(lambda r: datetime.strptime(f"{r['report_date']} {r['report_hm']}", "%Y%m%d %H:%M") > datetime_track_from, axis="columns")

        condition = condition1 & condition2
        return db[condition]

    def _hvola_filter(self) -> pd.DataFrame:
        filter_exclude_new = lambda x: ((x["report_new"], x["report_info"]) not in NoteworthyFilings.excluded_new)
        condition_new = self.candidates.apply(filter_exclude_new, axis="columns")
        filter_contain_correction = lambda x: ((x["report_new"], x["report_info"]) in NoteworthyFilings.contained_correction)
        condition_correction = self.candidates.apply(filter_contain_correction, axis="columns")
        condition = condition_new | condition_correction
        return self.candidates[condition]
    
    def _rvola_filter(self, volatility_cut: Union[float, int] = 80) -> Union[pd.DataFrame, None]:
        """
        volatility_cut (float or integer) : 백분위수 커트라인. 0~100 사이의 값
        """
        filtered = []
        for _, raw_row in self._h_filtered.iterrows():
            file = impact.Filing(raw_row)
            rvola = impact.RealtimeVolatility(file)
            try:
                percentile, median_multiple = rvola.volatility_percentile_and_median_multiple(self.current_datetime)
                is_rvolatile = (percentile * 100) >= volatility_cut
            except EOFError:
                is_rvolatile = False
            if is_rvolatile:
                raw_row['volatility'] = median_multiple
                filtered += [raw_row]
            # break
        if len(filtered) > 0:
            filtered = pd.concat(filtered, axis="columns").T
            filtered["current_datetime"] = self.current_datetime
        else:
            filtered = None
        return filtered
    
    def select_noteworthy(self, volatility_cut: Union[float, int] = 80) -> pd.DataFrame:
        noteworthy = self._rvola_filter(volatility_cut)
        self._noteworthy = noteworthy.apply(NoteworthyFilings._recover_original_datetime, axis="columns")

    def upload_to_db(self, replace: bool) -> int:
        if self._noteworthy is None:
            # no update
            return 0
        else:
            return utils.write_table_to_db(table_name="noteworthy", df=self._noteworthy, dtypes_dict=None, replace=replace)
