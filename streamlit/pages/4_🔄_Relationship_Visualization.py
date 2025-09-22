import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import webbrowser
import requests
import re
from bs4 import BeautifulSoup
from datetime import date
from st_aggrid import AgGrid, GridOptionsBuilder, ColumnsAutoSizeMode, JsCode
from neo4j import GraphDatabase, basic_auth
import networkx as nx
from pyvis.network import Network

# font
plt.rc('font', family='Malgun Gothic')

BASE_PATH = '.'

st.set_page_config(page_title="Corp. Filings Finder", page_icon="📈",layout="wide", initial_sidebar_state="expanded",)

# title
st.title(':arrows_counterclockwise: Relationship Visualization')
st.markdown('---')

with st.sidebar:   
    values = st.sidebar.slider("Select Year Range", 2020, 2023, (2020, 2023))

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
    
    st.markdown("<br><br><br><br>", unsafe_allow_html=True)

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

#st.markdown("<div style='text-align: left;'><h1>Relation Visualization</div>", unsafe_allow_html=True)

if values[1] <= 2022:
    # Read dataset(CSV)
    df_interact = pd.read_csv('data/example_relations.csv')
    
    for idx in range(len(df_interact)):
        year = np.floor(df_interact['Report_date'][idx] / 10000)
        if year == 2023:
            df_interact.drop(idx,inplace=True)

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
        hop_interval = st.select_slider('Choose the hop interval',(1,2,3,4,5))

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

    relation_table.columns = ['종목명','공시번호','공시종류','관계회사']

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
                            width='100%', theme="balham", reload_data = False,
                            columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,
                            use_container_width=True, allow_unsafe_jscode=True)

    if return_aggrid.selected_rows:        
        click_row2 = return_aggrid.selected_rows[0]['공시번호']
        click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_aggrid.selected_rows[0]['공시번호'])
        print(click_url)

        webbrowser.open(click_url)

    else:
        click_row2 = None

    # Add nodes and edges to the PyVis network      
    net = Network(height='685px', width='100%', bgcolor='#222222', font_color='white', directed=True) 
    net.from_nx(G)
    # Generate network with specific layout settings
    net.repulsion(node_distance=155, central_gravity=0.15, spring_length=180, spring_strength=0.10, damping=0.97)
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
    components.html(HtmlFile.read(), height=700)


