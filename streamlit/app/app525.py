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
from neo4j import GraphDatabase, basic_auth
import requests
from bs4 import BeautifulSoup
import json 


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
    }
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

    st.markdown(f'### <center><strong>코스피 \n <center>{kospi_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <small>{kospi_fluctuate}</small></center>',unsafe_allow_html= True)

    kosdaq_index = soup.find('span', id='KOSDAQ_now').text
    kosdaq_fluctuate = soup.find('span', id='KOSDAQ_change').text

    st.markdown(f'### <center><strong>코스닥 \n  <center>{kosdaq_index}</strong> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;  <small>{kosdaq_fluctuate}</small></center>', unsafe_allow_html= True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    #Calender: 어떤 데이터랑 연결할지? 과거 공시데이터?
    
    selected_date = st.sidebar.date_input("Choose the Date",value= date.today(),key = None)


    

if a == 'Noteworthy Corporate Filing List':
    # Read dataset(CSV)
    df_important_data_type = {"종목코드":'string',"기업명":'string',"공시종류":'string',"주가변동(%)":'float32',"과거평균거래대비(%)":'int32'}
    df_important = pd.read_csv('data/example_important.csv',usecols=df_important_data_type.keys(),dtype=df_important_data_type)

    df_update_data_type = {"시간":'string',"종목코드":'string',"기업명":'string',"공시종류":'string'}
    df_update = pd.read_csv('data/example_update.csv',usecols=df_update_data_type.keys(),dtype=df_update_data_type)
    

    # 오늘의 공시 Title
    st.markdown("<div style='text-align: center;'><h1>오늘의 주요 공시</div>", unsafe_allow_html=True)


    # st.subheader('(후보 1)')
    # def highlight_volatility(s):
    #  return ['background-color: red']*len(s) if s['주가변동(%)']>0 else ['background-color: blue']*len(s)

    # st.dataframe(df_important.style.apply(highlight_volatility, axis=1))

    # st.subheader('(후보 2)')
    # def color_volatility(val):
    #     alpha = 0.65
    #     color = f'rgba({255 if val > 0 else 0}, 0, {255 if val < 0 else 0}, {alpha})'
    #     return f'font-weight: bold; background-color: {color}'
    
    # important_table = df_important.style.set_properties(**{'text-align': 'center'}).set_table_attributes('style="width: 100%;"').applymap(color_volatility, subset=['주가변동(%)'])
    # table = st.table(important_table)


    #st.dataframe(df_important.style.applymap(color_volatility, subset=['주가변동(%)'])) 
    
    #df_update = pd.read_csv('data/example_update.csv',usecols=df_update_data_type.keys(),dtype=df_update_data_type)



    st.subheader('(후보 3)')

    # GridOptionsBuilder 객체 생성
    gob = GridOptionsBuilder.from_dataframe(df_important)


    # 그리드 옵션 설정
    gob.configure_default_column(groupable=True, editable=True)
    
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

    gob.configure_grid_options(onCellClicked=js)
    gob.configure_columns(df_important, cellStyle = cellstyle_jscode)
    gob.configure_selection(selection_mode='single')
    gob_opt= gob.build()

    return_ag = AgGrid(df_important, gridOptions=gob_opt, allow_unsafe_jscode=True, reload_data=False, columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW ,use_container_width=True,width="100%")
    if return_ag.selected_rows:
        click_data = return_ag.selected_rows[0]['종목코드']
    else:
        click_data = None



    #########Click event##########
    #Candlestick chart(주가 변동 차트)

    

    def show_chart_price():
        stock_codes = [click_data + '.KS', click_data + '.KQ']
        period = "30d"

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
                            xaxis_rangeslider_visible=True)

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
   
           
    st.markdown("<div style='text-align: center;'><h1>오늘의 공시 업데이트</div>", unsafe_allow_html=True)

    # css = """
    #     div[data-testid="stDataFrame"] div:first-child {
    #         width: 1000px;
    #         overflow-x: auto;
    #     }
    #     """
    # st.dataframe(df_update)
    # st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)


