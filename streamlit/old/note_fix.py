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


#date filtering filings
selected_date = st.sidebar.date_input("Choose the Date",value= date.today(),key = None)
fixed_date = selected_date.strftime('%Y%m%d')

#Time parameters
today = datetime.date.today()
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
    

    today = datetime.date.today()
    today_str = today.strftime('%Y%m%d')
    current_time = datetime.datetime.now().time()

    yesterday = today - datetime.timedelta(days=1)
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

    else:
        click_row2 = None


# 오늘의 주요 공시 
st.markdown("<div style='text-align: left;'><h1>오늘의 주요 공시</div>", unsafe_allow_html=True)

######################wordcloud#######################
conn = psycopg2.connect(
        host="147.47.200.145",
        database="teamdb5",
        user="team5",
        password="4gsds5",
        port="34543"
        )

cursor = conn.cursor()


table_name = 'filing_history'

column_mapping = {
    'stock_code':'종목코드',
    'corp_name':'종목이름',
    'report_info':'공시종류',
    'report_hm':'발행시간'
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

table_name = 'noteworthy'

column_mapping = {
    'stock_code':'종목코드',
    'corp_name':'종목이름',
    'report_info':'공시종류',
    'report_no':'공시번호',
    'report_date':'발행일',
    'report_hm':'발행시간'
    
}
selected_columns = [list(column_mapping.values())]
query_update = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{today_str}'"
cursor.execute(query_update)
results = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
note_wc_df = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
note_wc = note_wc_df.drop_duplicates(subset='corp_name')
note_wc['weight'] = 20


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
    'stock_code':'종목코드',
    'corp_name':'기업명',
    'report_info':'공시종류',
    'report_hm':'발행시간',
    'volatility':'거래량변동'   
}
selected_columns = list(column_mapping.values())
query_update_note = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '20230612' limit 7"
cursor.execute(query_update_note)
results = cursor.fetchall()

results_mapped = [[row[column_mapping.get(i, i)] for i in range(len(row))] for row in results] 
df_note = pd.DataFrame(results, columns=[desc[0] for desc in cursor.description])
df_note = df_note.rename(columns=column_mapping)
stock_code_d = df_note['종목코드']

def get_price_data(stock_code_d):
    code_kr = stock_code_d+ ".KS"
    code_kq = stock_code_d + ".KQ"

    price_data = yf.download(code_kr,period="1d")
    if price_data.empty:
        price_data = yf.download(code_kq,period="1d")
    return price_data


emptyDF = pd.DataFrame()
emptyList = []

for stock_code_pc in df_note['종목코드']:
    price_data = get_price_data(stock_code_pc) 
    r = round(((price_data['Close'] - price_data['Open'])*100 /price_data['Open']),4)
    emptyList.append(r)
  
