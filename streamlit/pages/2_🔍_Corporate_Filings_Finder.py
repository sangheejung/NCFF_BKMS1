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
st.title(':mag: Corporate Filings Finder')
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
        #'report_date':'발행일',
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
                           use_container_width=True,width ="100%",height=400,theme = 'balham')
    if return_update.selected_rows:        
        click_row2 = return_update.selected_rows[0]['공시번호']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_update.selected_rows[0]['공시번호'])
        webbrowser.open(click_url)
        click_url = ""

    else:
        click_row2 = None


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