#후보2
    #GOB 객체 생성
    update = GridOptionsBuilder.from_dataframe(df_update)

    #Grid 옵션 설정

    update.configure_default_column(groupable=True, editable= True)
    
    auto_size = JsCode("""
        function(event){
        event.api.sizeColumnsToFit();
        }
    """)

    # js = JsCode("""
    # function(e) {
    #     let api = e.api;
    #     let rowIndex = e.rowIndex;
    #     let col = e.column.colId;
        
    #     let rowNode = api.getDisplayedRowAtIndex(rowIndex);
        
    #     console.log("column index: " + col + ", row index: " + rowIndex);
    # };
    # """)

    js = JsCode("""
    function(e) {
        let api = e.api;
        let rowIndex = e.rowIndex;
        let col = e.column.colId;

        let rowNode = api.getDisplayedRowAtIndex(rowIndex);

        console.log("column index: " + col + ", row index: " + rowIndex);

        
        window.open("https://dart.fss.or.kr/main.do");
    };
    """)


    update.configure_grid_options(onCellClicked = js)
    update.configure_columns(df_update)
    update.configure_selection(selection_mode = 'single')
    update_opt= update.build()

    return_update = AgGrid(df_update, gridOptions=update_opt, allow_unsafe_jscode=True, reload_data=False,columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,use_container_width=True,width ="100%")
    if return_update.selected_rows:
        click_row = return_update.selected_rows[0]
    else:
        click_row = None

        # if click_row is not None:




# st.subheader('Pie Chart')_FnGuide 참고해서 오늘의 공시 업데이트 통계??

   

    # st.header('pie charts')
    # st.write ("""
    # <style>
    # h1 { 
    # text-align : center;
    # }
    # </style>
    # """, unsafe_allow_html=True)

    option = {
    "toolbox": {
        "show": "true",
        "feature": {
            "mark": {"show": "true"},
            "restore": {"show": "true"},
            
        }
    },
    "series": [
        {
            "name": '오늘의 공시 통계',
            "width":700,
            "height":320,
            "position":"center",
            "type": 'pie',
            "radius": ["90","150"],
            "avoidLabelOverlap": False,
            "center": ['40%', '50%'],
            "labelLine": {
                'show':False
            },
            "label": {
                "show": False,
                "position":'center',
                "fontSize": 25
            },
            "emphasis":{
                "label":{"show":True,
                        "fontsize": "30",
                        "fontweight":"Bolder"}
            },
            "roseType": 'False',
            "itemStyle": {
                "borderRadius": "1"
            },
            "data": [
                {"value": 50, "name": 'A'},
                {"value": 40, "name": 'B'},
                {"value": 35, "name": 'C'},
                {"value": 15, "name": 'D'}
            ]
        }
    ],
    "tooltip": {
                "show": "true"
                },
    "label": {
        "show":"true",
        "formatter": "{b} \n\n {c} "
    },
    
};
    st_echarts(options=option)



if a == 'Relation Visualization':

    st.markdown("<div style='text-align: center;'><h1>Relation Visualization</div>", unsafe_allow_html=True)

    uri = "bolt://localhost:7687"
    user_name = "neo4j"
    password = "aaaaaaaa"

    driver = GraphDatabase.driver(uri ,
        auth = basic_auth(
            user = user_name,
            password = password
        )
    )

    col1, col2 = st.columns([2,1])
    with col1:

        session = driver.session()


        results = session.run("match (n) return distinct n.name")
        corp_list = [result ["n.name"] for result in results]
        corp_list.sort()

        selected_corps = st.multiselect('Select corporate(s) to visualize', corp_list)

    with col2:
        hop_interval = st.selectbox('Choose the hop interval',(1,2,3,4,5))
        
    if len(selected_corps) == 0:
        st.text('Please choose at least 1 corporate to get started')

    else:
        with driver.session() as session:
            query = session.run("match (n:corp) where n.name in $selected_corps  match (n)-[r]-(connectednode) return n,r,connectednode" 
                                ,selected_corps=selected_corps)
            
            # query = session.run("match (n:corp) where n.name in $selected_corps  MATCH path = (n:corp)-[r*]-(connectednode) WHERE length(path) <= $hop_interval RETURN n ,r, connectednode" 
            #                     ,selected_corps=selected_corps, hop_interval = hop_interval)
        
            G = nx.Graph()

            for record in query:
                node = record['n']
                edge = record['r']
                connected_node = record['connectednode']

                # Extract node properties
                node_name = node['name']
                edge_label = edge['weight']
                connected_node_name = connected_node['name']

                # Add nodes to the graph
                G.add_node(node_name, size = 20)
                G.add_node(connected_node_name)

                # Add edges to the graph
                G.add_edge(node_name, connected_node_name, label=edge_label)

            # Add nodes and edges to the PyVis network
        
            net = Network(height='500px', width='100%', bgcolor='#222222', font_color='white') 
            

            net = Network(height='500px', width='100%', bgcolor='#222222', font_color='white')
            net.from_nx(G)
            # Generate network with specific layout settings
            net.repulsion(node_distance=200, central_gravity=0.33, spring_length=80, spring_strength=0.10, damping=0.95)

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




