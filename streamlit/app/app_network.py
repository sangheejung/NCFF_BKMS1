# import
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
          relation_table[index] = {'Corp_name':df_interact['Corp_name'][index], 'Event':df_interact['Event'][index], 'Relation':df_interact['Relation'][index]}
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
    net = Network(height='700px', width='100%', bgcolor='#222222', font_color='white', directed=True) 
    net.from_nx(G)
    # Generate network with specific layout settings
    net.hrepulsion(node_distance=155, central_gravity=0.15, spring_length=160, spring_strength=0.10, damping=0.97)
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