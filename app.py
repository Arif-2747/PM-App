"""GreenSpec AI v2 — interface layer. Engine, data, advice and report modules unchanged."""
from pathlib import Path
from html import escape
import os
import re
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from greenspec.engine import (Product, materials, assess, examples, database_rows,
    database_csv, WEIGHTS, ANCHORS, PROCESSES, CATEGORIES, MARKETS, SOURCE,
    RECYCLE_SOURCE, material_scores, weighted)
from greenspec.advice import recommend, MODEL
from greenspec.report import build_pdf

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='GreenSpec — Material design studio', page_icon='▧',
                   layout='wide', initial_sidebar_state='expanded')
st.markdown('<style>' + (ROOT / 'assets/style.css').read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
MATS, EXAMPLES = materials(), examples()
PAGES = ['Overview', 'New assessment', 'Materials lab', 'Methodology']
INK, MUTED, GREEN, PAPER, LINE = '#202b23', '#58645b', '#2e684d', '#f6f5ee', '#d9ddd2'
PALETTE = ['#2e684d', '#bd6d42', '#8473ae']
LABELS = {'Carbon': 'Embodied carbon', 'Recyclability': 'Recyclability', 'Energy': 'Embodied energy', 'Water': 'Water demand'}
UNITS = {'Carbon':'kg carbon footprint/kg', 'Energy':'MJ/kg', 'Water':'L/kg'}


def settings():
    key, model = os.environ.get('GEMINI_API_KEY', ''), os.environ.get('GEMINI_MODEL', MODEL)
    try:
        key = st.secrets.get('GEMINI_API_KEY', key)
        model = st.secrets.get('GEMINI_MODEL', model)
    except Exception:
        pass
    key, model = str(key or '').strip(), str(model or MODEL).strip()
    return ('' if key == 'YOUR_GEMINI_API_KEY' else key), model


API_KEY, API_MODEL = settings()


def html(s):
    # All user/model strings are escaped by safe() before interpolation.
    st.markdown(s, unsafe_allow_html=True)


def safe(s):
    return escape(str(s), quote=True).replace('\n', '<br>')


def fmt(n):
    return f'{n:,.2f}'.rstrip('0').rstrip('.')


def color(v):
    return '#326e51' if v >= 65 else '#9b6d25' if v >= 45 else '#b14e35'


def navigate(page):
    st.session_state.nav = page


def choose_example(i=None, go=False):
    if i is None:
        i = st.session_state.example_choice
    e = EXAMPLES[i]
    for k, v in [('product_name', e['name']), ('material_choice', e['material_id']),
                 ('process_choice', e['process']), ('market_choice', e['market']),
                 ('category_choice', e['category']), ('product_desc', e['description'])]:
        st.session_state[k] = v
    # A loaded example is a draft, not a newly completed assessment.
    st.session_state.pop('last_result', None)
    st.session_state.pop('last_advice', None)
    st.session_state.pop('last_pdf', None)
    st.session_state.example_notice = e['name']
    if go:
        navigate('New assessment')


def blank_draft():
    for k in ['product_name','material_choice','process_choice','market_choice','category_choice','product_desc',
              'last_result','last_advice','last_pdf','example_notice']:
        st.session_state.pop(k, None)


def clean_filename(name):
    return re.sub(r'[^A-Za-z0-9_-]+', '-', name).strip('-')[:60] or 'product'


# Local SVG linework: no remote image, font or script dependencies.
SHAPES = {
    'pet': '''<g><path d="M102 34h36v24l18 26c4 6 6 14 6 22v103q0 17-18 19H96q-18-2-18-19V106q0-13 6-22l18-26Z" fill="#fff" fill-opacity=".34"/><rect x="100" y="24" width="40" height="13" rx="3" fill="#28382a"/><path d="M104 27v7m8-7v7m8-7v7m8-7v7m8-7v7" stroke="#bfcda0" stroke-width="1"/><path d="M102 57h36M78 109h84M78 119h84M78 185h84M78 196h84M87 215q12-13 19 4m9 0q5-13 11 0m10 0q7-13 17-4"/><rect x="80" y="132" width="80" height="40" fill="#dae5b0"/><path d="M91 145h39m-39 7h27m-27 7h45" stroke-width="1.3"/><path d="M94 91v11m0 94v11m53-116v11" stroke-opacity=".5"/></g>''',
    'aluminium': '''<g><path d="M78 62Q78 50 92 46h56q14 4 14 16v130q0 15-13 19H91q-13-4-13-19Z" fill="#fff" fill-opacity=".42"/><ellipse cx="120" cy="53" rx="42" ry="12" fill="#d9dfd5"/><ellipse cx="120" cy="53" rx="31" ry="8"/><path d="M114 49q17-4 19 2l-9 6-10-2Z"/><path d="M78 86h84M78 176h84M90 197h60M93 74v14m54 89v13"/><path d="M79 103l82-11v53l-82 12Z" fill="#bd6d42" fill-opacity=".28"/><path d="M94 119h51m-51 8h36m-36 8h25"/></g>''',
    'steel': '''<g stroke-linejoin="round"><path d="M77 50 158 42l10 86-78 9Z" fill="#fff" fill-opacity=".42"/><path d="M88 126 160 119l31 38-78 15-40-20Z" fill="#dbe3cd"/><path d="m87 156-12 59m100-54 13 56m-70-48-4 45m33-59 6 37M78 54l12 72M158 47l7 76" stroke-width="7"/><path d="M94 66 148 60l6 50-52 6Z" fill="none" stroke-dasharray="3 4"/><path d="M113 172 191 157M73 152l40 20"/><path d="M75 215h12m95 2h14m-87-3h11" stroke-width="3"/></g>''',
    'glass': '''<g><path d="m55 62 112-20 19 149-113 21Z" fill="#fff" fill-opacity=".45"/><path d="m65 72 93-17 16 126-93 17Z" fill="#b9d8c7" fill-opacity=".55"/><path d="m64 135 60-78m-42 118 77-98m-57 121 68-86" stroke="#fff" stroke-width="6" stroke-opacity=".85"/><path d="m55 62 112-20 19 149-113 21Z" stroke-width="4"/><path d="m120 53 19 147M64 136l112-20" stroke-width="3"/></g>''',
    'copper': '''<g fill="none"><ellipse cx="112" cy="120" rx="62" ry="72" stroke="#b96b43" stroke-width="19"/><ellipse cx="112" cy="120" rx="47" ry="57" stroke="#d68e5b" stroke-width="9"/><ellipse cx="112" cy="120" rx="37" ry="46" stroke="#b96b43" stroke-width="8"/><path d="M117 74q72-26 76 28v63q0 20 26 28" stroke="#202b23" stroke-width="5"/><path d="M217 192l13 7" stroke="#b96b43" stroke-width="7"/></g>''',
    'concrete': '''<g stroke-linejoin="round"><path d="m50 91 85-37 65 37-85 38Z" fill="#d8d8c8"/><path d="m50 91 65 38v77l-65-38Z" fill="#c1c4b4"/><path d="m115 129 85-38v77l-85 38Z" fill="#e2e4d9"/><path d="m68 92 29-13 24 13-29 13Z" fill="#788277"/><path d="m116 72 20-9 44 25-25 11Z" fill="#788277"/><path d="M57 151l51 30m14 8 69-31" stroke-dasharray="2 5"/></g>''',
    'ldpe': '''<g><path d="M60 84h38V43h44v41h38l17 127H43Z" fill="#fff" fill-opacity=".45"/><path d="M98 84v21h44V84M50 191h140M70 94l-5 80m105-80 5 80"/><path d="M104 49h32v34h-32Z" fill="#dbe3cd"/><path d="m90 146 17-21 17 21h-10l6 10m12 2 10 18h-26m-8-10-10 10-13-22" stroke-width="2"/></g>''',
    'ps': '''<g><path d="M41 98q0-13 15-17l111-26q14-3 21 10l22 90q3 15-12 20L86 204q-17 4-22-12Z" fill="#fefdf7"/><path d="M57 102 171 74l20 78-113 29Z" fill="#d9dfd5"/><path d="M73 113l87-21 16 50-89 23Z" fill="#eef0e7"/><path d="M64 192l14-11m120-6-7-23"/></g>''',
    'wood': '''<g><path d="M88 38h64q13 0 13 13v30l23 28v93q0 17-17 17H69q-17 0-17-17v-93l23-28V51q0-13 13-13Z" fill="#ceae75" fill-opacity=".8"/><circle cx="120" cy="61" r="9" fill="#faf6e7"/><path d="M72 113q45-26 96 0M67 141q61-37 106-3M67 173q48-35 106-3M67 202q44-32 106-6" fill="none" stroke="#997249"/><ellipse cx="120" cy="157" rx="21" ry="10" fill="none" stroke="#997249"/></g>''',
    'paper': '''<g stroke-linejoin="round"><path d="m48 94 76-38 72 43-76 37Z" fill="#e4cc94"/><path d="m48 94 72 42v77l-72-42Z" fill="#c6a771"/><path d="m120 136 76-37v77l-76 37Z" fill="#ddc18a"/><path d="m84 76 72 42v77l-15 7v-77L70 83Z" fill="#faf1da"/><path d="m58 156 23 14m-23-7 23 14m-23-7 12 7" stroke-width="1.4"/><path d="M168 155v26m-8-17 8-9 8 9" stroke-width="2"/></g>''',
}


def specimen(mid, large=False):
    shape = SHAPES.get(mid, '''<g><path d="M49 91l77-38 66 36-76 39Z" fill="#e7e9d9"/><path d="M49 91l67 37v70l-67-38Z" fill="#bac8ae"/><path d="M116 128l76-39v70l-76 39Z" fill="#d7deca"/><path d="M61 105l43 24m-43-9 43 24m-43-9 43 24m-43-9 43 24" stroke-opacity=".6"/></g>''')
    # Separate nested viewBox allows the same drawing at small and large sizes.
    dimensions = '''<g stroke="#425442" stroke-width=".8" fill="none" opacity=".7"><path d="M35 35v190m-6-190h12m-12 190h12M49 236h143m-143-5v10m143-10v10"/><path d="M35 35l-2 6m2 184 2-6m12 11 6 2m137-2-6 2"/><path d="M120 16v9m-5-4h10M208 120h12m-6-6v12" stroke-dasharray="2 2"/></g>''' if large else ''
    return f'<svg class="gs-specimen {"large" if large else ""}" viewBox="0 0 240 250" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{dimensions}<g class="gs-object" stroke="#28382a" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{shape}</g></svg>'


BRAND = '''<div class="gs-brand"><span class="gs-logomark"><svg viewBox="0 0 36 36" fill="none" aria-hidden="true"><path d="M6 19 18 7l12 12-12 10Z" fill="#d8ed80"/><path d="M6 13 18 25 30 13M6 19l12 12 12-12M18 7v18" stroke="#273526" stroke-width="1.7" stroke-linejoin="round"/></svg></span><div><div class="gs-wordmark">greenspec<span>.</span></div><div class="gs-brand-sub">MATERIAL DESIGN STUDIO</div></div></div>'''
with st.sidebar:
    html(BRAND)
    html('<div class="gs-side-label">WORKSPACE <span>01 — 04</span></div>')
    page = st.radio('Workspace', PAGES, key='nav', label_visibility='collapsed',
                    format_func=lambda p: f'{PAGES.index(p)+1:02d}   {p}')
    html('<div class="gs-sidebar-rule"></div>')
    if st.session_state.get('last_result'):
        recent = st.session_state.last_result
        html(f'<div class="gs-side-label">LAST ASSESSMENT</div><div class="gs-side-recent"><b>{safe(recent["product"]["name"])}</b><span>{fmt(recent["overall"])}/100 · {safe(recent["band"])}</span></div>')
        if page != 'New assessment':
            st.button('Open assessment →', key='side_recent', on_click=navigate, args=('New assessment',), use_container_width=True)
    html(f'<div class="gs-side-status"><span class="gs-status-light {"" if API_KEY else "offline"}"></span><div><b>{"Gemini configured" if API_KEY else "Offline ready"}</b><p>{"Connection checked on analysis." if API_KEY else "Curated design guidance available."}</p></div></div>')
    html('<div class="gs-side-foot">GREENSPEC / V2.0<br>Educational screening · not certified LCA</div>')


def topbar(section):
    html(f'<div class="gs-topbar"><span>STUDIO / {safe(section.upper())}</span><span><i></i> REFERENCE DATA <b>·</b> V2.0</span></div>')


def heading(kicker, title, body):
    html(f'<div class="gs-heading"><div class="gs-kicker">{safe(kicker)}</div><h1>{safe(title)}</h1><p>{safe(body)}</p></div>')


def section(title, number, subtitle=''):
    html(f'<div class="gs-section"><div><span class="gs-kicker">{safe(number)}</span><h2>{safe(title)}</h2></div>{f"<p>{safe(subtitle)}</p>" if subtitle else ""}</div>')


def note(title, body):
    html(f'<div class="gs-note"><b>{safe(title)}</b><span>{safe(body)}</span></div>')


def score_scale(score, limits=None):
    range_html = ''
    if limits:
        lo, hi = limits
        range_html = f'<span class="gs-scale-range" style="left:{lo:.2f}%;width:{max(hi-lo,.7):.2f}%"></span>'
    return f'<div class="gs-scale" role="img" aria-label="Score {score:g} out of 100"><div class="gs-scale-track">{range_html}<span class="gs-scale-marker" style="left:{score:.2f}%"></span></div><div class="gs-scale-labels"><span>0</span><span>45</span><span>65</span><span>80</span><span>100</span></div></div>'


def overview():
    topbar('Overview')
    r = assess(Product(**EXAMPLES[0]))
    html(f'''<div class="gs-cover"><div class="gs-cover-copy"><div class="gs-kicker"><span class="gs-tiny-mark">◩</span> THE MATERIALS FIELD GUIDE / 001</div><h1>Start with<br>the <em>material.</em></h1><p>See how a product's primary material performs against four environmental indicators. Explore better directions before the design is locked in.</p><div class="gs-cover-index"><span><b>{len(MATS):02d}</b> material references</span><span><b>04</b> impact indicators</span><span><b>03</b> market frameworks</span></div></div><div class="gs-cover-art"><div class="gs-plate-top"><span>FIG. 01 / SPECIMEN</span><span>POLYMER · PET</span></div>{specimen('pet',True)}<div class="gs-plate-bottom"><div><span>EXAMPLE SCORE</span><strong>{fmt(r['overall'])}<small> /100</small></strong></div><div class="gs-plate-caption">PET water bottle<br><small>Illustration, not to scale</small></div></div></div></div>''')
    a,b = st.columns([1.18,1])
    with a: st.button('Start a new assessment  →', key='home_start', type='primary', on_click=navigate, args=('New assessment',), use_container_width=True)
    with b: st.button('Browse the material library', key='home_library', on_click=navigate, args=('Materials lab',), use_container_width=True)
    section('Pick a starting point', '01 / SAMPLE WORKBENCH', 'Real product types, preloaded for a quick walkthrough.')
    cols = st.columns(3)
    for col,i,kind in zip(cols,[0,2,3],['PACKAGING','FURNITURE','CONSTRUCTION']):
        e=EXAMPLES[i]; demo=assess(Product(**e))
        with col:
            html(f'<div class="gs-example"><div class="gs-example-art theme-{i}"><div class="gs-example-index">0{[0,2,3].index(i)+1} / {kind}</div>{specimen(e["material_id"])}<span class="gs-example-mark">↗</span></div><div class="gs-example-copy"><h3>{safe(e["name"])}</h3><p>{safe(MATS[e["material_id"]].category)} · {safe(e["market"])}</p><div class="gs-example-score"><b>{fmt(demo["overall"])}</b><span> /100 screening score</span></div></div></div>')
            st.button('Use this sample  →', key=f'home_ex_{i}', on_click=choose_example, args=(i,True), use_container_width=True)
    section('What goes into a result?', '02 / THE METHOD')
    html('''<div class="gs-process"><div><span>01</span><h3>Specify</h3><p>Product, material, production process and destination.</p></div><div><span>02</span><h3>Screen</h3><p>Published reference ranges and a fixed weighted score.</p></div><div><span>03</span><h3>Reconsider</h3><p>Compare alternatives and review design trade-offs.</p></div><div><span>04</span><h3>Document</h3><p>Download a screening report with sources and limitations.</p></div></div>''')
    note('A field guide, not a certificate.', 'Results are indicative, per-kg material screening values. They do not establish a complete life-cycle assessment or regulatory compliance.')


def metric_cards(r):
    m, v = r['material'], r['metrics']
    cards=[]
    for k, value in v.items():
        if k == 'Recyclability':
            raw=f'{m["recyclability_10"]}/10';unit='ordinal recovery rating';ref='Judgement-based, not a recycling rate'
        else:
            raw=f'{fmt((m[k.lower()+"_low"]+m[k.lower()+"_high"])/2)}';unit=UNITS[k];ref=f'{fmt(m[k.lower()+"_low"])}–{fmt(m[k.lower()+"_high"])} reference range'
        cards.append(f'<div class="gs-metric"><div class="gs-metric-top"><span>{LABELS[k]}</span><small>{WEIGHTS[k]*100:g}% WT.</small></div><div class="gs-metric-value">{fmt(value)}<small>/100</small></div><div class="gs-meter"><span style="width:{value:.1f}%;background:{color(value)}"></span></div><div class="gs-metric-raw"><b>{safe(raw)}</b> {safe(unit)}</div><div class="gs-metric-ref">{safe(ref)}</div></div>')
    html('<div class="gs-metric-grid">'+''.join(cards)+'</div>')


def radar(series):
    labels = list(WEIGHTS)
    fig=go.Figure()
    for i,(name, vals) in enumerate(series):
        values=[vals[k] for k in labels]
        fig.add_trace(go.Scatterpolar(r=values+[values[0]], theta=labels+[labels[0]],name=name,
            fill='toself' if len(series)==1 else 'none', fillcolor='rgba(46,104,77,.13)',
            line=dict(color=PALETTE[i%len(PALETTE)],width=2.6),marker=dict(size=7),
            hovertemplate='%{theta}: %{r:.1f}/100<extra>%{fullData.name}</extra>'))
    fig.update_layout(height=350,margin=dict(l=55,r=55,t=25,b=55),paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color=INK,family='Arial, sans-serif',size=12),
        polar=dict(bgcolor='#f4f5ed',radialaxis=dict(range=[0,100],tickvals=[25,50,75,100],tickfont=dict(size=10,color=MUTED),gridcolor=LINE),angularaxis=dict(gridcolor=LINE)),
        showlegend=len(series)>1,legend=dict(orientation='h',y=-.16,x=0))
    return fig


