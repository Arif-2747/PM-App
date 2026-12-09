"""GreenSpec AI | Streamlit entry point."""
from pathlib import Path
from html import escape
import os, re
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from greenspec.engine import (Product, materials, assess, examples, database_rows, database_csv, WEIGHTS, ANCHORS, PROCESSES, CATEGORIES, MARKETS, SOURCE, RECYCLE_SOURCE, material_scores, weighted)
from greenspec.advice import recommend, MODEL
from greenspec.report import build_pdf

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='GreenSpec AI | Design with impact',page_icon='🌿',layout='wide',initial_sidebar_state='expanded')
# The CSS is local and static; no remote scripts, fonts or assets.
st.markdown('<style>'+ (ROOT/'assets/style.css').read_text()+'</style>',unsafe_allow_html=True)
MATS=materials(); EXAMPLES=examples()
PAGES=['Overview','New assessment','Materials lab','Methodology']

def settings():
    key=os.environ.get('GEMINI_API_KEY','');model=os.environ.get('GEMINI_MODEL',MODEL)
    try:
        key=st.secrets.get('GEMINI_API_KEY',key);model=st.secrets.get('GEMINI_MODEL',model)
    except (FileNotFoundError,KeyError):pass
    # Streamlit raises StreamlitSecretNotFoundError (FileNotFoundError in current versions).
    except Exception:pass
    key=str(key or '').strip();model=str(model or MODEL).strip()
    if key=='YOUR_GEMINI_API_KEY':key=''
    return key,model
API_KEY,API_MODEL=settings()

def html(s):st.markdown(s,unsafe_allow_html=True)
def safe(s):return escape(str(s),quote=True).replace('\n','<br>')
def heading(kicker,title,body):html(f'<div class="gs-heading"><div class="gs-eyebrow">{safe(kicker)}</div><h1>{safe(title)}</h1><p>{safe(body)}</p></div>')
def navigate(page):st.session_state.nav=page
def color(score):return '#247a55' if score>=65 else '#b38b36' if score>=45 else '#b86d4e'
def clean_filename(name):return re.sub(r'[^A-Za-z0-9_-]+','-',name).strip('-')[:60] or 'product'

BRAND='''<div class="gs-brand"><div class="gs-brand-icon"><svg width="27" height="27" viewBox="0 0 36 36" fill="none" aria-hidden="true"><path d="M8 26C7 12 16 7 29 7c1 14-7 21-18 20" stroke="currentColor" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/><path d="M7 30c4-8 10-13 17-16" stroke="currentColor" stroke-width="2.7" stroke-linecap="round"/></svg></div><div><div class="gs-brand-name">GreenSpec<span style="color:#247a55"> AI</span></div><div class="gs-brand-sub">Design with impact</div></div></div>'''
with st.sidebar:
    html(BRAND)
    st.caption('WORKSPACE')
    page=st.radio('Workspace',PAGES,key='nav',label_visibility='collapsed')
    st.divider()
    html(f'<div class="gs-status"><span class="gs-dot {"" if API_KEY else "off"}"></span><b>{"Gemini configured" if API_KEY else "Offline mode ready"}</b><br>{"AI availability is checked when requested." if API_KEY else "Curated recommendations work without a key."}</div>')
    st.caption('EDUCATIONAL PROTOTYPE · v1.0')
    st.caption('Indicative material screening, not certified LCA.')

# Widget defaults are set before widgets are instantiated. Examples are loaded by callback.
def load_example():
    e=EXAMPLES[st.session_state.example_choice]
    for k,v in [('product_name',e['name']),('material_choice',e['material_id']),('process_choice',e['process']),('market_choice',e['market']),('category_choice',e['category']),('product_desc',e['description'])]:st.session_state[k]=v

