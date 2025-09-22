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
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.models.widgets import DataTable, NumberFormatter
from bokeh.io import curdoc
from bokeh.models.widgets import TableColumn
import requests
from bs4 import BeautifulSoup
import json 
from wordcloud import WordCloud
import numpy as np
import re
from PIL import Image
import psycopg2
import schedule
import datetime
import webbrowser
##################################################################

BASE_PATH = '.'

# font
font_path = '/System/Library/Fonts/Supplemental/AppleGothic.ttf'

st.set_page_config(page_title="Corp. Filings Finder", page_icon="📈",layout="wide", initial_sidebar_state="expanded",)

# title
st.title(':clipboard: Corporate Filing List')
st.markdown('---')
# data = {'삼성전자':4,'LG에너지솔루션':3,'두산에너빌리티':3,'SK이노베이션':11,'한화에어로스페이스':7,'E1':4,'삼성중공업':3,'포스코퓨처엠':21,'한국전력공사':2}
# wordcloud = WordCloud(height=100,font_path=font_path,colormap='tab20c',prefer_horizontal=0.3).generate_from_frequencies(data)

# fig = plt.figure(figsize=(10,3),facecolor='k',dpi=300)
# plt.imshow(wordcloud,interpolation='bilinear')
# plt.axis("off")
# plt.tight_layout(pad=0)
# st.pyplot(fig)

with st.sidebar:
    
    #Calender: 어떤 데이터랑 연결할지? 과거 공시데이터?
    selected_date = st.sidebar.date_input("Choose the Date",value= date.today(),key = None)
    fixed_date = selected_date.strftime('%Y%m%d')

    st.markdown("<br><br><br><br><br><br>", unsafe_allow_html=True)

    st.markdown(
        '''
            <style>
                .css-1adrfps.e1fqkh3o2 {
                    width: 500px;
                }
                .css-1wf22gv.e1fqkh3o2 {
                    width: 500px;
                    margin-left: -500px;
                }
            </style>
        ''',
        unsafe_allow_html=True
    )

    ####실시간 KOSPI,KOSDAQ 지수 크롤링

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

today = datetime.date.today()
today_str = today.strftime('%Y%m%d')
current_time = datetime.datetime.now().time()

yesterday = today - datetime.timedelta(days=2)
yesterday_str = yesterday.strftime('%Y%m%d')

current_time = datetime.datetime.now().time()

def db_import(input_table,input_date):
    conn = psycopg2.connect(
        host="147.47.200.145",
        database="teamdb5",
        user="team5",
        password="4gsds5",
        port="34543"
        )

    cursor = conn.cursor()

    # 테이블 이름
    

    today = datetime.date.today()
    today_str = today.strftime('%Y%m%d')
    current_time = datetime.datetime.now().time()

    yesterday = today - datetime.timedelta(days=2)
    yesterday_str = yesterday.strftime('%Y%m%d')

    current_time = datetime.datetime.now().time()

    table_name = input_table

    column_mapping = {
        'report_hm':'발행시간',
        'report_no':'공시번호',
        'corp_name':'종목이름',
        'stock_code':'종목코드',
        'report_info':'공시종류',
        #'report_date':'발행일',    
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
    update.configure_pagination(paginationAutoPageSize=False,paginationPageSize=10)
    update.configure_default_column(groupable=True, editable=True)
    update.configure_auto_height()
    update_opt= update.build()
    
    return_update = AgGrid(filing_updates, gridOptions=update_opt, allow_unsafe_jscode=True, reload_data=False,columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,use_container_width=True,width ="100%",height=400)
    if return_update.selected_rows:        
        click_row2 = return_update.selected_rows[0]['report_no']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_update.selected_rows[0]['report_no'])
        print(click_url )

        webbrowser.open(click_url)
        

    else:
        click_row2 = None


# Read dataset(CSV)
df_important_data_type = {"종목코드":'string',"기업명":'string',"공시종류":'string',"주가변동(%)":'float32',"과거평균거래대비(%)":'int32'}
df_important = pd.read_csv('data/example_important.csv',usecols=df_important_data_type.keys(),dtype=df_important_data_type)

df_update_data_type = {"시간":'string',"종목코드":'string',"기업명":'string',"공시종류":'string'}
df_update = pd.read_csv('data/example_update.csv',usecols=df_update_data_type.keys(),dtype=df_update_data_type)

############# ('오늘의 공시 통계 TOP 8') ################

st.markdown("<div style='text-align: left;'><h1>오늘의 공시 통계 TOP 8</div>", unsafe_allow_html=True)