def bars(series):
    fig=go.Figure()
    for i,(name,vals) in enumerate(series):
        fig.add_trace(go.Bar(name=name,y=list(vals),x=list(vals.values()),orientation='h',
            marker_color=PALETTE[i%len(PALETTE)],text=[f'{v:.1f}' for v in vals.values()],
            textposition='auto',hovertemplate='%{y}: %{x:.1f}/100<extra>%{fullData.name}</extra>'))
    fig.update_layout(height=340,barmode='group',bargap=.36,margin=dict(l=15,r=25,t=15,b=35),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color=INK),
        xaxis=dict(range=[0,108],title='Score /100',gridcolor=LINE,zeroline=False),
        yaxis=dict(autorange='reversed'),showlegend=len(series)>1,legend=dict(orientation='h',y=-.2))
    return fig


def plot(fig,key):
    st.plotly_chart(fig,use_container_width=True,theme=None,config={'displayModeBar':False,'responsive':True},key=key)


def result_view(r,a):
    p,m,score,v=r['product'],r['material'],r['overall'],r['metrics']
    section('Your assessment', '02 / RESULTS', 'Higher scores indicate better screening performance.')
    html(f'''<div class="gs-result"><div class="gs-result-summary"><div class="gs-kicker">PRODUCT SCREENING / COMPLETE</div><h2>{safe(p['name'])}</h2><p>{safe(m['material'])} · {safe(p['process'])} · {safe(p['market'])}</p><div class="gs-result-drawing">{specimen(m['id'])}<span>Reference illustration</span></div></div><div class="gs-result-score"><div class="gs-kicker">OVERALL MATERIAL SCORE</div><div class="gs-big-score" style="color:{color(score)}">{fmt(score)}<small>/100</small></div><div class="gs-result-band" style="color:{color(score)}">{safe(r['band'])}</div>{score_scale(score,r['range'])}<p>Reference-range sensitivity <b>{fmt(r['range'][0])}–{fmt(r['range'][1])}</b> /100</p></div></div>''')
    note('Read this score correctly.', 'The numerical result uses only the primary material. The process and market influence recommendations and the regulatory review, not the score.')
    tabs=st.tabs(['Scorecard','Design directions','Market review','Report & evidence'])
    with tabs[0]:
        metric_cards(r)
        weakest=min(v,key=v.get)
        html(f'<div class="gs-insight"><span class="gs-insight-icon">↘</span><div><span class="gs-kicker">START HERE</span><h3>{LABELS[weakest]} is the lowest indicator.</h3><p>At {fmt(v[weakest])}/100, this is a useful direction to investigate. Validate the actual product and manufacturing conditions before changing the design.</p></div></div>')
        left,right=st.columns([1.05,1])
        with left:
            st.markdown('#### Impact profile')
            chart=st.radio('Chart view',['Radar','Bars'],horizontal=True,key='result_chart',label_visibility='collapsed')
            plot(radar([(m['material'],v)]) if chart=='Radar' else bars([(m['material'],v)]),'result_profile')
        with right:
            st.markdown('#### What if you switched materials?')
            st.caption('Try a numerical comparison without rerunning the AI.')
            candidates=[k for k in MATS if k!=m['id']]
            defaults=[k for k in candidates if MATS[k].category==m['category']] or candidates
            swap=st.selectbox('Compare with',candidates,index=candidates.index(defaults[0]),format_func=lambda k:MATS[k].material,key=f'swap_{m["id"]}')
            swap_score=round(weighted(material_scores(MATS[swap])),1);delta=round(swap_score-score,1)
            html(f'<div class="gs-swap"><div class="gs-swap-top"><span>Current</span><b>{fmt(score)}</b></div><div class="gs-meter"><span style="width:{score}%;background:#64786a"></span></div><div class="gs-swap-top"><span>{safe(MATS[swap].material)}</span><b>{fmt(swap_score)}</b></div><div class="gs-meter"><span style="width:{swap_score}%;background:#2e684d"></span></div><div class="gs-delta" style="color:{"#326e51" if delta>=0 else "#b14e35"}">{delta:+.1f} <small>screening points</small></div></div>')
            st.caption('Not a substitute recommendation. Different grades, masses, performance and service lives can reverse a product-level comparison.')
        with st.expander('Material reference & assumptions'):
            st.write(m['notes']);st.markdown(f'[Ashby / Ansys Granta EduPack (2021), Table A10, p. {m["source_page"]}]({SOURCE})')
    with tabs[1]:
        html(f'<div class="gs-source-strip"><span><i></i>{safe(a["mode"])}</span><p>{safe(a["note"])}</p></div>')
        cols=st.columns(2)
        for i,(col,item) in enumerate(zip(cols,a['alternatives']),1):
            with col:
                html(f'<div class="gs-direction"><span class="gs-kicker">DIRECTION 0{i}</span><h3>{safe(item["material"])}</h3><p>{safe(item["why"])}</p><div class="gs-tradeoff"><b>CHECK BEFORE SWITCHING</b><p>{safe(item["tradeoff"])}</p></div></div>')
        html(f'<div class="gs-process-tip"><span>03 / PROCESS</span><div><h3>Improve how it is made</h3><p>{safe(a["process"])}</p></div></div>')
        st.caption('These are conditional design ideas, not validated drop-in replacements. Verify safety, performance and product requirements.')
    with tabs[2]:
        relevant=sum(rule['relevance']=='Review' for rule in r['rules'])
        html(f'<div class="gs-market-head"><div><span class="gs-kicker">TARGET MARKET</span><h3>{safe(p["market"])}</h3></div><div><b>{relevant:02d}</b><span> references to review</span></div></div>')
        st.caption('Potentially relevant references, not legal compliance findings. Check product scope, dates, exemptions and local implementation.')
        for i,rule in enumerate(r['rules'],1):
            with st.expander(f'{i:02d} · {rule["title"]} — {rule["relevance"]}',expanded=rule['relevance']=='Review'):
                html(f'<div class="gs-rule-meta">{safe(rule["market"])} / {safe(rule["type"])}</div>')
                st.write(rule['summary']);st.link_button('Read primary reference ↗',rule['url'])
    with tabs[3]:
        left,right=st.columns([1,1.2])
        with left:
            html(f'<div class="gs-report-preview"><div class="gs-report-brand">greenspec.</div><div class="gs-kicker">PRODUCT SCREENING REPORT</div><h3>{safe(p["name"])}</h3><div class="gs-report-score">{fmt(score)}<small>/100</small></div><div class="gs-report-lines"><i></i><i></i><i></i><i></i></div><p>Material indicators · Design directions · Market references</p><span>PDF / GENERATED FROM THIS ASSESSMENT</span></div>')
        with right:
            st.markdown('#### Take your findings with you')
            st.write('The PDF includes the same product inputs, scoring rationale, design suggestions, regulatory references and limitations as this assessment.')
            if 'last_pdf' not in st.session_state:
                st.session_state.last_pdf=build_pdf(r,a)
            st.download_button('Download assessment PDF  ↓',st.session_state.last_pdf,file_name=f'GreenSpec-{clean_filename(p["name"])}.pdf',mime='application/pdf',type='primary',use_container_width=True)
            st.markdown(f'[Material reference, Table A10 (p. {m["source_page"]})]({SOURCE})  \n[Recycling guidance]({RECYCLE_SOURCE})')
            st.caption('Generic published material ranges, not supplier-specific declarations or product measurements.')