df_note['주가 변동률(%)'] = emptyList
df_note['주가 변동률(%)'] = df_note['주가 변동률(%)'] 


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
    if(params.data["주가 변동률(%)"]>0){
        return{
            'backgroundColor' : '#FF3333',
            'font-weight' : 'bold'
        }
    }else if(params.data["주가 변동률(%)"]==0){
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
gob.configure_column('주가 변동률(%)',cellStyle=cellstyle_jscode)
gob.configure_selection(selection_mode='single')
gob.configure_pagination(paginationAutoPageSize=False,paginationPageSize=5)
gob.configure_auto_height()
gob_opt= gob.build()

return_ag = AgGrid(df_note, gridOptions=gob_opt, allow_unsafe_jscode=True, reload_data=False,
                    columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW ,
                    use_container_width=True,width="100%",fit_columns_on_grid_load=True)
if return_ag.selected_rows:
    click_data = return_ag.selected_rows[0]['종목코드']
    
else:
    click_data = None





#########Click event##########

# def show_chart_price():


#     stock_codes = [click_data + '.KS', click_data + '.KQ']
#     period = "90d"

#     ticker_data = None

#     for stock_code in stock_codes:
#         try:
#             dt = yf.download(tickers= stock_code, period=period, interval="1d")
#             ticker_data = dt
#             break
#         except:
#             continue

#     if ticker_data is None:
#         return
def show_chart_price():
    stock_codes = [click_data + '.KS', click_data + '.KQ']
    period = "90d"

    ticker_data = None

    for stock_code in stock_codes:
        try:
            dt = yf.download(tickers=stock_code, period=period, interval="1d")
            ticker_data = dt
            break
        except:
            continue

    if ticker_data.empty:
        stock_codes[0] = click_data + '.KQ'
        for stock_code in stock_codes:
            try:
                dt = yf.download(tickers=stock_code, period=period, interval="1d")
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
    fig_p.update_layout(title=f"주가변동률 ({period})",
                        title_x=0.5,
                        yaxis_title="Stock Price",
                        xaxis_rangeslider_visible=False)

    fig_v = go.Figure(data=[go.Bar(x=volume_data.index, y=volume_data)])
    fig_v.update_layout(title=f"거래량 변화 ({period})",
                        title_x=0.5,
                        yaxis_title="Stock Volume",
                        xaxis_title="Date",
                        xaxis_rangeslider_visible=False)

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

############# ('오늘의 공시 통계 TOP 8') ################

# st.markdown("<div style='text-align: left;'><h1>오늘의 공시 통계 TOP 8</div>", unsafe_allow_html=True)

# col1, col2 = st.columns([1,1])
# with col1:
#     conn = psycopg2.connect(
#     host="147.47.200.145",
#     database="teamdb5",
#     user="team5",
#     password="4gsds5",
#     port="34543"
#     )
#     table_name = 'filing_history'

#     column_mapping = {
#                 'stock_code':'종목코드',
#                 'corp_name':'종목이름',
#                 'report_info':'공시종류',
#                 'report_no':'공시번호',
#                 'report_date':'발행일',
#                 'report_hm':'발행시간'
                
#             }
#     cursor = conn.cursor()

#     selected_columns = list(column_mapping.values())
#     query1 = f"SELECT report_info,count(distinct report_no) as count FROM {table_name} WHERE report_date = '{today_str}' GROUP BY report_info ORDER BY count desc limit 8"
    
#     cursor.execute(query1)
#     results1= cursor.fetchall()
#     query3 = f"SELECT report_info,count(distinct report_no) FROM {table_name} WHERE report_date = '{today_str}' GROUP BY report_info ORDER BY count desc limit 1"
#     cursor.execute(query3)
#     results3= cursor.fetchall()
#     cursor.close()
#     conn.close()

#     df = pd.DataFrame(results1, columns=['report_info', 'count'])
#     df3= pd.DataFrame(results3, columns=['report_info', 'count'])
    
#     chart_data = []
#     for index, row in df.iterrows():
#         chart_data.append({'value': row['count'], 'name': row['report_info']})


#     option = {
#         'tooltip': {
#             'trigger': 'item'
#         },
#         'series': [
#             {
#             'name': '오늘의 공시 TOP 8',  
#             'type': 'pie',
#             'radius': ['30%', '60%'],
#             'avoidLabelOverlap': False,
#             'label': {
#                 'show': True,
#                 'position': 'inside',
#                 'fontSize': 15,
#                 'color':'white'
#             },
#             'emphasis': {
#                 'label': {
#                 'show': True,
#                 'fontSize': 20,
#                 'fontWeight': 'bold',
#                 'color':'white'
#                 }
#             },
#             'color': ['#265C4B','#146551','#007566','#589A8D','#8FC1B5'],
#             'labelLine': {
#                 'show': False
#             },
#             'data':chart_data 
#             }
#         ]
#     };
#     events = {
#     "click": "function(params) { console.log(params.name); return params.name }",
#     "dblclick":"function(params) { return [params.type, params.name, params.value] }"
#     }
#     pie_click= st_echarts(options=option, events=events, width='100%', height='500px')


# def pie_db(input_table,input_date):  
#     conn = psycopg2.connect(
#     host="147.47.200.145",
#     database="teamdb5",
#     user="team5",
#     password="4gsds5",
#     port="34543"
#     )
#     table_name = input_table

#     column_mapping = {
#                 'stock_code':'종목코드',
#                 'corp_name':'종목이름',
#                 'report_info':'공시종류',
#                 'report_no':'공시번호'     
#             }
#     cursor = conn.cursor()

#     selected_columns = list(column_mapping.values())
#     query2 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{input_date}' and report_info = '{pie_click}'"
#     cursor.execute(query2)
#     results2 = cursor.fetchall()
#     cursor.close()
#     conn.close()

#     pie_df = pd.DataFrame(results2, columns=['stock_code','corp_name','report_info','report_no'])
#     pie_df['report_no'] = pie_df['report_no'].astype(str).str.replace(',', '')

#     st.write(pie_df)

# with col2:
    
#     st.markdown("<br>", unsafe_allow_html=True)
#     st.markdown("<br>", unsafe_allow_html=True)
#     st.markdown("<br>", unsafe_allow_html=True)
#     st.markdown("<br>", unsafe_allow_html=True)
#     st.markdown("<br>", unsafe_allow_html=True)

#     #####################################pie click event####################################

#     if pie_click != None:
#         if current_time < datetime.datetime.strptime("15:30","%H:%M").time():
#             d = pie_db('filing_updates',today_str)
#             new = d.reset_index(drop=True)

#         else:
#             d = pie_db('filing_history',today_str) 
#             new = d.reset_index(drop=True)

#     else:
#         st.markdown('Click pie chart and find the filings by type')