def overview():
    html('''<div class="gs-hero"><div><span class="gs-pill">✳ &nbsp; Sustainable design intelligence</span><h1>Better materials.<br><em>Better decisions.</em></h1><p>Explore the environmental implications of product design, discover practical alternatives and check relevant sustainability requirements — all in one clear workspace.</p></div><div class="gs-orbit"><svg viewBox="0 0 260 260" role="img" aria-label="Animated sustainability indicators"><defs><radialGradient id="center"><stop stop-color="#d9ef91" stop-opacity=".19"/><stop offset="1" stop-color="#d9ef91" stop-opacity="0"/></radialGradient></defs><circle cx="130" cy="130" r="105" fill="url(#center)" stroke="#e6f5cb" stroke-opacity=".2"/><circle cx="130" cy="130" r="81" fill="none" stroke="#d9ef91" stroke-opacity=".3" stroke-dasharray="4 7"/><circle cx="130" cy="130" r="58" fill="#ffffff0b" stroke="#ffffff35"/><g class="gs-spin"><circle cx="130" cy="25" r="8" fill="#d9ef91"/><circle cx="130" cy="235" r="5" fill="#e0f3bf"/><circle cx="49" cy="130" r="5" fill="#ffffff"/><circle cx="211" cy="130" r="5" fill="#d9ef91"/></g><g class="gs-float" fill="none" stroke="#d9ef91" stroke-width="3.3" stroke-linecap="round" stroke-linejoin="round"><path d="M105 151c-5-29 12-47 49-49 3 33-14 51-42 51"/><path d="M103 161c8-17 22-32 40-44"/></g></svg></div></div>''')
    a,b,c=st.columns([1.2,1.2,2]);a.button('Start an assessment →',type='primary',use_container_width=True,on_click=navigate,args=('New assessment',));b.button('Explore materials',use_container_width=True,on_click=navigate,args=('Materials lab',))
    html(f'<div class="gs-kpis"><div class="gs-kpi"><strong>{len(MATS)}</strong><span>Material references</span></div><div class="gs-kpi"><strong>4</strong><span>Environmental indicators</span></div><div class="gs-kpi"><strong>3</strong><span>Market frameworks</span></div></div>')
    st.subheader('From product idea to actionable insight')
    cs=st.columns(3)
    for col,(n,t,d) in zip(cs,[('01 / ASSESS','Understand the impact','Enter a product and material. A transparent weighted model translates reference data into four indicators.'),('02 / EXPLORE','Find better directions','Compare material families, review two conditional alternatives and discover ways to improve production.'),('03 / REPORT','Share the evidence','Review the relevant regulatory references and export a clear, downloadable PDF screening report.')]):
        with col:html(f'<div class="gs-card"><div class="gs-card-number">{n}</div><h3>{t}</h3><p>{d}</p></div>')
    html('<div class="gs-note"><b>Built for early-stage decisions.</b> GreenSpec combines published reference ranges, transparent scoring and conditional design guidance. It does not claim verified environmental footprints or legal compliance.</div>')
    if st.session_state.get('last_result'):
        r=st.session_state['last_result'];st.subheader('Continue your latest assessment');st.write(f"{r['product']['name']} · {r['overall']:g}/100");st.button('Open latest results',on_click=navigate,args=('New assessment',))

def metric_card(k,v,m):
    if k=='Recyclability':ref=f"{m['recyclability_10']}/10 judgement-based rating"
    else:
        unit={'Carbon':'kg carbon footprint/kg','Energy':'MJ/kg','Water':'L/kg'}[k]
        ref=f"{m[k.lower()+'_low']:g}–{m[k.lower()+'_high']:g} {unit}"
    html(f'<div class="gs-metric"><div class="gs-metric-row"><span class="gs-metric-label">{k}</span><span class="gs-metric-value">{v:g}<small> /100</small></span></div><div class="gs-track"><div class="gs-fill" style="width:{v:.1f}%;background:{color(v)}"></div></div><small>{safe(ref)} · {WEIGHTS[k]*100:g}% weight</small></div>')

def radar(series):
    labels=list(WEIGHTS);fig=go.Figure();palette=['#247a55','#c39a3e','#6786a3','#a36d83']
    for i,(name,vals) in enumerate(series):
        values=[vals[k] for k in labels];fig.add_trace(go.Scatterpolar(r=values+[values[0]],theta=labels+[labels[0]],name=name,fill='toself' if len(series)==1 else 'none',line=dict(color=palette[i%len(palette)],width=2.5),marker=dict(size=6),hovertemplate='%{theta}: %{r:.1f}/100<extra>%{fullData.name}</extra>'))
    fig.update_layout(height=330,margin=dict(l=40,r=40,t=20,b=40),paper_bgcolor='rgba(0,0,0,0)',font=dict(color='#193329'),polar=dict(bgcolor='#f4f8f2',radialaxis=dict(range=[0,100],tickvals=[25,50,75,100],tickfont=dict(size=10),gridcolor='#d7e4d8'),angularaxis=dict(gridcolor='#d7e4d8')),showlegend=len(series)>1,legend=dict(orientation='h',y=-.12))
    return fig