def assessment_page():
    topbar('Assessment')
    heading('01 / PRODUCT WORKBENCH','Make a material decision.','Define the product you want to screen. Start from scratch or load a sample; only a submitted assessment generates recommendations.')
    if st.session_state.get('last_result') and 'product_name' not in st.session_state:
        previous=st.session_state.last_result['product']
        for widget,field in [('product_name','name'),('material_choice','material_id'),('process_choice','process'),('market_choice','market'),('category_choice','category'),('product_desc','description')]:
            st.session_state[widget]=previous[field]
    a,b=st.columns([3,1])
    with a:
        st.selectbox('Sample products',list(range(len(EXAMPLES))),format_func=lambda i:EXAMPLES[i]['name'],key='example_choice')
    with b:
        html('<div class="gs-widget-spacer"></div>')
        st.button('Load sample',on_click=choose_example,use_container_width=True)
    if st.session_state.get('example_notice'):
        st.caption(f'Loaded sample: {st.session_state.pop("example_notice")}. Review the fields and run the assessment.')
    main,aside=st.columns([1.75,1],gap='large')
    with main:
        with st.form('assessment_form'):
            html('<div class="gs-form-head"><span class="gs-kicker">01 / INPUTS</span><h2>Product specification</h2><span>All fields except description are required.</span></div>')
            name=st.text_input('Product name',placeholder='e.g. Reusable water bottle',max_chars=100,key='product_name')
            aa,bb=st.columns(2)
            with aa:
                mat=st.selectbox('Primary material',list(MATS),format_func=lambda i:MATS[i].material,key='material_choice')
                process=st.selectbox('Manufacturing process',PROCESSES,key='process_choice')
            with bb:
                market=st.selectbox('Target market',MARKETS,key='market_choice')
                cat=st.selectbox('Product category',CATEGORIES,key='category_choice')
            description=st.text_area('Description (optional)',placeholder='Intended use, grade, construction or design constraints…',max_chars=600,height=100,key='product_desc')
            if API_KEY:
                enabled=st.checkbox('Include Gemini design recommendations',value=True,help='Product inputs are sent to Google Gemini if enabled.')
                st.caption('If enabled, product inputs are sent to Gemini. Free-tier data may be used to improve Google products. Do not submit confidential information.')
            else:
                enabled=False
                st.caption('Offline mode: scores, reports and curated recommendations work without a Gemini API key.')
            submitted=st.form_submit_button('Run assessment  →',type='primary',use_container_width=True)
        st.button('Clear inputs & previous result',key='clear_form',on_click=blank_draft)
    with aside:
        html('''<div class="gs-input-guide"><div class="gs-kicker">YOUR SCREENING LENS</div><h3>Four indicators.<br>One material score.</h3><p>Scores are fixed, reproducible and independent of AI.</p><div class="gs-weightbar"><span style="flex:40;background:#2e684d"></span><span style="flex:30;background:#89a85b"></span><span style="flex:20;background:#c3a260"></span><span style="flex:10;background:#bd6d42"></span></div><div class="gs-weight-list"><div><i style="background:#2e684d"></i>Carbon<b>40%</b></div><div><i style="background:#89a85b"></i>Recyclability<b>30%</b></div><div><i style="background:#c3a260"></i>Energy<b>20%</b></div><div><i style="background:#bd6d42"></i>Water<b>10%</b></div></div><hr><span class="gs-kicker">AFTER YOU RUN</span><ol><li>Explore the scorecard</li><li>Compare a material swap</li><li>Review design directions</li><li>Export the screening report</li></ol></div>''')
        st.button('How the score is calculated ↗',key='assessment_method',on_click=navigate,args=('Methodology',),use_container_width=True)
    if submitted:
        try:
            p=Product(name.strip(),mat,process,market,cat,description.strip());r=assess(p)
        except ValueError as e:
            for k in ['last_result','last_advice','last_pdf']:
                st.session_state.pop(k,None)
            st.error(str(e))
        else:
            previous=st.session_state.get('last_result');prev_advice=st.session_state.get('last_advice')
            if previous and previous['product']==r['product'] and prev_advice and prev_advice['mode']=='Gemini AI' and enabled:
                a=prev_advice
            else:
                with st.spinner('Reading material references and preparing design guidance…'):
                    a=recommend(r,API_KEY,API_MODEL,enabled=enabled)
            st.session_state.last_result=r;st.session_state.last_advice=a;st.session_state.pop('last_pdf',None)
            st.success('Assessment ready — your results are below.')
    if st.session_state.get('last_result'):
        result_view(st.session_state.last_result,st.session_state.last_advice)
    else:
        html('<div class="gs-empty"><span>▤</span><div><b>Your scorecard will appear here.</b><p>Load a sample above to explore the full assessment workflow.</p></div></div>')


