import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import matplotlib.pyplot as plt
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode, ColumnsAutoSizeMode
import networkx as nx
from pyvis.network import Network
from streamlit_echarts import st_echarts
import plotly.graph_objects as go
import yfinance as yf
from matplotlib.figure import Figure
from datetime import date
from bokeh.plotting import figure
from bokeh.io import curdoc
import requests
from bs4 import BeautifulSoup
import json 
from wordcloud import WordCloud
import numpy as np
import re
import psycopg2
import datetime
import webbrowser
##################################################################

# font
plt.rc('font', family='Malgun Gothic')

BASE_PATH = '.'

st.set_page_config(page_title="Noteworthy Corp. Filings", page_icon=":star2:",
                   layout="wide", initial_sidebar_state="expanded",)

# title
st.title(':chart_with_upwards_trend: Noteworthy Corporate Filings List')
st.markdown('---')


#date filtering filings
selected_date = st.sidebar.date_input("Choose the Date",value= date(2023,6,12),key = None)
fixed_date = selected_date.strftime('%Y%m%d')

#Time parameters
today = datetime.date(2023,6,12)
today_str = today.strftime('%Y%m%d')

yesterday = today - datetime.timedelta(days=1)
yesterday_str = yesterday.strftime('%Y%m%d')

current_time = datetime.datetime.now().time()

with st.sidebar:
    
    ####실시간 KOSPI,KOSDAQ 지수 크롤링
    
    st.markdown("<br><br><br><br><br>", unsafe_allow_html=True)

    url = 'https://finance.naver.com/sise/index.naver?code=KOSPI'

    response = requests.get(url)
    

    soup = BeautifulSoup(response.content, 'html.parser')

    kospi_index = soup.find('span', id='KOSPI_now').text
    kospi_fluctuate = soup.find('span', id='KOSPI_change').text
    result_kospi = re.findall(r'[0-9.+-]+',kospi_fluctuate)
    kospi_updown = result_kospi[1][0]
    
    color = ''
    if kospi_updown == '+':
        color = 'red'
    elif kospi_updown == '-':
        color = 'blue'
  
    #st.markdown(f'### <center><strong>코스피 \n <center>{kospi_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <small><span style="color:{color}">{result_kospi[0]}</span></small> <small><span style="color:{color}">{result_kospi[1]}</span></small></center>',unsafe_allow_html= True)
    st.metric(label="KOSPI",value=f"{kospi_index}",delta=f"{result_kospi[0]}   {result_kospi[1]}(%)")

    kosdaq_index = soup.find('span', id='KOSDAQ_now').text
    kosdaq_fluctuate = soup.find('span', id='KOSDAQ_change').text
    result_kosdaq = re.findall(r'[0-9.+-]+',kosdaq_fluctuate)
    kosdaq_updown = result_kosdaq[1][0]
    
    color_kosdaq = ''
    if kosdaq_updown == '+':
        color_kosdaq = 'red'
    elif kosdaq_updown == '-':
        color_kosdaq= 'blue'

    #st.markdown(f'### <center><strong>코스닥 \n  <center>{kosdaq_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;  <small><span style="color:{color_kosdaq}">{result_kosdaq[0]}</span></small> <span style="color:{color_kosdaq}">{result_kosdaq[1]}</span></small></center>', unsafe_allow_html= True)
    st.metric(label="KOSDAQ",value=f"{kosdaq_index}",delta=f"{result_kosdaq[0]}   {result_kosdaq[1]}(%)")


#DB connecting and importing data function
def db_import(input_table,input_date):

    conn = psycopg2.connect(
        host="147.47.200.145",
        database="teamdb5",
        user="team5",
        password="4gsds5",
        port="34543"
        )

    cursor = conn.cursor()
    

    today = datetime.date(2023,6,12)
    today_str = today.strftime('%Y%m%d')
    current_time = datetime.datetime.now().time()

    yesterday = today - datetime.timedelta(days=1)
    yesterday_str = yesterday.strftime('%Y%m%d')

    current_time = datetime.datetime.now().time()

    table_name = input_table

    column_mapping = {
        'report_date':'발행일',
        'report_hm':'발행시간',
        'stock_code':'종목코드',
        'corp_name':'종목명',    
        'report_info':'공시종류',
        'report_no':'공시번호'
    }

    selected_columns = [list(column_mapping.values())]
    query_update = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{input_date}'"
    cursor.execute(query_update)
    results = cursor.fetchall()

    results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
    filing_updates = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
    filing_updates = filing_updates.rename(columns = column_mapping)

    
    update = GridOptionsBuilder.from_dataframe(filing_updates)

    update.configure_default_column(groupable=True, editable= True)
    
    auto_size = JsCode("""
        function(event){
        event.api.sizeColumnsToFit();
        }
    """)

    js = JsCode("""
    function(e) {
        let api = e.api;
        let rowIndex = e.rowIndex;
        let col = e.column.colId;

        let rowNode = api.getDisplayedRowAtIndex(rowIndex);
        console.log("column index: " + col + ", row index: " + rowIndex);

    };
    """)
    

    update.configure_grid_options(onCellClicked = js)
    update.configure_columns(filing_updates)
    update.configure_pagination(paginationAutoPageSize=False,paginationPageSize=10)
    update.configure_auto_height()
    update.configure_selection(selection_mode = 'single')
    update_opt= update.build()
    
    return_update = AgGrid(filing_updates, gridOptions=update_opt, allow_unsafe_jscode=True, 
                           reload_data=False,columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,
                           use_container_width=True,width ="100%",height=400)
    if return_update.selected_rows:        
        click_row2 = return_update.selected_rows[0]['공시번호']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_update.selected_rows[0]['공시번호'])
        webbrowser.open(click_url)
        click_url = ""

    else:
        click_row2 = None