def result_view(r,a):
    p=r['product'];m=r['material'];score=r['overall'];v=r['metrics'];st.divider()
    html(f'<div class="gs-result"><div class="gs-ring" style="--value:{score:.1f}%;--ring:{color(score)}" role="img" aria-label="Score {score:g} out of 100"><div class="gs-ring-inner"><div class="gs-ring-num">{score:g}</div><div class="gs-ring-unit">OUT OF 100</div></div></div><div><div class="gs-eyebrow">ASSESSMENT RESULT</div><h2>{safe(p["name"])}</h2><p>{safe(m["material"])} · {safe(p["process"])} · {safe(p["market"])}</p><div class="gs-band" style="color:{color(score)}">{safe(r["band"])}</div><p>Reference-range sensitivity: {r["range"][0]:g}–{r["range"][1]:g}/100. Higher is better.</p></div></div>')
    st.caption('Material-only screening. Process and market inform recommendations and regulatory review, not the numerical score.')
    st.subheader('Environmental indicators')
    c1,c2=st.columns([1,1.25])
    with c1:
        for k,val in v.items():metric_card(k,val,m)
    with c2:
        chart=st.radio('Chart view',['Radar','Bar chart'],horizontal=True,key='result_chart',label_visibility='collapsed')
        if chart=='Radar':
            fig=radar([(m['material'],v)])
        else:
            fig=go.Figure(go.Bar(x=list(v),y=list(v.values()),marker_color=[color(x) for x in v.values()],text=[f'{x:g}' for x in v.values()],textposition='outside',hovertemplate='%{x}: %{y:.1f}/100<extra></extra>'))
            fig.update_layout(height=330,margin=dict(l=20,r=20,t=25,b=45),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#193329'),yaxis=dict(range=[0,108],title='Score /100',gridcolor='#dce6dc'))
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='result_chart_plot')
        html(f'<div class="gs-note">{safe(m["notes"])}<br><b>Data:</b> Ashby / Ansys Granta EduPack (2021), Table A10, p. {m["source_page"]}.</div>')
    weakest=min(v,key=v.get);st.caption(f'Lowest indicator: {weakest} ({v[weakest]:g}/100). A priority to investigate, not proof of product-level impact.')
    tab1,tab2,tab3=st.tabs(['Design recommendations','Regulatory screening','Report & evidence'])
    with tab1:
        html(f'<div class="gs-note"><b>{safe(a["mode"])}</b> · {safe(a["note"])}</div>')
        cols=st.columns(2)
        for idx,(col,item) in enumerate(zip(cols,a['alternatives']),1):
            with col:html(f'<div class="gs-advice"><small>DESIGN DIRECTION {idx:02d}</small><h3>{safe(item["material"])}</h3><p>{safe(item["why"])}</p><p class="gs-caution"><b>Validate:</b> {safe(item["tradeoff"])}</p></div>')
        html(f'<div class="gs-advice"><small>PROCESS IMPROVEMENT</small><p>{safe(a["process"])}</p></div>')
        st.caption('Alternatives are conditional ideas, not validated drop-in replacements. Verify performance, safety and product requirements.')
    with tab2:
        st.write('Potentially relevant references. Review exact product scope, dates, exemptions and local implementing rules before making compliance claims.')
        for rule in r['rules']:
            with st.expander(f"{rule['market']} · {rule['title']}",expanded=rule['relevance']=='Review'):
                st.caption(f"{rule['relevance']} · {rule['type']}");st.write(rule['summary']);st.link_button('Read primary reference ↗',rule['url'])
    with tab3:
        st.write('The report includes product inputs, four indicators, scoring rationale, design suggestions, regulatory references and limitations.')
        if 'last_pdf' not in st.session_state:st.session_state.last_pdf=build_pdf(r,a)
        st.download_button('Download GreenSpec report (PDF) ↓',st.session_state.last_pdf,file_name=f"GreenSpec-{clean_filename(p['name'])}.pdf",mime='application/pdf',type='primary',use_container_width=True)
        st.markdown('**Evidence**')
        st.markdown(f'[Engineering material reference (Table A10, p. {m["source_page"]})]({SOURCE}) · [Recycling guidance]({RECYCLE_SOURCE})')
        st.caption('Data are published generic material ranges. They are not supplier declarations or measurements of the submitted product.')
    st.divider()
    st.caption('PDF includes the same assessment displayed above. AI does not modify the deterministic score.')