def materials_page():
    topbar('Material library')
    heading('02 / REFERENCE LIBRARY','Material atlas.','Explore published material properties, compare numerical indicators and see where the reference data comes from.')
    df=pd.DataFrame(database_rows());families=sorted(df.category.unique().tolist())
    family_tiles=''.join(f'<div><b>{int((df.category==f).sum()):02d}</b><span>{safe(f)}</span></div>' for f in families)
    html(f'<div class="gs-atlas-count"><div class="gs-atlas-main"><span>LIBRARY / TOTAL</span><b>{len(df):02d}</b><span>material references</span></div><div class="gs-family-counts">{family_tiles}</div></div>')
    section('Browse the collection','01 / FILTER & INSPECT')
    a,b,c=st.columns([1.4,1,1])
    with a:search=st.text_input('Search',placeholder='Material, family or keyword…',key='library_search')
    with b:cat=st.selectbox('Material family',['All']+families,key='library_family')
    with c:order=st.selectbox('Sort by',['Material name','Highest screening score','Lowest carbon midpoint','Lowest energy midpoint','Lowest water midpoint'],key='library_sort')
    filtered=df.copy()
    if search:
        filtered=filtered[filtered.material.str.contains(search,case=False,regex=False)|filtered.notes.str.contains(search,case=False,regex=False)|filtered.category.str.contains(search,case=False,regex=False)]
    if cat!='All':filtered=filtered[filtered.category==cat]
    sort_map={'Material name':('material',True),'Highest screening score':('overall_100',False),'Lowest carbon midpoint':('carbon_kg_per_kg',True),'Lowest energy midpoint':('energy_mj_per_kg',True),'Lowest water midpoint':('water_l_per_kg',True)}
    k,asc=sort_map[order];filtered=filtered.sort_values(k,ascending=asc)
    st.caption(f'{len(filtered)} of {len(df)} references · midpoint values per kg · sort and filter the library')
    if filtered.empty:
        st.info('No matching materials. Try a different keyword or family.')
    else:
        display=st.radio('Library view',['Collection','Data table'],horizontal=True,label_visibility='collapsed',key='library_display')
        if display=='Collection':
            records=filtered.to_dict('records');page_size=6
            pages=(len(records)+page_size-1)//page_size
            pg=st.selectbox('Collection page',list(range(pages)),format_func=lambda i:f'{i+1} / {pages}',key=f'collection_page_{pages}') if pages>1 else 0
            subset=records[pg*page_size:(pg+1)*page_size]
            cards=[]
            for m in subset:
                sc=m['overall_100']
                cards.append(f'<div class="gs-library-card"><div class="gs-library-top"><span>{safe(m["category"])}</span><b style="color:{color(sc)}">{fmt(sc)}<small>/100</small></b></div><h3>{safe(m["material"])}</h3><div class="gs-meter"><span style="width:{sc}%;background:{color(sc)}"></span></div><div class="gs-library-data"><div><span>CARBON</span><b>{fmt(m["carbon_kg_per_kg"])}</b><small>kg/kg</small></div><div><span>ENERGY</span><b>{fmt(m["energy_mj_per_kg"])}</b><small>MJ/kg</small></div><div><span>WATER</span><b>{fmt(m["water_l_per_kg"])}</b><small>L/kg</small></div></div></div>')
            html('<div class="gs-library-grid">'+''.join(cards)+'</div>')
        else:
            cols=['material','category','overall_100','carbon_kg_per_kg','energy_mj_per_kg','water_l_per_kg','recyclability_10']
            st.dataframe(filtered[cols],hide_index=True,use_container_width=True,column_config={'material':'Material','category':'Family','overall_100':st.column_config.ProgressColumn('Score /100',min_value=0,max_value=100,format='%.1f'),'carbon_kg_per_kg':st.column_config.NumberColumn('Carbon (kg/kg)',format='%.2f'),'energy_mj_per_kg':st.column_config.NumberColumn('Energy (MJ/kg)',format='%.1f'),'water_l_per_kg':st.column_config.NumberColumn('Water (L/kg)',format='%.1f'),'recyclability_10':st.column_config.NumberColumn('Recovery /10',format='%d')})
        ids=filtered.id.tolist();detail=st.selectbox('Inspect a material reference',ids,format_func=lambda i:MATS[i].material,key=f'library_inspect_{cat}_{search}')
        m=MATS[detail]
        with st.expander(f'Reference details · {m.material}',expanded=False):
            st.write(m.notes);st.markdown(f'[Published data, Table A10, p. {m.source_page}]({SOURCE})');st.caption('Recyclability is a project judgement, not a measured recycling rate.')
            st.dataframe(pd.DataFrame([{'Indicator':LABELS[k],'Low':getattr(m,k.lower()+'_low'),'High':getattr(m,k.lower()+'_high'),'Units':UNITS[k]} for k in ['Carbon','Energy','Water']]),hide_index=True,use_container_width=True)
    st.download_button('Export complete library (CSV)  ↓',database_csv(),file_name='GreenSpec_Materials_Database.csv',mime='text/csv')
    section('Build a comparison','02 / COMPARISON BENCH','Choose up to three materials to compare their reference scores.')
    selected=st.multiselect('Material candidates',list(MATS),default=['pet','glass'],format_func=lambda x:MATS[x].material,max_selections=3,key='compare_selected')
    if selected:
        values=[(MATS[k].material,material_scores(MATS[k])) for k in selected]
        cards=[]
        for i,(name,s) in enumerate(values):
            sc=round(weighted(s),1);cards.append(f'<div class="gs-compare-card" style="--accent:{PALETTE[i]}"><span>{safe(name)}</span><b>{fmt(sc)}<small>/100</small></b></div>')
        html('<div class="gs-compare-grid">'+''.join(cards)+'</div>')
        a,b=st.columns(2)
        with a:plot(radar(values),'compare_radar')
        with b:plot(bars(values),'compare_bars')
        note('Compare equivalent designs.', 'Per-kg reference scores are not interchangeable product ratings. Account for mass, required performance, service life, repairability and end-of-life pathways.')
        for k in selected:
            m=MATS[k]
            with st.expander(m.material):st.write(m.notes);st.markdown(f'[Reference: Table A10, p. {m.source_page}]({SOURCE})')
    else:st.info('Select a material to view its indicators.')


