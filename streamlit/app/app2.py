# import
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import matplotlib.pyplot as plt
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode, ColumnsAutoSizeMode
import networkx as nx
from pyvis.network import Network
from streamlit_echarts import st_echarts
#import streamlit_wordcloud as wordcloud
import plotly.graph_objects as go
import yfinance as yf
from matplotlib.figure import Figure
import datetime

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

if a == 'Noteworthy Corporate Filing List':
    # Read dataset(CSV)
    df_important_data_type = {"종목코드":'string',"기업명":'string',"공시종류":'string',"주가변동(%)":'float32',"과거평균거래대비(%)":'int32'}
    df_important = pd.read_csv('data/example_important.csv',usecols=df_important_data_type.keys(),dtype=df_important_data_type)

    df_update_data_type = {"시간":'string',"종목코드":'string',"기업명":'string',"공시종류":'string'}
    df_update = pd.read_csv('data/example_update.csv',usecols=df_update_data_type.keys(),dtype=df_update_data_type)
    

    # 오늘의 공시 Title
    st.markdown("<div style='text-align: center;'><h1>오늘의 주요 공시</div>", unsafe_allow_html=True)


    st.subheader('(후보 1)')
    def highlight_volatility(s):
     return ['background-color: red']*len(s) if s['주가변동(%)']>0 else ['background-color: blue']*len(s)

    st.dataframe(df_important.style.apply(highlight_volatility, axis=1))

    st.subheader('(후보 2)')
    def color_volatility(val):
        alpha = 0.65
        color = f'rgba({255 if val > 0 else 0}, 0, {255 if val < 0 else 0}, {alpha})'
        return f'font-weight: bold; background-color: {color}'
    
    important_table = df_important.style.set_properties(**{'text-align': 'center'}).set_table_attributes('style="width: 100%;"').applymap(color_volatility, subset=['주가변동(%)'])
    table = st.table(important_table)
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


    #Click event 
    #Candlestick chart

    def show_chart():
        

        stock_code = click_data + '.KS'
        period = "60d"

        data = yf.download(tickers=stock_code, period=period, interval="1d")

        fig = go.Figure(data=[go.Candlestick(x=data.index,
                                            open=data['Open'],
                                            high=data['High'],
                                            low=data['Low'],
                                            close=data['Close'],
                                            increasing_line_color = 'red',
                                            decreasing_line_color = 'blue')])
        fig.update_layout(title=f"{stock_code} 주가변동률 ({period})",
                          title_x = 0.5,
                          yaxis_title = "Stock Price",
                          xaxis_rangeslider_visible=True,
                          )
        chart = st.plotly_chart(fig,use_container_width=True)
       
    if click_data != None:
        col1,col2,col3 = st.columns([1,7,1])
        with col1:
            st.empty()
        with col2:
            show_chart()
        with col3:
            st.empty()
    else:    "" 
   


    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
   


    # st.subheader('Pie Chart')_FnGuide 참고해서 오늘의 공시 업데이트 통계??

    col1, col2 =st.columns([1, 2])
    with col1:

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
    
   
    with col2:
        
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
        update = GridOptionsBuilder.from_dataframe(df_update)

        auto_size = JsCode("""
            function(event){
            event.api.sizeColumnsToFit();
            }
        """)

        update.configure_columns(df_update)
        update_opt= update.build()
        return_update = AgGrid(df_update, gridOptions=update_opt, allow_unsafe_jscode=True, reload_data=False,columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,use_container_width=True,width ="100%")

# st.subheader('Word Cloud')_FnGuide 참고
# words = [
#     dict(text="Robinhood", value=16000, color="#b5de2b", country="US", industry="Cryptocurrency"),
#     dict(text="Personio", value=8500, color="#b5de2b", country="DE", industry="Human Resources"),
#     dict(text="Boohoo", value=6700, color="#b5de2b", country="UK", industry="Beauty"),
#     dict(text="Deliveroo", value=13400, color="#b5de2b", country="UK", industry="Delivery"),
#     dict(text="SumUp", value=8300, color="#b5de2b", country="UK", industry="Credit Cards"),
#     dict(text="CureVac", value=12400, color="#b5de2b", country="DE", industry="BioPharma"),
#     dict(text="Deezer", value=10300, color="#b5de2b", country="FR", industry="Music Streaming"),
#     dict(text="Eurazeo", value=31, color="#b5de2b", country="FR", industry="Asset Management"),
#     dict(text="Drift", value=6000, color="#b5de2b", country="US", industry="Marketing Automation"),
#     dict(text="Twitch", value=4500, color="#b5de2b", country="US", industry="Social Media"),
#     dict(text="Plaid", value=5600, color="#b5de2b", country="US", industry="FinTech"),
# ]
# return_obj = wordcloud.visualize(words, tooltip_data_fields={
#     'text':'Company', 'value':'Mentions', 'country':'Country of Origin', 'industry':'Industry'
# }, per_word_coloring=False)


if a == 'Relation Visualization':
# Read dataset(CSV)
    df_interact = pd.read_csv('data/example_relations.csv')

    # Define selection options and sort alphabetically
    corp_list = ['한화','한화방산','한화에어로스페이스','한화디펜스','한화정밀기계','한화파워시스템','한화상업설비(상해)유한공사']
    corp_list.sort()

    # Implement multiselect dropdown menu for option selection
    selected_corps = st.multiselect('Select corporate(s) to visualize', corp_list)

    # Set info message on initial site load
    if len(selected_corps) == 0:
        st.text('Please choose at least 1 corporate to get started')

    # Create network graph when user selects >= 1 item
    else:
        df_select = df_interact.loc[df_interact['corp_name'].isin(selected_corps) | \
                                    df_interact['rel_corp'].isin(selected_corps)]
        df_select = df_select.reset_index(drop=True)

        # Create networkx graph object from pandas dataframe
        G = nx.from_pandas_edgelist(df_select, 'corp_name', 'rel_corp', 'weight')

        # Initiate PyVis network object
        corp_net = Network(height='465px', bgcolor='#222222', font_color='white')

        # Take Networkx graph and translate it to a PyVis graph format
        corp_net.from_nx(G)

        # Generate network with specific layout settings
        corp_net.repulsion(node_distance=420, central_gravity=0.33,
                            spring_length=110, spring_strength=0.10,
                            damping=0.95)

        # Save and read graph as HTML file (on Streamlit Sharing)
        try:
            path = '/tmp'
            corp_net.save_graph(f'{path}/pyvis_graph.html')
            HtmlFile = open(f'{path}/pyvis_graph.html', 'r', encoding='utf-8')

        # Save and read graph as HTML file (locally)
        except:
            path = '/html_files'
            corp_net.save_graph(f'{path}/pyvis_graph.html')
            HtmlFile = open(f'{path}/pyvis_graph.html', 'r', encoding='utf-8')

        # Load HTML file in HTML component for display on Streamlit page
        components.html(HtmlFile.read(), height=435)  