def assessment_page():
    heading('01 / Product assessment','Assess a product','Start with its primary material and manufacturing process. The score is an indicative screening tool, designed to support early design decisions.')
    ex1,ex2=st.columns([3,1]);
    with ex1:st.selectbox('Try a real-world example',list(range(len(EXAMPLES))),format_func=lambda i:EXAMPLES[i]['name'],key='example_choice')
    with ex2:st.write('');st.button('Load example',on_click=load_example,use_container_width=True)
    with st.form('assessment_form'):
        st.markdown('#### Product details')
        name=st.text_input('Product name',placeholder='e.g. Reusable water bottle',max_chars=100,key='product_name')
        a,b=st.columns(2)
        with a:mat=st.selectbox('Primary material',list(MATS),format_func=lambda i:MATS[i].material,key='material_choice');process=st.selectbox('Manufacturing process',PROCESSES,key='process_choice')
        with b:market=st.selectbox('Target market',MARKETS,key='market_choice');cat=st.selectbox('Product category',CATEGORIES,key='category_choice')
        description=st.text_area('Product description (optional)',placeholder='Intended use, grade, construction or design constraints…',max_chars=600,height=90,key='product_desc')
        if API_KEY:
            enabled=st.checkbox('Generate Gemini AI recommendations',value=True,help='Product inputs are sent to Google Gemini when this is enabled. Do not submit confidential information.');st.caption('If enabled, product inputs are sent to Gemini. Free-tier data may be used to improve Google products. Do not enter confidential data.')
        else:
            enabled=False;st.caption('Gemini is not configured. All features still work using curated design recommendations.')
        submitted=st.form_submit_button('Analyse product →',type='primary',use_container_width=True)
    if submitted:
        try:p=Product(name.strip(),mat,process,market,cat,description.strip());r=assess(p)
        except ValueError as e:st.error(str(e))
        else:
            # Avoid repeated calls for the same inputs in the current session.
            previous=st.session_state.get('last_result');prev_advice=st.session_state.get('last_advice')
            if previous and previous['product']==r['product'] and prev_advice and prev_advice['mode']=='Gemini AI' and enabled:a=prev_advice
            else:
                with st.spinner('Calculating indicators and preparing recommendations…'):
                    a=recommend(r,API_KEY,API_MODEL,enabled=enabled)
            st.session_state.last_result=r;st.session_state.last_advice=a;st.session_state.pop('last_pdf',None)
            st.success('Assessment ready. Scroll down to explore your results.')
    if st.session_state.get('last_result'):result_view(st.session_state.last_result,st.session_state.last_advice)
    else:html('<div class="gs-note"><b>Tip:</b> Select a demo example and load it to try the full workflow without typing anything.</div>')