def methodology():
    topbar('Methodology')
    heading('03 / FIELD NOTES','Behind the numbers.','A reproducible material screening model, with clear assumptions about what the data can and cannot tell us.')
    html('''<div class="gs-formula"><span class="gs-kicker">THE WEIGHTED INDEX</span><div><span class="gs-f-main">S</span><span>=</span><span>0.4<i>C</i></span><span>+</span><span>0.3<i>R</i></span><span>+</span><span>0.2<i>E</i></span><span>+</span><span>0.1<i>W</i></span></div><p>Each indicator is normalized to 0–100. Higher is better. The weights are explicit project design choices, not industry-standard thresholds.</p></div>''')
    section('Where the data comes from','01 / EVIDENCE')
    st.write('The database uses representative midpoints from M. Ashby, Material property data for engineering materials, 5th edition (Ansys Granta EduPack, 2021), Table A10, pages 26–28. Generic ranges are educational benchmarks, not measured supplier values. HDPE and LDPE use generic polyethylene; copper alloy is a proxy for copper wire.')
    st.markdown(f'[Published material-property reference ↗]({SOURCE})')
    st.write('Recyclability uses a team-editable ordinal judgement informed by common collection and recovery pathways. This is not an observed recycling percentage or a UAE/EU acceptance guarantee.')
    st.markdown(f'[EPA common recyclables guidance ↗]({RECYCLE_SOURCE})')
    section('How the index works','02 / SCORING')
    weights=''.join(f'<div><span>{LABELS[k]}</span><b>{w*100:g}%</b><div class="gs-meter"><span style="width:{w*100:.0f}%;background:#2e684d"></span></div><small>{"Ordinal rating × 10" if k=="Recyclability" else "Fixed piecewise-linear anchors"}</small></div>' for k,w in WEIGHTS.items())
    html('<div class="gs-weights">'+weights+'</div>')
    st.write('Lower carbon, energy and water reference demand receive higher scores. Values between anchors use linear interpolation; beyond the last anchor they receive zero. Recyclability is the 0–10 rating multiplied by ten.')
    metric=st.radio('Explore a scoring curve',list(ANCHORS),horizontal=True,key='method_metric')
    points=ANCHORS[metric];fig=go.Figure(go.Scatter(x=[x for x,y in points],y=[y for x,y in points],mode='lines+markers',line=dict(color=GREEN,width=3),marker=dict(size=8),fill='tozeroy',fillcolor='rgba(46,104,77,.08)',hovertemplate='%{x}: %{y:.1f}/100<extra></extra>'))
    fig.update_layout(height=285,margin=dict(l=20,r=15,t=10,b=45),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color=INK),xaxis=dict(title=UNITS[metric],gridcolor=LINE),yaxis=dict(title='Score /100',range=[0,105],gridcolor=LINE))
    plot(fig,'anchor_curve')
    with st.expander('All anchor values'):
        for k,anchors in ANCHORS.items():
            st.markdown(f'**{LABELS[k]}**');st.dataframe(pd.DataFrame(anchors,columns=[UNITS[k],'Score /100']),hide_index=True,use_container_width=True)
    with st.expander('Recyclability judgement rubric'):
        st.dataframe(pd.DataFrame([('9–10','Established dedicated recovery or valuable segregated scrap'),('7–8','Often collected, but form and local systems matter'),('5–6','Conditional or specialist recovery; downcycling possible'),('3–4','Limited practical recovery or difficult sorting'),('0–2','Very difficult recovery or composite separation')],columns=['Rating /10','Interpretation']),hide_index=True,use_container_width=True)
    section('AI, regulation and boundaries','03 / LIMITATIONS')
    st.write('The UAE and EU screens show product-dependent legal and policy references, plus international standards. The app does not infer legal compliance. Gemini receives the supplied product details and proposes two alternatives and a process improvement; if disabled or unavailable, curated recommendations are shown instead.')
    note('What the score leaves out', 'The per-kg reference does not quantify finished mass, transport, manufacturing energy, use, disposal, water scarcity, service life, biogenic storage or supplier-specific factors. The sensitivity range is based on published low/high inputs, not statistical uncertainty.')
    st.markdown('[ISO 14040 LCA framework](https://www.iso.org/standard/37456.html) · [ISO 14021 environmental claims](https://www.iso.org/standard/14021) · [Gemini pricing and data usage](https://ai.google.dev/gemini-api/docs/pricing)')


if page=='Overview':overview()
elif page=='New assessment':assessment_page()
elif page=='Materials lab':materials_page()
else:methodology()
html('<footer class="gs-footer"><span><b>greenspec.</b> &nbsp; / &nbsp; MATERIAL DESIGN STUDIO</span><span>EDUCATIONAL PROTOTYPE &nbsp; · &nbsp; V2.0</span></footer>')