# st.header('pie charts')
# st.write ("""
# <style>
# h1 { 
# text-align : center;
# }
# </style>
# """, unsafe_allow_html=True)
col1, col2 = st.columns([1.1,1])
with col1:
    conn = psycopg2.connect(
    host="147.47.200.145",
    database="teamdb5",
    user="team5",
    password="4gsds5",
    port="34543"
    )
    table_name = 'filing_history'

    column_mapping = {
                'stock_code':'종목코드',
                'corp_name':'종목이름',
                'report_info':'공시종류',
                'report_no':'공시번호',
                'report_date':'발행일',
                'report_hm':'발행시간'
                
            }
    cursor = conn.cursor()

    selected_columns = list(column_mapping.values())
    query1 = f"SELECT report_info,count(distinct report_no) as count FROM {table_name} WHERE report_date = '{today_str}' GROUP BY report_info ORDER BY count desc limit 8"
    
    cursor.execute(query1)
    results1= cursor.fetchall()
    query3 = f"SELECT report_info,count(distinct report_no) FROM {table_name} WHERE report_date = '{today_str}' GROUP BY report_info ORDER BY count desc limit 1"
    cursor.execute(query3)
    results3= cursor.fetchall()
    cursor.close()
    conn.close()

    df = pd.DataFrame(results1, columns=['report_info', 'count'])
    df3= pd.DataFrame(results3, columns=['report_info', 'count'])
    
    chart_data = []
    for index, row in df.iterrows():
        chart_data.append({'value': row['count'], 'name': row['report_info']})


    option = {
        'tooltip': {
            'trigger': 'item'
        },
        'series': [
            {
            'name': '오늘의 공시 TOP 8',  
            'type': 'pie',
            'radius': ['30%', '60%'],
            'avoidLabelOverlap': False,
            'label': {
                'show': True,
                'position': 'inside',
                'fontSize': 15,
                'color':'white'
            },
            'emphasis': {
                'label': {
                'show': True,
                'fontSize': 20,
                'fontWeight': 'bold',
                'color':'white'
                }
            },
            'color': ['#265C4B','#146551','#007566','#589A8D','#8FC1B5'],
            'labelLine': {
                'show': False
            },
            'data':chart_data 
            }
        ]
    };
    events = {
    "click": "function(params) { console.log(params.name); return params.name }",
    "dblclick":"function(params) { return [params.type, params.name, params.value] }"
    }
    pie_click= st_echarts(options=option, events=events, width='100%', height='500px')


def pie_db(input_table,input_date):  
    conn = psycopg2.connect(
    host="147.47.200.145",
    database="teamdb5",
    user="team5",
    password="4gsds5",
    port="34543"
    )
    table_name = input_table

    column_mapping = {
                'stock_code':'종목코드',
                'corp_name':'종목명',
                'report_no':'공시번호'     
            }
    cursor = conn.cursor()

    selected_columns = list(column_mapping.values())
    query2 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{input_date}' and report_info = '{pie_click}'"
    cursor.execute(query2)
    results2 = cursor.fetchall()
    cursor.close()
    conn.close()

    pie_df = pd.DataFrame(results2, columns=['stock_code','corp_name','report_no'])
    pie_df['report_no'] = pie_df['report_no'].astype(str).str.replace(',', '')
    pie_df = pie_df.rename(columns = column_mapping)
    pie_df.set_index('종목코드',inplace=True)
    pie_df.sort_index(ascending=True,inplace=True)
    pie_df.reset_index(inplace=True)

    gd = GridOptionsBuilder.from_dataframe(pie_df)

    auto_size = JsCode("""function(event){event.api.sizeColumnsToFit();}""")

    js = JsCode("""function(e) {let api = e.api; let rowIndex = e.rowIndex; let col = e.column.colId;
                     let rowNode = api.getDisplayedRowAtIndex(rowIndex); console.log("column index: " + col + ", row index: " + rowIndex);};""")    

    gd.configure_default_column(groupable=True, editable=True)
    gd.configure_grid_options(onCellClicked = js)
    gd.configure_columns(pie_df)
    gd.configure_pagination(paginationAutoPageSize=False,paginationPageSize=7)
    gd.configure_selection(selection_mode = 'single')
    gd.configure_auto_height()
    gridOptions = gd.build()

    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(f"<div style='text-align: center;'><h4>[Filing Type] {pie_click}</div>", unsafe_allow_html=True)

    return_aggrid = AgGrid(pie_df, gridOptions=gridOptions,fit_columns_on_grid_load=True, width='100%', theme="streamlit", reload_data = False,
                            columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW, use_container_width=True, allow_unsafe_jscode=True)
    
    if return_aggrid.selected_rows:        
        click_row2 = return_aggrid.selected_rows[0]['report_no']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_aggrid.selected_rows[0]['report_no'])
        print(click_url)

        webbrowser.open(click_url)
    
    else:
        click_row2 = None

    #st.write(pie_df)