def materials_page():
    heading('02 / Materials lab','Explore the material library','Compare reference environmental properties and screening scores. Higher scores indicate lower reference impacts or stronger recycling potential, not functional equivalence.')
    rows=database_rows();df=pd.DataFrame(rows);a,b=st.columns([1,1]);
    with a:search=st.text_input('Search materials',placeholder='e.g. steel, PET, glass')
    with b:cat=st.selectbox('Material family',['All']+sorted(df.category.unique().tolist()))
    filtered=df.copy()
    if search:filtered=filtered[filtered.material.str.contains(search,case=False,regex=False)|filtered.notes.str.contains(search,case=False,regex=False)]
    if cat!='All':filtered=filtered[filtered.category==cat]
    st.caption(f'{len(filtered)} of {len(df)} materials · midpoint values shown; original ranges are in the CSV.')
    cols=['material','category','overall_100','carbon_kg_per_kg','energy_mj_per_kg','water_l_per_kg','recyclability_10']
    st.dataframe(filtered[cols].sort_values('material'),hide_index=True,use_container_width=True,column_config={'material':'Material','category':'Family','overall_100':st.column_config.ProgressColumn('Score /100',min_value=0,max_value=100,format='%.1f'),'carbon_kg_per_kg':st.column_config.NumberColumn('Carbon (kg/kg)',format='%.2f'),'energy_mj_per_kg':st.column_config.NumberColumn('Energy (MJ/kg)',format='%.1f'),'water_l_per_kg':st.column_config.NumberColumn('Water (L/kg)',format='%.1f'),'recyclability_10':st.column_config.NumberColumn('Recyclability /10',format='%d')})
    st.download_button('Download complete materials database (CSV) ↓',database_csv(),file_name='GreenSpec_Materials_Database.csv',mime='text/csv')
    st.divider();st.subheader('Compare design candidates')
    selected=st.multiselect('Choose up to three materials',list(MATS),default=['pet','glass'],format_func=lambda x:MATS[x].material,max_selections=3)
    if selected:
        values=[(MATS[k].material,material_scores(MATS[k])) for k in selected]
        st.plotly_chart(radar(values),use_container_width=True,config={'displayModeBar':False},key='compare_radar')
        compare=go.Figure()
        for name,s in values:compare.add_trace(go.Bar(name=name,x=list(WEIGHTS),y=list(s.values()),hovertemplate='%{x}: %{y:.1f}<extra>%{fullData.name}</extra>'))
        compare.update_layout(barmode='group',height=320,margin=dict(l=20,r=20,t=10,b=55),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',colorway=['#247a55','#c39a3e','#6786a3'],font=dict(color='#193329'),yaxis=dict(range=[0,100],title='Score /100',gridcolor='#dce6dc'),legend=dict(orientation='h',y=-.2));st.plotly_chart(compare,use_container_width=True,config={'displayModeBar':False},key='compare_bars')
        st.caption('A higher score does not establish suitability: compare the same functional service, mass, lifetime and required properties.')
        for k in selected:
            m=MATS[k]
            with st.expander(m.material):st.write(m.notes);st.markdown(f'[Reference: Table A10, p. {m.source_page}]({SOURCE})')
    else:st.info('Select a material to view its indicators.')

def methodology():
    heading('03 / Evidence & method','A transparent scoring model','The same material always produces the same numerical result. AI is used for design suggestions only.')
    st.markdown('### 1. Environmental data')
    st.write('The database uses representative midpoints from M. Ashby, Material property data for engineering materials, 5th edition (Ansys Granta EduPack, 2021), Table A10, pages 26–28. Generic ranges are educational benchmarks, not measured supplier values. HDPE and LDPE use generic polyethylene; copper alloy is a proxy for copper wire.')
    st.markdown(f'[View published material-property reference]({SOURCE})')
    st.write('Recyclability uses a team-editable ordinal judgement, informed by common collection and recovery pathways. This is not an observed recycling percentage or a UAE/EU acceptance guarantee.')
    st.markdown(f'[EPA common recyclables guidance]({RECYCLE_SOURCE})')
    st.markdown('### 2. Weighted model')
    st.latex(r'S = 0.40 C + 0.30 R + 0.20 E + 0.10 W')
    st.write('C, R, E and W are the carbon, recyclability, energy and water scores on a 0–100 scale. Carbon has the largest weight as an explicit project design choice. Recyclability supports circular design; energy and water represent material production resource demand. Weights are not taken from an industry standard.')
    st.dataframe(pd.DataFrame([{'Indicator':k,'Weight':f'{w*100:g}%','Basis':'Ordinal rating × 10' if k=='Recyclability' else 'Fixed piecewise-linear scoring anchors'} for k,w in WEIGHTS.items()]),hide_index=True,use_container_width=True)
    st.markdown('### 3. Scoring anchors')
    st.write('Lower reference carbon, energy and water demand receive higher scores. Values between anchors use linear interpolation; values beyond the final anchor receive zero. Recyclability is a 0–10 rating multiplied by 10.')
    for k,anchors in ANCHORS.items():
        with st.expander(f'{k} anchor values'):
            st.dataframe(pd.DataFrame(anchors,columns=[{'Carbon':'kg carbon footprint/kg','Energy':'MJ/kg','Water':'L/kg'}[k],'Score /100']),hide_index=True,use_container_width=True)
    st.markdown('**Recyclability judgement rubric**')
    st.dataframe(pd.DataFrame([('9–10','Established dedicated recovery or valuable segregated scrap'),('7–8','Often collected, but form and local systems matter'),('5–6','Conditional or specialist recovery; downcycling possible'),('3–4','Limited practical recovery or difficult sorting'),('0–2','Very difficult recovery or composite separation')],columns=['Rating /10','Interpretation']),hide_index=True,use_container_width=True)
    st.markdown('### 4. Regulatory and AI boundaries')
    st.write('The UAE and EU screens show product-dependent legal and policy references, plus relevant international standards. The app does not infer legal compliance. Gemini receives the supplied product details and proposes two alternatives and a process improvement; if disabled or unavailable, curated recommendations are shown instead.')
    st.markdown('### 5. Limitations')
    html('<div class="gs-note">The score is a per-kg material reference, not a product life-cycle assessment. It does not quantify finished mass, transport, manufacturing energy, use, disposal, water scarcity, service life, biogenic storage or supplier-specific factors. The sensitivity range uses published low/high inputs only, not statistical uncertainty. Compare functionally equivalent designs and seek engineering and regulatory validation before acting.</div>')
    st.markdown('[ISO 14040 LCA framework](https://www.iso.org/standard/37456.html) · [ISO 14021 environmental claims](https://www.iso.org/standard/14021) · [Gemini pricing and data usage](https://ai.google.dev/gemini-api/docs/pricing)')

if page=='Overview':overview()
elif page=='New assessment':assessment_page()
elif page=='Materials lab':materials_page()
else:methodology()
html('<div class="gs-footer"><span>GREENSPEC AI / Educational screening</span><span>Transparent data · Responsible design · v1.0</span></div>')
