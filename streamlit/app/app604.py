# import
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
#########################
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, JsCode
from neo4j import GraphDatabase, basic_auth
import networkx as nx
from networkx.drawing.nx_agraph import write_dot, graphviz_layout
from pyvis.network import Network

# font
plt.rc('font', family='Malgun Gothic')

BASE_PATH = '.'

# set page config
st.set_page_config(
    page_title="Corp. Filings Finder",
    page_icon=":chart_with_upwards_trend:",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://www.corpfilingsfinder.com/help',
        'Report a bug': "https://www.corpfilingsfinder.com/bug",
        'About': 'made by team 5',
    },
)




# title
st.title(':chart_with_upwards_trend: Noteworthy Corporate Filings Finder')
st.markdown('---')

with st.sidebar:
    a = st.selectbox(
        'MENU', 
        (
            'Noteworthy Corporate Filing List',
            'Relation Visualization'
        )
    )
    
    st.markdown('---')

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



    st.markdown('## <center>오늘의 증시</center>',unsafe_allow_html= True)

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
  
    st.markdown(f'### <center><strong>코스피 \n <center>{kospi_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <small><span style="color:{color}">{result_kospi[0]}</span></small> <small><span style="color:{color}">{result_kospi[1]}</span></small></center>',unsafe_allow_html= True)

    kosdaq_index = soup.find('span', id='KOSDAQ_now').text
    kosdaq_fluctuate = soup.find('span', id='KOSDAQ_change').text
    result_kosdaq = re.findall(r'[0-9.+-]+',kosdaq_fluctuate)
    kosdaq_updown = result_kosdaq[1][0]
    
    color_kosdaq = ''
    if kosdaq_updown == '+':
        color_kosdaq = 'red'
    elif kosdaq_updown == '-':
        color_kosdaq= 'blue'

    st.markdown(f'### <center><strong>코스닥 \n  <center>{kosdaq_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;  <small><span style="color:{color_kosdaq}">{result_kosdaq[0]}</span></small> <span style="color:{color_kosdaq}">{result_kosdaq[1]}</span></small></center>', unsafe_allow_html= True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    #Calender: 어떤 데이터랑 연결할지? 과거 공시데이터?
    
    selected_date = st.sidebar.date_input("Choose the Date",value= date.today(),key = None)
    fixed_date = selected_date.strftime('%Y%m%d')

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
        print(click_url )

        webbrowser.open(click_url)

    else:
        click_row2 = None
    
    

   

    

if a == 'Noteworthy Corporate Filing List':
    # Read dataset(CSV)



    df_important_data_type = {"종목코드":'string',"기업명":'string',"공시종류":'string',"주가변동(%)":'float32',"과거평균거래대비(%)":'int32'}
    df_important = pd.read_csv('data/example_important.csv',usecols=df_important_data_type.keys(),dtype=df_important_data_type)

    df_update_data_type = {"시간":'string',"종목코드":'string',"기업명":'string',"공시종류":'string'}
    df_update = pd.read_csv('data/example_update.csv',usecols=df_update_data_type.keys(),dtype=df_update_data_type)
    

    # 오늘의 공시 Title
    st.markdown("<div style='text-align: left;'><h1>오늘의 주요 공시</div>", unsafe_allow_html=True)




    # GridOptionsBuilder 객체 생성
    gob = GridOptionsBuilder.from_dataframe(df_important)


    # 그리드 옵션 설정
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
    gob.configure_columns(df_important, cellStyle = cellstyle_jscode)
    gob.configure_selection(selection_mode='single')
    gob_opt= gob.build()

    return_ag = AgGrid(df_important, gridOptions=gob_opt, allow_unsafe_jscode=True, reload_data=False, columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW ,use_container_width=True,width="100%")
    if return_ag.selected_rows:
        print("오늘의 주요공시")
        click_data = return_ag.selected_rows[0]['종목코드']
    else:
        click_data = None



    #########Click event##########
    #Candlestick chart(주가 변동 차트)

    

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
    
   

    #############################################오늘의 공시 업데이트##########    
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
   
    ######################################################################### ('오늘의 공시 통계 TOP 8')
    st.markdown("<div style='text-align: left;'><h1>오늘의 공시 통계 TOP 8</div>", unsafe_allow_html=True)

   

    # st.header('pie charts')
    # st.write ("""
    # <style>
    # h1 { 
    # text-align : center;
    # }
    # </style>
    # """, unsafe_allow_html=True)
    col1, col2 = st.columns([1,1])
    with col1:
        conn = psycopg2.connect(
        host="147.47.200.145",
        database="teamdb5",
        user="team5",
        password="4gsds5",
        port="34543"
        )
        table_name = 'filing_history'
        today = datetime.date.today()
        yesterday = today - datetime.timedelta(days=2)

        today_str = today.strftime('%Y%m%d')
        yesterday_str = yesterday.strftime('%Y%m%d')
        current_time = datetime.datetime.now().time()

        column_mapping = {
                    'stock_code':'종목코드',
                    'corp_name':'종목이름',
                    'report_info':'공시종류',
                    'report_no':'공시번호',
                    'report_date':'발행일',
                    'report_hm':'발행시간'
                    
                }
        cursor = conn.cursor()

        # query = "SELECT  FROM {table_name} WHERE report_date = '{yesterday_str}"
        selected_columns = list(column_mapping.values())
        query1 = f"SELECT report_info,count(distinct report_no) as count FROM {table_name} WHERE report_date = '{yesterday_str}' GROUP BY report_info ORDER BY count desc limit 8"
        
        cursor.execute(query1)
        results1= cursor.fetchall()
        query3 = f"SELECT report_info,count(distinct report_no) FROM {table_name} WHERE report_date = '{yesterday_str}' GROUP BY report_info ORDER BY count desc limit 1"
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
            # 'legend': {
            #     'top': '5%',
            #     'left': 'center'
            # },
            'series': [
                {
                'name': '오늘의 공시 TOP 8',  
                'type': 'pie',
                'radius': ['50%', '90%'],
                'avoidLabelOverlap': False,
                'label': {
                    'show': True,
                    'position': 'inside',
                    'fontSize': 20
                },
                'emphasis': {
                    'label': {
                    'show': True,
                    'fontSize': 40,
                    'fontWeight': 'bold'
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
        


    with col2:
        #default 오늘의 공시#
        # st.markdown("<br>", unsafe_allow_html=True)
        # st.markdown("<br>", unsafe_allow_html=True)
        # st.markdown("<br>", unsafe_allow_html=True)



#####################################pie click event####################################
        if pie_click != None:

            ###pie click###

            conn = psycopg2.connect(
            host="147.47.200.145",
            database="teamdb5",
            user="team5",
            password="4gsds5",
            port="34543"
            )
            table_name = 'filing_history'
            today = datetime.date.today()
            yesterday = today - datetime.timedelta(days=2)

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

            st.write(pie_df)
        else:
            conn = psycopg2.connect(
            host="147.47.200.145",
            database="teamdb5",
            user="team5",
            password="4gsds5",
            port="34543"
            )
            table_name = 'filing_history'
            today = datetime.date.today()
            yesterday = today - datetime.timedelta(days=2)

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
            query4 = f"SELECT {', '.join(column_mapping.keys())} FROM {table_name} WHERE report_date = '{yesterday_str}' and report_info = '{results3[0][0]}'"
            cursor.execute(query4)
            results4 = cursor.fetchall()
            cursor.close()
            conn.close()

            pie_df = pd.DataFrame(results4, columns=['stock_code','corp_name','report_info','report_no'])
            pie_df['report_no'] = pie_df['report_no'].astype(str).str.replace(',', '')

    
            st.write(pie_df)
           
             
if a == 'Relation Visualization':
  
  with st.sidebar:
    b = st.selectbox(
        'Year', 
        (
            '2022',
            '2023'
        )
    )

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

  st.markdown("<div style='text-align: left;'><h1>Relation Visualization</div>", unsafe_allow_html=True)

  if b == '2022':
    # Read dataset(CSV)
    df_interact = pd.read_csv('data/example_relations.csv')

    col1, col2 = st.columns([2,1])
    # Select corporate to visualize
    with col1:
      corp_list = df_interact.loc[:,'Corp_name'].to_list()
      # remove duplicates
      corp_list = dict.fromkeys(corp_list)
      corp_list = list(corp_list)
      corp_list.sort()
      selected_corps=[]
      selected_corp = st.selectbox('Select corporate to visualize', corp_list)
      selected_corps.append(selected_corp)

    # Choose the hop interval
    with col2:
      hop_interval = st.selectbox('Choose the hop interval',(1,2,3,4))

    G_ = nx.MultiGraph()

    for index in range(len(df_interact)):
      node = df_interact['Corp_name'][index]
      edge = df_interact['Event'][index]
      connected_node = df_interact['Relation'][index]

      # Add nodes to the graph
      G_.add_node(node, size = 20)
      G_.add_node(connected_node)

      # Add edges to the graph
      G_.add_edge(node, connected_node, label=edge)

    no_path = []
    for selected_corp in selected_corps:  
      hop = nx.single_source_shortest_path_length(G_, selected_corp)
      remove = [node for node, hop_ in hop.items() if hop_ > hop_interval]
      G_.remove_nodes_from(remove)
                    
      for node_ in G_.nodes():
        if nx.has_path(G_,selected_corp,node_) == False:
          no_path.append(node_)
      G_.remove_nodes_from(no_path)

    G = nx.MultiDiGraph()

    relation_table = {}
    for index in range(len(df_interact)):
      if df_interact['Corp_name'][index] in G_.nodes():
        if df_interact['Relation'][index] in G_.nodes():
          relation_table[index] = {'Report_no':df_interact['Report_no'][index], 'Corp_name':df_interact['Corp_name'][index], 'Event':df_interact['Event'][index], 'Relation':df_interact['Relation'][index]}
          node = df_interact['Corp_name'][index]
          edge = df_interact['Event'][index]
          connected_node = df_interact['Relation'][index]

          # Add nodes to the graph
          G.add_node(node, size = 20)
          G.add_node(connected_node)

          # Add edges to the graph
          G.add_edge(node, connected_node, label=edge)

    relation_table = pd.DataFrame(relation_table)
    relation_table = relation_table.T
    relation_table.set_index('Corp_name',inplace=True)
    relation_table.sort_index(ascending=True,inplace=True)
    relation_table.reset_index(inplace=True)

    gd = GridOptionsBuilder.from_dataframe(relation_table)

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

    gd.configure_default_column(groupable=True, editable=True)
    gd.configure_grid_options(onCellClicked = js)
    gd.configure_columns(relation_table)
    gd.configure_pagination(paginationAutoPageSize=False,paginationPageSize=5)
    gd.configure_selection(selection_mode = 'single')
    gd.configure_auto_height()
    gridOptions = gd.build()

    
    
    return_aggrid = AgGrid(relation_table, gridOptions=gridOptions, fit_columns_on_grid_load=True,
                           width='100%', theme="streamlit", reload_data = False,
                           columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,
                           use_container_width=True, allow_unsafe_jscode=True)

    if return_aggrid.selected_rows:        
        click_row2 = return_aggrid.selected_rows[0]['Report_no']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_aggrid.selected_rows[0]['Report_no'])
        print(click_url)

        webbrowser.open(click_url)

    else:
        click_row2 = None

    # Add nodes and edges to the PyVis network      
    net = Network(height='700px', width='100%', bgcolor='#222222', font_color='white', directed=True) 
    net.from_nx(G)
    # Generate network with specific layout settings
    net.hrepulsion(node_distance=155, central_gravity=0.15, spring_length=180, spring_strength=0.10, damping=0.97)
    net.set_edge_smooth(smooth_type='dynamic')

    # Save and read graph as HTML file (on Streamlit Sharing)
    try:
      path = '/tmp'
      net.save_graph(f'{path}/pyvis_graph.html')
      HtmlFile = open(f'{path}/pyvis_graph.html', 'r', encoding='utf-8')

    # Save and read graph as HTML file (locally)
    except:
      path = '/html_files'
      net.save_graph(f'{path}/pyvis_graph.html')
      HtmlFile = open(f'{path}/pyvis_graph.html', 'r', encoding='utf-8')

    # Load HTML file in HTML component for display on Streamlit page
    components.html(HtmlFile.read(), height=435)
  

  if b == '2023':

    ## 
    dbname = "teamdb5"
    uri_param = "bolt://147.47.200.145:37687"
    user_param = "team5"
    pwd_param = "4gsds5"
    apoc_string = 'call apoc.load.jdbc("jdbc:postgresql://147.47.200.145:34543/teamdb5?user=team5&password=4gsds5",'
    ##

    cypher = apoc_string + '"relation") yield row create (:Rel2 {rel2_name:row.rel2_name,rel2:row.rel2})<-[:Evt2 {evt:row.evt}]-(:Corp {corp_name:row.corp_name, corp_code:row.corp_code, stock_code:row.stock_code})-[:Evt1 {evt:row.evt}]->(:Rel1 {rel1_name:row.rel1_name, rel1:row.rel1})'

    driver = GraphDatabase.driver(uri_param, auth = basic_auth(user = user_param,password = pwd_param))
    session = driver.session(database=dbname)
    session.run(cypher)
    
    col1, col2 = st.columns([2,1])
    # Select corporate to visualize
    with col1:
      corp_name_result = session.run("match (n) return distinct n.corp_name")
      corp_list = [result ["n.corp_name"] for result in corp_name_result]
      corp_list.remove(None)
      corp_list.sort()
      selected_corps=[]
      selected_corp = st.selectbox('Select corporate to visualize', corp_list)
      selected_corps.append(selected_corp)

    # Choose the hop interval
    with col2:
      hop_interval = st.selectbox('Choose the hop interval',(1,2,3,4))
          
    # Cypher queries -> Tables -> Pandas DataFrame
    with driver.session(database=dbname) as session:          
      results_all_evt1 = session.run("""
                                    MATCH (corp:Corp)-[evt1:Evt1]->(rel1:Rel1)
                                    RETURN corp.corp_name, evt1.evt, rel1.rel1_name
                                    """)
      
      results_all_evt2 = session.run("""
                                    MATCH (corp:Corp)-[evt2:Evt2]->(rel2:Rel2)
                                    RETURN corp.corp_name, evt2.evt, rel2.rel2_name
                                    """)

      result_all_evt1_table = pd.DataFrame(results_all_evt1, columns=('Corp_name','Event','Relation'))
      result_all_evt1_table = result_all_evt1_table[result_all_evt1_table['Relation'].astype(bool)]

      result_all_evt2_table = pd.DataFrame(results_all_evt2, columns=('Corp_name','Event','Relation'))
      result_all_evt2_table = result_all_evt2_table[result_all_evt2_table['Relation'].astype(bool)]

      result_all_table = pd.concat([result_all_evt1_table, result_all_evt2_table])
      
      G_ = nx.MultiGraph()

      for index, row in result_all_table.iterrows():
        node = row['Corp_name']
        edge = row['Event']
        connected_node = row['Relation']

        # Add nodes to the graph
        G_.add_node(node, size = 20)
        G_.add_node(connected_node)

        # Add edges to the graph
        G_.add_edge(node, connected_node, label=edge)

      no_path = []
      for selected_corp in selected_corps:  
        hop = nx.single_source_shortest_path_length(G_, selected_corp)
        remove = [node for node, hop_ in hop.items() if hop_ > hop_interval]
        G_.remove_nodes_from(remove)
                      
        for node_ in G_.nodes():
          if nx.has_path(G_,selected_corp,node_) == False:
            no_path.append(node_)
        G_.remove_nodes_from(no_path)

      G = nx.MultiDiGraph()

      relation_table = {}
      for index, row in result_all_table.iterrows():
        if row['Corp_name'] in G_.nodes():
          if row['Relation'] in G_.nodes():
            relation_table[index] = row
            node = row['Corp_name'] 
            edge = row['Event']
            connected_node = row['Relation']

            # Add nodes to the graph
            G.add_node(node, size = 20)
            G.add_node(connected_node)

            # Add edges to the graph
            G.add_edge(node, connected_node, label=edge)

      relation_table = pd.DataFrame(relation_table)
      relation_table = relation_table.T
      relation_table.set_index('Corp_name',inplace=True)
      relation_table.sort_index(ascending=True,inplace=True)
      relation_table.reset_index(inplace=True)
      
      gd = GridOptionsBuilder.from_dataframe(relation_table)
      gd.configure_pagination(paginationAutoPageSize=False,paginationPageSize=5)
      gd.configure_auto_height()
      gridOptions = gd.build()
      
      AgGrid(relation_table,
             gridOptions=gridOptions, 
             fit_columns_on_grid_load=True,
             width='100%',
             theme="streamlit",
             allow_unsafe_jscode=True
             )
      

      # Add nodes and edges to the PyVis network      
      net = Network(height='400px', width='100%', bgcolor='#222222', font_color='white', directed=True) 
      net.from_nx(G)
      # Generate network with specific layout settings
      net.hrepulsion(node_distance=155, central_gravity=0.2, spring_length=120, spring_strength=0.10, damping=0.97)
      net.set_edge_smooth(smooth_type='dynamic')

      # Save and read graph as HTML file (on Streamlit Sharing)
      try:
        path = '/tmp'
        net.save_graph(f'{path}/pyvis_graph.html')
        HtmlFile = open(f'{path}/pyvis_graph.html', 'r', encoding='utf-8')

      # Save and read graph as HTML file (locally)
      except:
        path = '/html_files'
        net.save_graph(f'{path}/pyvis_graph.html')
        HtmlFile = open(f'{path}/pyvis_graph.html', 'r', encoding='utf-8')

      # Load HTML file in HTML component for display on Streamlit page
      components.html(HtmlFile.read(), height=435)
    
    with driver.session(database=dbname) as session:
      session.run("match (n) detach delete n")