with col2:
    #default 오늘의 공시#
    # st.markdown("<br>", unsafe_allow_html=True)
    # st.markdown("<br>", unsafe_allow_html=True)
    # st.markdown("<br>", unsafe_allow_html=True)
    #####################################pie click event####################################
    if pie_click != None:

        ###pie click###
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"<div style='text-align: center;'><h4>[Filing Type] {pie_click}</div>", unsafe_allow_html=True)


        conn = psycopg2.connect(
        host="147.47.200.145",
        database="teamdb5",
        user="team5",
        password="4gsds5",
        port="34543"
        )
        table_name = 'filing_history'
        today = datetime.date.today()
        yesterday = today - datetime.timedelta(days=3)

        today_str = today.strftime('%Y%m%d')
        yesterday_str = yesterday.strftime('%Y%m%d')
        current_time = datetime.datetime.now().time()

        column_mapping = {
                    'stock_code':'종목코드',
                    'corp_name':'종목이름',
                    'report_info':'공시종류',
                    'report_no':'공시번호'     
                }
        cursor = conn.cursor()

        selected_columns = list(column_mapping.values())
        query2 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{yesterday_str}' and report_info = '{pie_click}'"
        cursor.execute(query2)
        results2 = cursor.fetchall()
        cursor.close()
        conn.close()

        pie_df = pd.DataFrame(results2, columns=['stock_code','corp_name','report_info','report_no'])
        pie_df['report_no'] = pie_df['report_no'].astype(str).str.replace(',', '')

        pie_df.set_index('report_no',inplace=True)
        pie_df.sort_index(ascending=True,inplace=True)
        pie_df.reset_index(inplace=True)

        pie_df = pie_df.drop(['report_info'],axis='columns')

        gd = GridOptionsBuilder.from_dataframe(pie_df)

        auto_size = JsCode("""function(event){event.api.sizeColumnsToFit();}""")

        js = JsCode("""function(e) {let api = e.api; let rowIndex = e.rowIndex; let col = e.column.colId;
                     let rowNode = api.getDisplayedRowAtIndex(rowIndex); console.log("column index: " + col + ", row index: " + rowIndex);};""")    

        gd.configure_default_column(groupable=True, editable=True)
        gd.configure_grid_options(onCellClicked = js)
        gd.configure_columns(pie_df)
        gd.configure_pagination(paginationAutoPageSize=False,paginationPageSize=7)
        gd.configure_selection(selection_mode = 'single')
        gd.configure_auto_height()
        gridOptions = gd.build()

        return_aggrid = AgGrid(pie_df, gridOptions=gridOptions,fit_columns_on_grid_load=True, width='100%', theme="streamlit", reload_data = False,
                               columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW, use_container_width=True, allow_unsafe_jscode=True)
        
        if return_aggrid.selected_rows:        
            click_row2 = return_aggrid.selected_rows[0]['report_no']
            click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_aggrid.selected_rows[0]['report_no'])
            print(click_url)

            webbrowser.open(click_url)
      
        else:
            click_row2 = None

    else:
        st.markdown("<br><br><br><br><br><br>", unsafe_allow_html=True)
        st.markdown(f"<div style='text-align: left;'><h2>Please click pie chart<br> and find the filings by type</div>", unsafe_allow_html=True)
        # conn = psycopg2.connect(
        # host="147.47.200.145",
        # database="teamdb5",
        # user="team5",
        # password="4gsds5",
        # port="34543"
        # )
        # table_name = 'filing_history'
        # today = datetime.date.today()
        # yesterday = today - datetime.timedelta(days=2)

        # today_str = today.strftime('%Y%m%d')
        # yesterday_str = yesterday.strftime('%Y%m%d')
        # current_time = datetime.datetime.now().time()

        # column_mapping = {
        #             'stock_code':'종목코드',
        #             'corp_name':'종목이름',
        #             'report_info':'공시종류',
        #             'report_no':'공시번호'     
        #         }
        # cursor = conn.cursor()

        # selected_columns = list(column_mapping.values())
        # query4 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{yesterday_str}' and report_info = '{results3[0][0]}'"
        # cursor.execute(query4)
        # results4 = cursor.fetchall()
        # cursor.close()
        # conn.close()

        # pie_df = pd.DataFrame(results4, columns=['stock_code','corp_name','report_info','report_no'])
        # pie_df['report_no'] = pie_df['report_no'].astype(str).str.replace(',', '')


        # st.write(pie_df)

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