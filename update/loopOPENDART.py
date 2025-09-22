import json
from datetime import date, datetime, timedelta
import pandas as pd
from urllib.request import urlopen
from pytimekr import pytimekr
import time
from copy import deepcopy
import psycopg2

# XXX: reset update timing?
class loopOPENDART:
    def __init__(self, key):
        self.key=key
        self.conn_info="host=147.47.200.145 dbname=teamdb5 user=team5 password=4gsds5 port=34543 connect_timeout=3"
        self.holidays=set(pytimekr.holidays())
        self.cls=['Y','K']
        self.rpt_cat=['B','I']
        self.filing_updates={'corp_code':[], 'corp_name':[], 'stock_code':[], 'report_cat':[], \
                             'corp_cls':[], 'corp_rank':[], 'report_new':[], 'report_info':[] ,\
                             'report_no':[],'report_date':[],'report_hm':[]}
        self.setToday()
        self.counts={'end': self._getNumclosed(), 'last': [self._nFilings(self.today,'B'),self._nFilings(self.today,'I')]}


    # date Utils
    def checkHoliday(self, date=datetime.now()):
        date_d=datetime.date(date)
        if (date_d in self.holidays or date.weekday()>4):
            return True
        else: return False
    
    def setToday(self):
        self.today=datetime.now()
        lastopen=self.today-timedelta(1)
        while (self.checkHoliday(lastopen)):
            lastopen=lastopen-timedelta(1)
        self.yesterday=lastopen

    # PostgreSQL Utils
    def _doQuery(self, query, rw, date=None):
        did=False
        for i in range(2):    # try two times
            try:
                conn = psycopg2.connect(self.conn_info)
                try:
                    if rw=='r':
                        cnt_yesterday = pd.read_sql(query,conn)
                        cnt_val=cnt_yesterday.values.tolist()
                        if cnt_yesterday.empty:
                            print("No saved info")
                            count_y=[self._nFilings(date,'B'), self._nFilings(date,'I')]
                        elif len(cnt_yesterday)==1:
                            count_y=[[0,0],[0,0]]
                            cat_o=cnt_yesterday[0,0]
                            if cat_o=='B': 
                                cat_x, idx='I', 0
                            else: 
                                cat_x, idx='B', 1
                            print(f"No {cat_x} info")
                            count_y[idx]=cnt_val[0][1:3]
                            count_y[1-idx]=self._nFilings(date,cat_x)
                        else:
                            print("Importing Success")
                            count_y=[cnt_val[0][1:3],cnt_val[1][1:3]]
                    else:
                        cursor = conn.cursor()
                        cursor.execute(query)
                        conn.commit()
                        print('Writing Success')
                    did=True
                    time.sleep(0.5)

                except psycopg2.Error as e:
                    print(f"try{i+1}, Execution Failed")
                    if rw=='r' and i==1: count_y= [self._nFilings(date,'B'),self._nFilings(date,'I')]
                    elif rw=='w':
                        conn.rollback()
                    time.sleep(0.5)
        
                finally:
                    conn.close()
                    time.sleep(0.5)
                
                if did: break

            except psycopg2.OperationalError as o:
                print(f"try {i+1}, Connection Failed")
                if rw=='r' and i==1: count_y= [self._nFilings(date,'B'), self._nFilings(date,'I')]
                time.sleep(0.5)
        
        if rw=='r': return count_y
        else: return None
                

    def _getNumclosed(self):
        if int(datetime.strftime(datetime.now(),'%H%M'))>=1530:
            date=self.today
        else:
            date=self.yesterday
        date_txt=datetime.strftime(date,'%Y-%m-%d')
        query=f'select report_cat, Y_num, K_num from num_closed where stock_date= \'{date_txt}\' order by report_cat;'
        count_y= self._doQuery(query, 'r',date)
        print(count_y)
        return count_y

    def _setNumClosed(self):
        today=datetime.strftime(self.today,'%Y-%m-%d')
        query=f'insert into num_closed (stock_date, report_cat, y_num, k_num) values (\'{today}\' ,\'B\','+ str(self.counts['end'][0][0])+','+str(self.counts['end'][0][1])+\
            f'), (\'{today}\' ,\'I\','+str(self.counts['end'][1][0])+','+str(self.counts['end'][1][1])+');'
        self._doQuery(query, 'w')
        return None
    
    # OPENDART Utils
    def clear_updates(self):
        self.filing_updates={'corp_code':[], 'corp_name':[], 'stock_code':[], 'report_cat':[], \
                             'corp_cls':[], 'corp_rank':[], 'report_new':[], 'report_info':[] ,\
                             'report_no':[],'report_date':[],'report_hm':[]}

    def _getOPENDART(self, url0):
        with urlopen(url0) as response:
            source=response.read().decode('utf-8')
        data=json.loads(source)
        time.sleep(0.2)
        return data
    
    def _nFilings(self, date, rpt_cat):
        nums=[0, 0]
        date_txt=datetime.strftime(date, '%Y%m%d')
        for i, cls in enumerate(self.cls):
            url_raw='https://opendart.fss.or.kr/api/list.json?crtfc_key='+self.key+'&bgn_de='+date_txt+'&end_de='+date_txt+\
                    '&corp_cls='+cls+'&pblntf_ty='+rpt_cat
            raw=self._getOPENDART(url_raw)
            if raw['status']!='000':
                nums[i]=0
            else: nums[i]=raw['total_count']
        return nums
    
    def _parseinfo(self, string):
        f=string.find('(')
        if f==-1: o=string
        else: o=string[:f]
        b=1
        tmp=string[f+1:]
        while f>=0:
            f_n=tmp.find('(')
            cl=tmp.find(')')
            f=f_n
            if f_n==-1: f_n=len(tmp)
            if f_n>cl:
                b-=1
                if b==0:
                    o+=tmp[cl+1:f_n]
                tmp=tmp[cl+1:]
            else:
                b+=1
                tmp=tmp[f_n+1:]
        return o

    def _updateFilings(self, date, rpt_cat, cls, num=-1, befaft=None):   # cls: Y=KOSPI, K=KOSDAQ, N=KONEX, E=etc
        date=datetime.strftime(date, '%Y%m%d')
        url_raw='https://opendart.fss.or.kr/api/list.json?crtfc_key='+self.key+'&bgn_de='+date+'&end_de='+date+\
            '&corp_cls='+cls+'&pblntf_ty='+rpt_cat
        raw=self._getOPENDART(url_raw)
        
        if raw['status']!='000':
            return None   # Error handling: No data(holiday), expired key ...
        
        else:
            bef_process=[]
            if num==-1 or num>=raw['total_count']:
                num=raw['total_count']
                pages=raw['total_page']
            else: 
                pages=(num-1)//10 + 1    # default count per page = 10
            
            for p in range(pages):   
                url=url_raw+'&page_no='+str(p+1)
                page_data=self._getOPENDART(url)
                bef_process.extend(page_data["list"])
            bef_process=bef_process[:num]
            
            for f in bef_process:
                type_idxf=f['report_nm'].find('[')
                type_idxl=f['report_nm'].find(']')
                if ('기타' in f['report_nm']) or ('기업설명회' in f['report_nm']): continue
                if type_idxf==-1:
                    self.filing_updates['report_new'].append('신규')
                else:
                    if f['report_nm'][type_idxf+1:type_idxl]=='기재정정':
                        self.filing_updates['report_new'].append(f['report_nm'][type_idxf+1:type_idxl])
                    else: continue
                info_idxf, info_idxl = f['report_nm'].find('('), f['report_nm'].find(')')
                if info_idxf!=-1 and (('자회사' in f['report_nm']) or ('종속회사' in f['report_nm'])):
                    self.filing_updates['corp_rank'].append(1)
                else: self.filing_updates['corp_rank'].append(0)
                
                if rpt_cat=='B':
                    self.filing_updates['report_info'].append(f['report_nm'][info_idxf+1:info_idxl])
                elif rpt_cat=='I':
                    name=f['report_nm'][type_idxl+1:]
                    self.filing_updates['report_info'].append(self._parseinfo(name))

                self.filing_updates['corp_code'].append(f['corp_code'])
                self.filing_updates['corp_name'].append(f['corp_name'])
                self.filing_updates['stock_code'].append(f['stock_code'])
                self.filing_updates['report_cat'].append(rpt_cat)
                self.filing_updates['corp_cls'].append(f['corp_cls'])
                self.filing_updates['report_no'].append(f['rcept_no'])
                self.filing_updates['report_date'].append(f['rcept_dt'])
                if befaft==None:
                    self.filing_updates['report_hm'].append(datetime.strftime(datetime.now()-timedelta(minutes=1),'%H:%M'))
                elif befaft=='bef':
                    self.filing_updates['report_hm'].append('before')
                else:
                    self.filing_updates['report_hm'].append('after')

            return None

    # Loops
    def outside_filings(self):
        delete='delete from filing_updates'
        self._doQuery(delete,'w')
        self.setToday()
        nyesterday=[self._nFilings(self.yesterday, 'B'),self._nFilings(self.yesterday, 'I')]
        nmorning=[self._nFilings(self.today,'B'), self._nFilings(self.today, 'I')]
        for i, t in enumerate(self.rpt_cat):
            for j, cls in enumerate(self.cls):
                nlate=nyesterday[i][j]-self.counts['end'][i][j]
                if nlate>0:
                    self._updateFilings(self.yesterday,t,cls,nlate,'aft')
                if nmorning[i][j]>0:
                    self._updateFilings(self.today,t,cls,-1,'bef')

        self.counts['last']=nmorning
        self.updateDB()
        time.sleep(1)

    def intra_update(self):
        ncurr=[self._nFilings(self.today,'B'), self._nFilings(self.today,'I')]
        for i, t in enumerate(self.rpt_cat):
            for j, cls in enumerate(self.cls):
                nupdates=ncurr[i][j]-self.counts['last'][i][j]
                if nupdates>0:
                    self._updateFilings(self.today,t,cls,nupdates)

        self.counts['last']=ncurr
        self.updateDB()
        time.sleep(1)


    def updateDB(self): 
        if len(self.filing_updates['corp_code'])>0:
            new_filings=deepcopy(self.filing_updates)
            query='insert into filing_updates (corp_code, corp_name, stock_code, report_cat, corp_cls, corp_rank, report_new, report_info, report_no, report_date, report_hm) values '
            for i in range(len(new_filings['corp_code'])):
                update=f'(\'{new_filings["corp_code"][i]}\', \'{new_filings["corp_name"][i]}\', \'{new_filings["stock_code"][i]}\', '\
                        +f'\'{new_filings["report_cat"][i]}\''+f', \'{new_filings["corp_cls"][i]}\', '+str(new_filings["corp_rank"][i])+f', \'{new_filings["report_new"][i]}\''\
                        +f', \'{new_filings["report_info"][i]}\', '+str(new_filings["report_no"][i])+ f', \'{new_filings["report_date"][i]}\''+f', \'{new_filings["report_hm"][i]}\''+')'    
                if i<len(new_filings["corp_code"])-1:
                    update+=', '
                query+=update
            query+=';'
            self._doQuery(query,'w')
            query=query.replace('filing_updates', 'filing_history',1)
            self._doQuery(query,'w')
            print(query)    # test
        self.clear_updates()
        time.sleep(1)
        return None

    def close(self):
        self.counts['end']=[self._nFilings(self.today,'B'), self._nFilings(self.today,'I')]
        self._setNumClosed()
        delete='delete from filing_updates'
        self._doQuery(delete,'w')
        print('CLOSED', self.counts['end'])
        time.sleep(1)
        return None
