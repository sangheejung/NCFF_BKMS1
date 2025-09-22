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

st.set_page_config(page_title="Corp. Filings Finder", page_icon="📈",
                   layout="wide", initial_sidebar_state="expanded",)

# title
st.title(':chart_with_upwards_trend: Noteworthy Corporate Filings Finder')
st.markdown('---')
    
    # st.markdown(
    #     '''
    #         <style>
    #             .css-1adrfps.e1fqkh3o2 {
    #                 width: 500px;
    #             }
    #             .css-1wf22gv.e1fqkh3o2 {
    #                 width: 500px;
    #                 margin-left: -500px;
    #             }
    #         </style>
    #     ''',
    #     unsafe_allow_html=True
    # )



#date filtering filings
selected_date = st.sidebar.date_input("Choose the Date",value= date.today(),key = None)
fixed_date = selected_date.strftime('%Y%m%d')

#Time parameters
today = datetime.date.today()
today_str = today.strftime('%Y%m%d')
current_time = datetime.datetime.now().time()

yesterday = today - datetime.timedelta(days=3)
yesterday_str = yesterday.strftime('%Y%m%d')

current_time = datetime.datetime.now().time()

with st.sidebar:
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
    

    today = datetime.date.today()
    today_str = today.strftime('%Y%m%d')
    current_time = datetime.datetime.now().time()

    yesterday = today - datetime.timedelta(days=3)
    yesterday_str = yesterday.strftime('%Y%m%d')

    current_time = datetime.datetime.now().time()

    table_name = input_table

    column_mapping = {
        'stock_code':'종목코드',
        'corp_name':'종목이름',
        'report_info':'공시종류',
        'report_no':'공시번호',
        'report_date':'발행일',
        'report_hm':'발행시간'
        
    }
    selected_columns = list(column_mapping.values())
    query_update = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{input_date}'"
    cursor.execute(query_update)
    results = cursor.fetchall()

    results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] ##########column mapping 다시 하기####
    filing_updates = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
    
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
    update.configure_selection(selection_mode = 'single')
    update_opt= update.build()
    
    return_update = AgGrid(filing_updates, gridOptions=update_opt, allow_unsafe_jscode=True, reload_data=False,columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,use_container_width=True,width ="100%",height=400)
    if return_update.selected_rows:        
        click_row2 = return_update.selected_rows[0]['report_no']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_update.selected_rows[0]['report_no'])

        webbrowser.open(click_url)

    else:
        click_row2 = None


# 오늘의 주요 공시 
st.markdown("<div style='text-align: left;'><h1>오늘의 주요 공시</div>", unsafe_allow_html=True)



##################wordcloud

conn = psycopg2.connect(
host="147.47.200.145",
database="teamdb5",
user="team5",
password="4gsds5",
port="34543"
)

cursor = conn.cursor()

table_name = 'filing_updates'

column_mapping = {
    'stock_code':'종목코드',
    'corp_name':'종목이름',
    'report_info':'공시종류',
    'report_date':'발행일'  
}
selected_columns = list(column_mapping.values())
query_update_note = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{today_str}'"
cursor.execute(query_update_note)
result_wc = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in result_wc] 
df_wc = pd.DataFrame(result_wc, columns=[desc[0] for desc in cursor.description])

df_wc["ticker"] = df_wc["stock_code"] + ".KS"  # KOSPI
df_wc.loc[df_wc["stock_code"].str.startswith("0"), "ticker"] = df_wc["stock_code"] + ".KQ"  # KOSDAQ

symbols = df_wc[['stock_code','corp_name']].drop_duplicates()


for index, row in symbols.iterrows():
    stock_code = row['stock_code']
    ticker_ks = stock_code + '.KS'
    ticker_kq = stock_code + '.KQ'
 

    try:
        stock = yf.Ticker(ticker_ks)
        history = stock.history().tail(1)
        current_price = history['Close'].iloc[0]
        open_price = history['Open'].iloc[0]
    except:
        stock = yf.Ticker(ticker_kq)
        history = stock.history().tail(1)
        current_price = history['Close'].iloc[0]
        open_price = history['Open'].iloc[0]

    symbols.at[index, 'now price'] = current_price
    symbols.at[index, 'open price'] = open_price

    fluc = (current_price - open_price) / open_price * 100
    symbols.at[index, 'fluc'] = fluc