if values[1] == 2023:
    if values[0] == 2023:
        ## 
        dbname = "teamdb5"
        uri_param = "bolt://147.47.200.145:37687"
        user_param = "team5"
        pwd_param = "4gsds5"
        apoc_string = 'call apoc.load.jdbc("jdbc:postgresql://147.47.200.145:34543/teamdb5?user=team5&password=4gsds5",'
        ##

        cypher = apoc_string + '"relation") yield row create (:Rel2 {rel2_name:row.rel2_name,rel2:row.rel2})<-[:Evt2 {evt:row.evt, report_no:row.report_no}]-(:Corp {corp_name:row.corp_name, corp_code:row.corp_code, stock_code:row.stock_code})-[:Evt1 {evt:row.evt, report_no:row.report_no}]->(:Rel1 {rel1_name:row.rel1_name, rel1:row.rel1})'

        driver = GraphDatabase.driver(uri_param, auth = basic_auth(user = user_param,password = pwd_param))
        session = driver.session(database=dbname)
        session.run(cypher)
        
        col1, col2 = st.columns([2,1])
        # Select corporate to visualize
        with col1:
            df_interact = pd.read_csv('data/example_relations.csv')

            for idx in range(len(df_interact)):
                year = np.floor(df_interact['Report_date'][idx] / 10000)
                if year == 2022:
                    df_interact.drop(idx,inplace=True)
            
            df_interact.drop(labels='Report_date',axis=1,inplace=True)
            
            corp_name_result = session.run("match (n) return distinct n.corp_name")
            corp_list = [result ["n.corp_name"] for result in corp_name_result]
            corp_list.remove(None)
            corp_list.sort()
            for i in range(len(df_interact)):
                corp_list.append(df_interact['Corp_name'].values[i])
            corp_list = dict.fromkeys(corp_list)
            corp_list = list(corp_list)
            selected_corps=[]
            selected_corp = st.selectbox('Select corporate to visualize', corp_list)
            selected_corps.append(selected_corp)

        # Choose the hop interval
        with col2:
            hop_interval = st.select_slider('Choose the hop interval',(1,2,3,4,5))
            
        # Cypher queries -> Tables -> Pandas DataFrame
        with driver.session(database=dbname) as session:          
            results_all_evt1 = session.run("""
                                            MATCH (corp:Corp)-[evt1:Evt1]->(rel1:Rel1)
                                            RETURN corp.corp_name, evt1.report_no, evt1.evt, rel1.rel1_name
                                            """)
        
            results_all_evt2 = session.run("""
                                            MATCH (corp:Corp)-[evt2:Evt2]->(rel2:Rel2)
                                            RETURN corp.corp_name, evt2.report_no, evt2.evt, rel2.rel2_name
                                            """)

            result_all_evt1_table = pd.DataFrame(results_all_evt1, columns=('Corp_name','Report_no','Event','Relation'))
            result_all_evt1_table = result_all_evt1_table[result_all_evt1_table['Relation'].astype(bool)]

            result_all_evt2_table = pd.DataFrame(results_all_evt2, columns=('Corp_name','Report_no','Event','Relation'))
            result_all_evt2_table = result_all_evt2_table[result_all_evt2_table['Relation'].astype(bool)]

            result_all_table = pd.concat([result_all_evt1_table, result_all_evt2_table])
            result_all_table = pd.concat([result_all_table, df_interact])
            result_all_table.reset_index()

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

            relation_table.columns = ['종목명','공시번호','공시종류','관계회사']
            
            gd = GridOptionsBuilder.from_dataframe(relation_table)

            auto_size = JsCode("""function(event){event.api.sizeColumnsToFit();}""")

            js = JsCode("""function(e) {let api = e.api; let rowIndex = e.rowIndex; let col = e.column.colId;
                            let rowNode = api.getDisplayedRowAtIndex(rowIndex); console.log("column index: " + col + ", row index: " + rowIndex);};""")    

            gd.configure_default_column(groupable=True, editable=True)
            gd.configure_grid_options(onCellClicked = js)
            gd.configure_columns(relation_table)
            gd.configure_pagination(paginationAutoPageSize=False,paginationPageSize=5)
            gd.configure_selection(selection_mode = 'single')
            gd.configure_auto_height()
            gridOptions = gd.build()



            return_aggrid = AgGrid(relation_table, gridOptions=gridOptions, fit_columns_on_grid_load=True,
                                    width='100%', theme="balham", reload_data = False,
                                    columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,
                                    use_container_width=True, allow_unsafe_jscode=True)

            if return_aggrid.selected_rows:        
                click_row2 = return_aggrid.selected_rows[0]['공시번호']
                click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_aggrid.selected_rows[0]['공시번호'])
                print(click_url)

                webbrowser.open(click_url)
            
            else:
                click_row2 = None

            # Add nodes and edges to the PyVis network      
            net = Network(height='685px', width='100%', bgcolor='#222222', font_color='white', directed=True) 
            net.from_nx(G)
            # Generate network with specific layout settings
            net.repulsion(node_distance=155, central_gravity=0.2, spring_length=180, spring_strength=0.10, damping=0.97)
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
            components.html(HtmlFile.read(), height=700)
            
        with driver.session(database=dbname) as session:
            session.run("match (n) detach delete n")
    
    else:
        ## 
        dbname = "teamdb5"
        uri_param = "bolt://147.47.200.145:37687"
        user_param = "team5"
        pwd_param = "4gsds5"
        apoc_string = 'call apoc.load.jdbc("jdbc:postgresql://147.47.200.145:34543/teamdb5?user=team5&password=4gsds5",'
        ##

        cypher = apoc_string + '"relation") yield row create (:Rel2 {rel2_name:row.rel2_name,rel2:row.rel2})<-[:Evt2 {evt:row.evt, report_no:row.report_no}]-(:Corp {corp_name:row.corp_name, corp_code:row.corp_code, stock_code:row.stock_code})-[:Evt1 {evt:row.evt, report_no:row.report_no}]->(:Rel1 {rel1_name:row.rel1_name, rel1:row.rel1})'

        driver = GraphDatabase.driver(uri_param, auth = basic_auth(user = user_param,password = pwd_param))
        session = driver.session(database=dbname)
        session.run(cypher)
        
        col1, col2 = st.columns([2,1])
        # Select corporate to visualize
        with col1:
            df_interact = pd.read_csv('data/example_relations.csv')
            df_interact.drop(labels='Report_date',axis=1,inplace=True)
            
            corp_name_result = session.run("match (n) return distinct n.corp_name")
            corp_list = [result ["n.corp_name"] for result in corp_name_result]
            corp_list.remove(None)
            corp_list.sort()
            for i in range(len(df_interact)):
                corp_list.append(df_interact['Corp_name'].values[i])
            corp_list = dict.fromkeys(corp_list)
            corp_list = list(corp_list)
            selected_corps=[]
            selected_corp = st.selectbox('Select corporate to visualize', corp_list)
            selected_corps.append(selected_corp)

        # Choose the hop interval
        with col2:
            hop_interval = st.select_slider('Choose the hop interval',(1,2,3,4,5))
            
        # Cypher queries -> Tables -> Pandas DataFrame
        with driver.session(database=dbname) as session:          
            results_all_evt1 = session.run("""
                                            MATCH (corp:Corp)-[evt1:Evt1]->(rel1:Rel1)
                                            RETURN corp.corp_name, evt1.report_no, evt1.evt, rel1.rel1_name
                                            """)
        
            results_all_evt2 = session.run("""
                                            MATCH (corp:Corp)-[evt2:Evt2]->(rel2:Rel2)
                                            RETURN corp.corp_name, evt2.report_no, evt2.evt, rel2.rel2_name
                                            """)

            result_all_evt1_table = pd.DataFrame(results_all_evt1, columns=('Corp_name','Report_no','Event','Relation'))
            result_all_evt1_table = result_all_evt1_table[result_all_evt1_table['Relation'].astype(bool)]

            result_all_evt2_table = pd.DataFrame(results_all_evt2, columns=('Corp_name','Report_no','Event','Relation'))
            result_all_evt2_table = result_all_evt2_table[result_all_evt2_table['Relation'].astype(bool)]

            result_all_table = pd.concat([result_all_evt1_table, result_all_evt2_table])
            result_all_table = pd.concat([result_all_table, df_interact])
            result_all_table.reset_index()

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

            relation_table.columns = ['종목명','공시번호','공시종류','관계회사']
            
            
            gd = GridOptionsBuilder.from_dataframe(relation_table)

            auto_size = JsCode("""function(event){event.api.sizeColumnsToFit();}""")

            js = JsCode("""function(e) {let api = e.api; let rowIndex = e.rowIndex; let col = e.column.colId;
                            let rowNode = api.getDisplayedRowAtIndex(rowIndex); console.log("column index: " + col + ", row index: " + rowIndex);};""")    

            gd.configure_default_column(groupable=True, editable=True)
            gd.configure_grid_options(onCellClicked = js)
            gd.configure_columns(relation_table)
            gd.configure_pagination(paginationAutoPageSize=False,paginationPageSize=5)
            gd.configure_selection(selection_mode = 'single')
            gd.configure_auto_height()
            gridOptions = gd.build()



            return_aggrid = AgGrid(relation_table, gridOptions=gridOptions, fit_columns_on_grid_load=True,
                                    width='100%', theme="balham", reload_data = False,
                                    columns_auto_size_mode = ColumnsAutoSizeMode.FIT_ALL_COLUMNS_TO_VIEW,
                                    use_container_width=True, allow_unsafe_jscode=True)

            if return_aggrid.selected_rows:        
                click_row2 = return_aggrid.selected_rows[0]['공시번호']
                click_url = "http://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + str(return_aggrid.selected_rows[0]['공시번호'])
                print(click_url)

                webbrowser.open(click_url)
            
            else:
                click_row2 = None

            # Add nodes and edges to the PyVis network      
            net = Network(height='685px', width='100%', bgcolor='#222222', font_color='white', directed=True) 
            net.from_nx(G)
            # Generate network with specific layout settings
            net.repulsion(node_distance=155, central_gravity=0.2, spring_length=180, spring_strength=0.10, damping=0.97)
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
            components.html(HtmlFile.read(), height=700)
            
        with driver.session(database=dbname) as session:
            session.run("match (n) detach delete n")


    