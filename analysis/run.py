from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
import pandas as pd
import utils
import simulate


vola_hist = utils.get_table_from_db("volatility_history")
vola_hist_groupby = vola_hist.drop(labels='report_no', axis='columns').groupby(['report_new', 'report_info'])

aggregators = ['mean', 'count']
aggregators += [
    (f'>= {p}', lambda vol, cut=p : f"{(vol >= cut).sum() / vol.count() * 100:.1f}") for p in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1]
]
sort_by = 'count'
analysis = vola_hist_groupby.agg(aggregators).sort_values(by=['report_new', ('volatility', sort_by)], ascending=False)
analysis = analysis.astype(float)

domain_knowledge = pd.read_csv(
    filepath_or_buffer="domain_knowledge.csv",
    index_col=[0,1],
    header=[0,1],
)

# 포함1
tmp = analysis[analysis[('volatility', 'count')] >= 10]
tmp = tmp[tmp[('volatility', '>= 1')] > 10]
contained1 = list(tmp.index)
# 배제1
tmp = analysis[analysis[('volatility', 'count')] >= 10]
tmp = tmp[tmp[('volatility', '>= 1')] <= 10]
excluded1 = tmp[tmp[('volatility', 'mean')] < 0.488]
excluded1 = list(excluded1.index)
# 배제2
tmp = list(domain_knowledge.loc[[pd.IndexSlice['*신규']]].index)
excluded2 = [('신규', i) for _, i in tmp]
# 포함2
tmp = list(domain_knowledge.loc[[pd.IndexSlice['#기재정정']]].index)
contained2 = [('기재정정', i) for _, i in tmp]
# 포함배제
contained = contained1 + contained2
excluded = excluded1 + excluded2
# 정리
excluded_new = [(n, i) for n, i in excluded if n == "신규"]
contained_correction = [(n, i) for n, i in contained if n == "기재정정"]

simulate.NoteworthyFilings.excluded_new = excluded_new
simulate.NoteworthyFilings.contained_correction = contained_correction

dates = list(utils.get_previous_business_days(fromdate=date(2023, 5, 26), todate=date(2023, 6, 12)))
times = [(datetime(2000, 1, 1, 9) + timedelta(minutes=10) * i).time() for i in range(6 * 6 + 4)]
for d in dates:
    for t in times:
        pseudo_current_datetime = datetime.combine(date=d, time=t)
        if pseudo_current_datetime < datetime(2023, 6, 2, 9, 5):
            continue
        print("==================================================")
        print(pseudo_current_datetime)
        try:
            sim = simulate.NoteworthyFilings(pseudo_current_datetime, 1)
            sim.select_noteworthy(80)
            sim.upload_to_db(replace=False)
            print("DONE!")
            print("==================================================")
            print()
        except:
            print("FAILED!")
            print("==================================================")
            print()
