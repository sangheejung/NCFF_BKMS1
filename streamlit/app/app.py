# import
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import matplotlib.pyplot as plt
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode
import networkx as nx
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

  st.header('오늘의 주요 공시')
  #st.subheader('(후보 1)')
  #def highlight_volatility(s):
  #  return ['background-color: red']*len(s) if s['주가변동(%)']>0 else ['background-color: blue']*len(s)

  #st.dataframe(df_important.style.apply(highlight_volatility, axis=1))

  #st.subheader('(후보 2)')
  def color_volatility(val):
    color = 'red' if val>0 else 'blue'
    return f'background-color: {color}'
  
  st.dataframe(df_important.style.applymap(color_volatility, subset=['주가변동(%)']))

  st.header('오늘의 공시 업데이트')
  st.dataframe(df_update)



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