# 최신 주요 공시 
st.markdown("<div style='text-align: left;'><h1>최신 주요 공시</div>", unsafe_allow_html=True)

#######################wordcloud#######################
conn = psycopg2.connect(
        host="147.47.200.145",
        database="teamdb5",
        user="team5",
        password="4gsds5",
        port="34543"
        )

cursor = conn.cursor()


today = datetime.date(2023,6,12)
today_str = today.strftime('%Y%m%d')
current_time = datetime.datetime.now().time()

yesterday = today - datetime.timedelta(days=1)
yesterday_str = yesterday.strftime('%Y%m%d')

current_time = datetime.datetime.now().time()

table_name = 'filing_history'

column_mapping = {
    'report_hm':'발행시간',
    'stock_code':'종목코드',
    'corp_name':'종목명',
    'report_no':'공시번호',
    'report_info':'공시종류'

}
selected_columns = [list(column_mapping.values())]
query_update = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{today_str}'"
cursor.execute(query_update)
results = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
today_wc_df = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
today_wc = today_wc_df.drop_duplicates(subset='corp_name')
today_wc['weight'] = 1


cursor = conn.cursor()


today = datetime.date(2023,6,12)
today_str = today.strftime('%Y%m%d')
current_time = datetime.datetime.now().time()

yesterday = today - datetime.timedelta(days=3)
yesterday_str = yesterday.strftime('%Y%m%d')

current_time = datetime.datetime.now().time()

table_name = 'noteworthy'

column_mapping = {
    'stock_code':'종목코드',
    'corp_name':'종목명',
    'report_info':'공시종류',
    'report_no':'공시번호',
    'report_date':'발행일',
    'report_hm':'발행시간'
}
selected_columns = [list(column_mapping.values())]
query_update = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{today_str}' and volatility>100 LIMIT 13"
#WHERE report_date = '{today_str}'
cursor.execute(query_update)
results = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
note_wc_df = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
note_wc = note_wc_df.drop_duplicates(subset='corp_name')
note_wc['weight'] = 5


wordcloud_df= pd.concat([today_wc, note_wc], axis=0)

font_path = '/System/Library/Fonts/Supplemental/AppleGothic.ttf'


wc_filter = wordcloud_df[['corp_name', 'weight']]
word_freq = dict(zip(wc_filter['corp_name'], wc_filter['weight']))
wordcloud = WordCloud(height=100, font_path=font_path, colormap='tab20c', prefer_horizontal=0.3,scale=5.0,relative_scaling=True).generate_from_frequencies(word_freq)

fig = plt.figure(figsize=(10,3),facecolor='k',dpi=300)
plt.imshow(wordcloud,interpolation='bilinear')
plt.axis("off")
plt.tight_layout(pad=0)
st.pyplot(fig)


##########noteworthy table##########
conn = psycopg2.connect(
host="147.47.200.145",
database="teamdb5",
user="team5",
password="4gsds5",
port="34543"
)

cursor = conn.cursor()

table_name = 'noteworthy'

column_mapping = {
    'report_date':'발행일',
    'report_hm':'발행시간',
    'stock_code':'종목코드',
    'corp_name':'종목명',
    'report_info':'공시종류',
    'report_no':'공시번호',
    'volatility':'*거래량변동(%)'   
}
selected_columns = list(column_mapping.values())
query_update_note = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{today_str}' and volatility>100 LIMIT 13"
cursor.execute(query_update_note)
results = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
df_note = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
df_note = df_note.rename(columns=column_mapping)
df_note.drop_duplicates(subset='공시번호',inplace=True)
stock_code_d = df_note['종목코드']

time_end = datetime.date(2023,6,13)
time_start = time_end - datetime.timedelta(days=1)

def get_price_data(stock_code_d):
    code_kr = stock_code_d+ ".KS"
    code_kq = stock_code_d + ".KQ"
    
    price_data = yf.download(code_kr,start=time_start,end=time_end)
    if price_data.empty:
        price_data = yf.download(code_kq,start=time_start,end=time_end)
    return price_data


emptyDF = pd.DataFrame()
emptyList = []

for stock_code_pc in df_note['종목코드']:
    price_data = get_price_data(stock_code_pc) 
    r = round(((price_data['Close'] - price_data['Open'])*100 /price_data['Open']),4)
    emptyList.append(r)
  