font_path = '/System/Library/Fonts/Supplemental/AppleGothic.ttf'

wc = symbols[['corp_name', 'fluc']]
wc['fluc'] = wc['fluc'].astype(float)

wc_text = ' '.join(wc.apply(lambda row: row['corp_name'] + " " + "{:+.2f}%".format(row['fluc']), axis=1))

# data = {'삼성전자':4,'LG에너지솔루션':3,'두산에너빌리티':3,'SK이노베이션':11,'한화에어로스페이스':7,'E1':4,'삼성중공업':3,'포스코퓨처엠':21,'한국전력공사':2}
wordcloud = WordCloud(height=100,font_path=font_path,colormap='tab20c',prefer_horizontal=0.3).generate_from_text(wc_text)

fig = plt.figure(figsize=(10,3),facecolor='k',dpi=300)
plt.imshow(wordcloud,interpolation='bilinear')
plt.axis("off")
plt.tight_layout(pad=0)
st.pyplot(fig)



##########noteworthy table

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
    'stock_code':'종목코드',
    'corp_name':'종목이름',
    'volatility':'변동성',
    'report_info':'공시종류',
    #'report_no':'공시번호',
    #'report_date':'발행일',
    'report_hm':'발행시간',

    
}
selected_columns = list(column_mapping.values())
query_update_note = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{today_str}'"
cursor.execute(query_update_note)
results = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
df_note = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])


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
    if(params.column["instanceId"] == 3){
        if(params.value >= 0){
            return{
                'backgroundColor' : '#FF3333',
                'font-weight' : 'bold'
            }
        }else{
            return{
                'backgroundColor' : '#3366FF',
                'font-weight' : 'bold'
            }
        }
    }
}
""")

gob.configure_grid_options(onCellClicked=js1)
gob.configure_selection(selection_mode='single')
gob_opt= gob.build()

return_ag = AgGrid(df_note, gridOptions=gob_opt, allow_unsafe_jscode=True, reload_data=False, columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW ,use_container_width=True,width="100%")
if return_ag.selected_rows:
    click_data = return_ag.selected_rows[0]['stock_code']
else:
    click_data = None


#########Click event##########

def show_chart_price():
    stock_codes = [click_data + '.KS', click_data + '.KQ']
    period = "90d"

    ticker_data = None

    for stock_code in stock_codes:
        try:
            data = yf.download(tickers=stock_code, period=period, interval="1d")
            ticker_data = data
            break
        except:
            continue

    if ticker_data is None:
        return

    volume_data = ticker_data['Volume']

    fig_p = go.Figure(data=[go.Candlestick(x=data.index,
                                        open=data['Open'],
                                        high=data['High'],
                                        low=data['Low'],
                                        close=data['Close'],
                                        increasing_line_color='red',
                                        decreasing_line_color='blue')])
    fig_p.update_layout(title=f"{stock_code} 주가변동률 ({period})",
                        title_x=0.5,
                        yaxis_title="Stock Price",
                        xaxis_rangeslider_visible=False)

    fig_v = go.Figure(data=[go.Bar(x=volume_data.index, y=volume_data)])
    fig_v.update_layout(title=f"{stock_code} 거래량 변화 ({period})",
                        title_x=0.5,
                        yaxis_title="Stock Volume",
                        xaxis_title="Date",
                        xaxis_rangeslider_visible=True)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.plotly_chart(fig_p, use_container_width=True)
    with col2:
        st.plotly_chart(fig_v, use_container_width=True)

if click_data is not None:
    show_chart_price()



st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)




##########오늘의 공시 업데이트##########    
st.markdown("<div style='text-align: left;'><h1>일별 공시 업데이트</div>", unsafe_allow_html=True)

if selected_date != today:
    db_import('filing_history',fixed_date)

elif current_time < datetime.datetime.strptime("15:30","%H:%M").time():
    db_import('filing_updates',fixed_date)

else: 
    db_import('filing_history',fixed_date)
    

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