df_note['주가변동(%)'] = emptyList
df_note['주가변동(%)'] = df_note['주가변동(%)']
df_note.set_index('발행시간',inplace=True)
df_note.sort_index(ascending=False,inplace=True)
df_note.reset_index(inplace=True)
df_note = df_note[['발행일','발행시간','종목코드','종목명','공시종류','공시번호','*거래량변동(%)','주가변동(%)']]


gob = GridOptionsBuilder.from_dataframe(df_note)
gob.configure_default_column(groupable=True, editable=True)

auto_size = JsCode("""
    function(event){
    event.api.sizeColumnsToFit();
    }
""")


js1 = JsCode("""
function(e) {
    let api = e.api;
    let rowIndex = e.rowIndex;
    let col = e.column.colId;
    
    let rowNode = api.getDisplayedRowAtIndex(rowIndex);
    
    console.log("column index: " + col + ", row index: " + rowIndex);
};
""")

cellstyle_jscode = JsCode("""
function(params){
    if(params.data["주가변동(%)"]>0){
        return{
            'backgroundColor' : '#FF3333',
            'font-weight' : 'bold'
        }
    }else if(params.data["주가변동(%)"]==0){
        return{}
    }else{
        return{
            'backgroundColor' : '#3366FF',
            'font-weight' : 'bold'
            }
        }
    }
""")
                          
gob.configure_default_column(groupable=True, editable=True) 
gob.configure_grid_options(onCellClicked=js1)
gob.configure_column('주가변동(%)',cellStyle=cellstyle_jscode)
gob.configure_selection(selection_mode='single')
gob.configure_pagination(paginationAutoPageSize=False,paginationPageSize=5)
gob.configure_auto_height()
gob_opt= gob.build()

return_ag = AgGrid(df_note, gridOptions=gob_opt, allow_unsafe_jscode=True, reload_data=False,
                    columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,
                    use_container_width=True,width="100%",theme = 'balham')
if return_ag.selected_rows:
    click_data = return_ag.selected_rows[0]['종목코드']
    click_title = return_ag.selected_rows[0]['종목명']

else:
    click_data = None


st.markdown("<div style='text-align:right;'><small>*거래량변동(%) : 과거 거래량들의 중앙값 대비 변동 정도</div>", unsafe_allow_html= True)
#########Click event##########

def show_chart_price():
    stock_codes = [click_data + '.KS', click_data + '.KQ']
    period = "90d"

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"<h3 style='text-align: center; color: white;'>{click_title}</h3>", unsafe_allow_html=True)

    ticker_data = None

    time_start_90d = time_end - datetime.timedelta(days=90)

    for stock_code in stock_codes:
        try:
            data = yf.download(tickers=stock_code, start=time_start_90d, end=time_end, interval="1d")
            ticker_data = data
            break
        except:
            continue
    
    if ticker_data.empty:
        stock_codes[0] = click_data + '.KQ'
        for stock_code in stock_codes:
            try:
                dt = yf.download(tickers=stock_code, start=time_start_90d, end=time_end, interval="1d")
                ticker_data = dt
                break
            except:
                continue

    if ticker_data is None:
        return

    volume_data = ticker_data['Volume']

    fig_p = go.Figure(data=[go.Candlestick(x=dt.index,
                                        open=dt['Open'],
                                        high=dt['High'],
                                        low=dt['Low'],
                                        close=dt['Close'],
                                        increasing_line_color='red',
                                        decreasing_line_color='blue')])
    fig_p.update_layout(title=f"주가 차트 ({period})",
                        title_x=0.45,
                        yaxis_title="주가 (원)",
                        xaxis_rangeslider_visible=True)

    fig_v = go.Figure(data=[go.Bar(x=volume_data.index, y=volume_data)])
    fig_v.update_layout(title=f"거래량 차트 ({period})",
                        title_x=0.45,
                        yaxis_title="거래량 (주)",
                        xaxis_rangeslider_visible=True)

    col1, col2 = st.columns([1, 1.05])
    with col1:
        st.plotly_chart(fig_p, use_container_width=True)
    with col2:
        st.plotly_chart(fig_v, use_container_width=True)

if click_data is not None:
    show_chart_price()
    click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_ag.selected_rows[0]['공시번호'])
    webbrowser.open(click_url)
    click_url = ""

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)




##########오늘의 공시 업데이트##########    
# st.markdown("<div style='text-align: left;'><h1>일별 공시 업데이트</div>", unsafe_allow_html=True)


# if selected_date != today:
#     db_import('filing_history',fixed_date)

# elif current_time < datetime.datetime.strptime("15:30","%H:%M").time():
#     db_import('filing_updates',fixed_date)

# else: 
#     db_import('filing_history',fixed_date)
    

# st.markdown("<br>", unsafe_allow_html=True)
# st.markdown("<br>", unsafe_allow_html=True)
# st.markdown("<br>", unsafe_allow_html=True)

