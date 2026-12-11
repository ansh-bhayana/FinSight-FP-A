import io
import html
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
 
st.set_page_config(page_title='FinSight FP&A | Executive Intelligence', page_icon='📈', layout='wide', initial_sidebar_state='collapsed')
REQUIRED = ['Month', 'Department', 'Type', 'Budget', 'Actual']
TYPES = {'Revenue', 'Expense', 'Depreciation', 'Interest', 'Tax'}
NAVY, BLUE, TEAL, GOLD, RED = '#0B1830', '#4263EB', '#10B9A5', '#F2B84B', '#D84D65'
 
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:#F3F6FC;color:#17233B}
.block-container{max-width:1500px;padding-top:1.6rem;padding-bottom:3rem}
#MainMenu,footer{visibility:hidden}
.hero{position:relative;overflow:hidden;background:radial-gradient(circle at 85% 20%,#256e88 0%,transparent 38%),linear-gradient(115deg,#0B1830,#18385C);border-radius:26px;padding:3rem 3.2rem;color:white;box-shadow:0 20px 50px #13274625}
.hero:after{content:'';position:absolute;right:-70px;bottom:-160px;width:390px;height:390px;border:1px solid #ffffff35;border-radius:50%;box-shadow:0 0 0 55px #ffffff09,0 0 0 110px #ffffff08;pointer-events:none}
.eyebrow{color:#62DED3;font-size:.76rem;letter-spacing:.19em;font-weight:800;text-transform:uppercase}
.hero h1{font-size:clamp(2.3rem,5vw,4.2rem);line-height:1.05;color:#fff;margin:.65rem 0 1rem;font-weight:800;letter-spacing:-.055em}
.hero p{font-size:1.07rem;line-height:1.65;color:#D9E6F3;max-width:760px}
.byline{display:inline-block;margin-top:1rem;padding:.55rem 1rem;border:1px solid #ffffff50;border-radius:99px;color:#fff;background:#ffffff16;font-weight:700;font-size:.87rem}
.feature{background:#fff;border:1px solid #E3EAF5;border-radius:20px;padding:1.35rem;min-height:150px;box-shadow:0 8px 25px #182e5210}
.feature .icon{font-size:1.7rem}.feature b{display:block;color:#132644;margin:.5rem 0 .25rem}.feature span{font-size:.86rem;color:#60738C}
.section{margin:1.8rem 0 .75rem}.section h2{font-size:1.55rem;color:#112642;letter-spacing:-.035em;margin:0}.section p{color:#6B7B91;margin:.2rem 0 0}
.kpi{background:#fff;border:1px solid #E0E9F4;border-radius:20px;padding:1.25rem 1.25rem 1.1rem;min-height:164px;box-shadow:0 8px 24px #1028490d;border-top:4px solid var(--accent)}
.kpi .label{font-size:.82rem;font-weight:700;color:#64758D}.kpi .value{font-size:clamp(1.05rem,1.65vw,1.65rem);font-weight:800;color:#122844;letter-spacing:-.045em;white-space:normal;overflow-wrap:anywhere;line-height:1.25;margin:.65rem 0}.kpi .delta{font-size:.82rem;color:#61758C}.kpi .delta.good{color:#087E71}.kpi .delta.bad{color:#B84257}
.note{border-radius:16px;background:#EAF8F5;padding:1rem 1.15rem;color:#126E65;margin:.6rem 0;border-left:4px solid #10B9A5}.note.warn{background:#FFF1F3;color:#A63B51;border-color:#D84D65}
div[data-testid="stPlotlyChart"]{background:#fff;border:1px solid #E1EAF4;border-radius:18px;padding:.5rem;box-shadow:0 7px 20px #132b4a0b}
div[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden}
.stButton button,.stDownloadButton button{border-radius:12px;font-weight:700}
[data-testid="stFileUploader"]{background:#fff;border-radius:16px;padding:.65rem}
@media(max-width:720px){.hero{padding:2rem 1.4rem}.kpi{min-height:125px}}
</style>''', unsafe_allow_html=True)
 
def indian_number(value):
    n = int(round(float(value)))
    s = str(abs(n))
    if len(s) > 3:
        prefix, last = s[:-3], s[-3:]
        parts = []
        while len(prefix) > 2:
            parts.insert(0, prefix[-2:]); prefix = prefix[:-2]
        if prefix: parts.insert(0, prefix)
        s = ','.join(parts + [last])
    return ('-' if n < 0 else '') + s
 
def money(v):
    return ('−' if v < 0 else '') + '₹' + indian_number(abs(v))
 
def signed_money(v):
    return ('+' if v > 0 else '−' if v < 0 else '') + '₹' + indian_number(abs(v))
 
def numeric(s):
    return pd.to_numeric(s.astype(str).str.replace(r'[₹,\s]', '', regex=True).str.replace(r'^\((.*)\)$', r'-\1', regex=True), errors='coerce')
 
def prepare(raw):
    df = raw.copy(); df.columns = [str(c).strip() for c in df.columns]
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing: raise ValueError('Missing columns: ' + ', '.join(missing))
    df = df[REQUIRED].copy()
    if df.empty: raise ValueError('The uploaded file has no records.')
    for c in ['Month','Department','Type']:
        if df[c].isna().any(): raise ValueError(c + ' contains blank cells.')
        df[c] = df[c].astype(str).str.strip()
        if df[c].eq('').any(): raise ValueError(c + ' contains blank cells.')
    df['Type'] = df['Type'].str.title()
    invalid = sorted(set(df['Type']) - TYPES)
    if invalid: raise ValueError('Unsupported Type: ' + ', '.join(invalid))
    for c in ['Budget','Actual']:
        df[c] = numeric(df[c])
        if df[c].isna().any(): raise ValueError(c + ' contains non-numeric values.')
        if (df[c] < 0).any(): raise ValueError(c + ' must contain non-negative amounts.')
    raw_month = df['Month'].astype(str)
    parsed = pd.to_datetime(raw_month, format='%b-%Y', errors='coerce')
    missing_dates = parsed.isna()
    if missing_dates.any(): parsed.loc[missing_dates] = pd.to_datetime(raw_month.loc[missing_dates], errors='coerce', dayfirst=True)
    if parsed.isna().any(): raise ValueError('Invalid Month. Use Jan-2026 or 01-Jan-2026.')
    df['Month_Date'] = parsed.dt.to_period('M').dt.to_timestamp()
    df['Month'] = df['Month_Date'].dt.strftime('%b-%Y')
    return df.sort_values(['Month_Date','Department']).reset_index(drop=True)
 
def pl(data, col):
    t = data.groupby('Type')[col].sum().to_dict()
    rev, exp, dep, interest, tax = (float(t.get(k,0)) for k in ['Revenue','Expense','Depreciation','Interest','Tax'])
    ebitda = rev-exp; ebit = ebitda-dep; pbt = ebit-interest; pat = pbt-tax
    return {'Revenue':rev,'Operating Expenses':exp,'EBITDA':ebitda,'Depreciation':dep,'EBIT':ebit,'Interest':interest,'PBT':pbt,'Tax':tax,'PAT':pat,'EBITDA Margin (%)':100*ebitda/rev if rev else 0,'PAT Margin (%)':100*pat/rev if rev else 0}
 
def status(name, difference):
    if abs(difference) < 0.005: return 'On budget'
    # Profit subtotals and revenue: higher is better. Cost lines: lower is better.
    higher_better = name in ['Revenue','EBITDA','EBIT','PBT','PAT']
    return 'Favourable' if (difference > 0) == higher_better else 'Unfavourable'
 
def section(title, sub=''):
    st.markdown(f'<div class="section"><h2>{html.escape(title)}</h2><p>{html.escape(sub)}</p></div>', unsafe_allow_html=True)
 
def kpi(label, value, variance=None, higher_better=True, color=BLUE):
    delta = ''
    if variance is not None:
        good = (variance >= 0) if higher_better else (variance <= 0)
        delta = f'<div class="delta {"good" if good else "bad"}">{html.escape(signed_money(variance))} vs budget · {"Favourable" if good else "Unfavourable"}</div>'
    st.markdown(f'<div class="kpi" style="--accent:{color}"><div class="label">{html.escape(label)}</div><div class="value">{html.escape(value)}</div>{delta}</div>',unsafe_allow_html=True)
 
def polish(fig, height=365):
    fig.update_layout(height=height, margin=dict(l=20,r=20,t=55,b=35), paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',font=dict(family='DM Sans',color='#536780',size=12),title_font=dict(size=17,color=NAVY),legend=dict(orientation='h',y=1.12,x=0),hoverlabel=dict(bgcolor=NAVY,font_color='white'))
    fig.update_xaxes(showgrid=False, linecolor='#E3EAF4')
    fig.update_yaxes(gridcolor='#EEF2F8',zerolinecolor='#CCD8E8')
    return fig
 
st.markdown('''<div class="hero"><div class="eyebrow">FINANCIAL INTELLIGENCE / FP&A STUDIO</div><h1>FinSight FP&A<span style="color:#62DED3">.</span></h1><p>Executive-grade financial performance, budgeting and variance intelligence. Turn your own uploaded figures into actionable reporting with a polished, interactive management cockpit.</p><div class="byline">Developed by CA Finalist Ansh Bhayana</div></div>''',unsafe_allow_html=True)
st.write('')
features=[('◈','Executive cockpit','Full-value financial KPIs and profit margins.'),('▥','Budget intelligence','Accurate favourable and adverse variance logic.'),('◉','Expense diagnostics','Department drivers and spending concentration.'),('↗','Management insights','Trends, commentary and Excel-ready reporting.')]
for col,(icon,title,desc) in zip(st.columns(4),features):
    with col: st.markdown(f'<div class="feature"><div class="icon">{icon}</div><b>{title}</b><span>{desc}</span></div>',unsafe_allow_html=True)
section('Start with your data','Your dashboard only calculates from a valid file you upload. No automatic demo figures.')
file=st.file_uploader('Upload a CSV or XLSX workbook',type=['csv','xlsx'],help='Required: Month, Department, Type, Budget, Actual')
with st.expander('Input structure and download template'):
    st.write('Columns: Month, Department, Type, Budget, Actual. Types: Revenue, Expense, Depreciation, Interest, Tax. Months: Jan-2026 or 01-Jan-2026. Values must be non-negative.')
    st.download_button('Download CSV template',b'Month,Department,Type,Budget,Actual\n','finsight_template.csv','text/csv')
if file is None:
    st.info('Upload a valid file above to unlock the live dashboard.'); st.stop()
try:
    raw = pd.read_csv(file,encoding='utf-8-sig') if file.name.lower().endswith('.csv') else pd.read_excel(file,engine='openpyxl')
    df = prepare(raw)
except Exception as e:
    st.error(f'File validation failed: {e}'); st.stop()
st.success(f'Loaded {html.escape(file.name)} · {len(df):,} records · {df.Month.nunique()} reporting months')
months=df['Month'].drop_duplicates().tolist()
selected=st.selectbox('Reporting period',['All Months']+months)
filtered=df if selected=='All Months' else df[df.Month==selected]
a=pl(filtered,'Actual'); b=pl(filtered,'Budget')
section('Executive performance | '+selected,'Amounts in INR · Full Indian comma grouping · No abbreviated or truncated KPI figures')
metrics=[('Actual revenue',money(a['Revenue']),a['Revenue']-b['Revenue'],BLUE),('Actual EBITDA',money(a['EBITDA']),a['EBITDA']-b['EBITDA'],TEAL),('Actual PAT',money(a['PAT']),a['PAT']-b['PAT'],GOLD),('EBITDA margin',f"{a['EBITDA Margin (%)']:.1f}%",None,RED)]
for col,(name,value,diff,color) in zip(st.columns(4),metrics):
    with col:kpi(name,value,diff,color=color)
section('Budget versus actual | Profit and loss','Variances are Actual less Budget; favourability reflects whether the line is income, profit or cost.')
lines=['Revenue','Operating Expenses','EBITDA','Depreciation','EBIT','Interest','PBT','Tax','PAT']
pnl=pd.DataFrame({'Particulars':lines,'Budget':[b[x] for x in lines],'Actual':[a[x] for x in lines]})
pnl['Variance']=pnl.Actual-pnl.Budget
pnl['Status']=[status(row.Particulars,row.Variance) for row in pnl.itertuples()]
st.dataframe(pnl.style.format({c:money for c in ['Budget','Actual','Variance']}),use_container_width=True,hide_index=True)
section('Profitability bridge','See how revenue converts into EBITDA and profit after tax.')
bridge=go.Figure(go.Waterfall(x=['Revenue','Operating costs','Depreciation','Interest','Tax','PAT'],measure=['absolute','relative','relative','relative','relative','total'],y=[a['Revenue'],-a['Operating Expenses'],-a['Depreciation'],-a['Interest'],-a['Tax'],0],connector={'line':{'color':'#D5DEEB'}},increasing={'marker':{'color':TEAL}},decreasing={'marker':{'color':RED}},totals={'marker':{'color':BLUE}},hovertemplate='%{x}<br>₹%{y:,.0f}<extra></extra>'))
st.plotly_chart(polish(bridge,350),use_container_width=True)
monthly=[]
for date,g in df.groupby('Month_Date',sort=True):
    r=pl(g,'Actual');r['Month_Date']=date;r['Month']=date.strftime('%b-%Y');monthly.append(r)
monthly=pd.DataFrame(monthly)
section('Performance over time','All uploaded reporting months are shown, regardless of the period selected above.')
left,right=st.columns(2)
with left:
    trend=monthly.melt(id_vars=['Month','Month_Date'],value_vars=['Revenue','EBITDA','PAT'],var_name='Metric',value_name='Amount')
    fig=px.line(trend,x='Month',y='Amount',color='Metric',markers=True,title='Revenue, EBITDA and PAT',color_discrete_map={'Revenue':BLUE,'EBITDA':TEAL,'PAT':RED},custom_data=['Metric'])
    fig.update_traces(hovertemplate='%{customdata[0]}<br>₹%{y:,.0f}<extra></extra>')
    st.plotly_chart(polish(fig),use_container_width=True)
with right:
    margins=monthly.melt(id_vars=['Month'],value_vars=['EBITDA Margin (%)','PAT Margin (%)'],var_name='Metric',value_name='Margin')
    fig=px.line(margins,x='Month',y='Margin',color='Metric',markers=True,title='Profitability margins (%)',color_discrete_sequence=[BLUE,GOLD])
    fig.update_traces(hovertemplate='%{y:.1f}%<extra></extra>')
    st.plotly_chart(polish(fig),use_container_width=True)
section('Department expense intelligence','Operating expenses only; financial subtotals are not double counted.')
expenses=filtered[filtered.Type=='Expense']
if expenses.empty:
    dept=pd.DataFrame(columns=['Department','Budget','Actual','Variance','Status'])
    st.info('No operating expense records for this period.')
else:
    dept=expenses.groupby('Department',as_index=False)[['Budget','Actual']].sum()
    dept['Variance']=dept.Actual-dept.Budget
    dept['Status']=dept.Variance.map(lambda v:status('Operating Expenses',v))
    l,r=st.columns(2)
    with l:
        grouped=dept.melt(id_vars='Department',value_vars=['Budget','Actual'],var_name='Series',value_name='Amount')
        fig=px.bar(grouped,x='Department',y='Amount',color='Series',barmode='group',title='Spend: budget versus actual',color_discrete_map={'Budget':BLUE,'Actual':TEAL})
        fig.update_traces(hovertemplate='₹%{y:,.0f}<extra></extra>')
        st.plotly_chart(polish(fig),use_container_width=True)
    with r:
        fig=px.bar(dept.sort_values('Variance'),x='Variance',y='Department',orientation='h',color='Status',title='Expense variance by department',color_discrete_map={'Favourable':TEAL,'Unfavourable':RED,'On budget':'#95A4B8'})
        fig.update_traces(hovertemplate='₹%{x:,.0f}<extra></extra>')
        st.plotly_chart(polish(fig),use_container_width=True)
    if dept.Actual.sum()>0:
        fig=px.pie(dept,names='Department',values='Actual',hole=.65,title='Operating expense mix by department',color_discrete_sequence=[BLUE,TEAL,GOLD,'#8A73DF','#5BA3D9'])
        fig.update_traces(textinfo='percent+label',hovertemplate='%{label}<br>₹%{value:,.0f}<extra></extra>')
        st.plotly_chart(polish(fig,350),use_container_width=True)
    st.dataframe(dept.style.format({c:money for c in ['Budget','Actual','Variance']}),use_container_width=True,hide_index=True)
section('Management commentary','Automatically generated from the selected reporting period.')
for name in ['Revenue','EBITDA','PAT']:
    delta=a[name]-b[name]; judgement=status(name,delta)
    text=f'{name}: {judgement.lower()} by {money(abs(delta))} against budget.' if delta else f'{name}: exactly on budget.'
    st.markdown(f'<div class="note {"warn" if judgement=="Unfavourable" else ""}">{html.escape(text)}</div>',unsafe_allow_html=True)
if not dept.empty:
    adverse=dept[dept.Variance>0].sort_values('Variance',ascending=False)
    if not adverse.empty:
        top=adverse.iloc[0]
        st.markdown(f'<div class="note warn">Largest adverse operating-cost variance: <b>{html.escape(str(top.Department))}</b>, {money(top.Variance)} above budget.</div>',unsafe_allow_html=True)
section('Export reporting pack','Download source data and management-ready analysis for the selected period.')
source=filtered[REQUIRED].copy()
excel=io.BytesIO()
with pd.ExcelWriter(excel,engine='openpyxl') as writer:
    pnl.to_excel(writer,sheet_name='P&L Summary',index=False)
    dept.to_excel(writer,sheet_name='Department Analysis',index=False)
    monthly.drop(columns=['Month_Date']).to_excel(writer,sheet_name='Monthly Trends',index=False)
    source.to_excel(writer,sheet_name='Source Data',index=False)
    for sheet in writer.sheets.values():
        sheet.freeze_panes='A2'
        for cells in sheet.columns:
            letter=cells[0].column_letter
            sheet.column_dimensions[letter].width=min(34,max(16,max(len(str(c.value or '')) for c in cells[:min(len(cells),80)])+2))
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value,(int,float)):cell.number_format='#,##,##0;[Red](#,##,##0)'
c1,c2=st.columns(2)
with c1:st.download_button('↓ Download management report (.xlsx)',excel.getvalue(),'finsight_management_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
with c2:st.download_button('↓ Download filtered source (.csv)',source.to_csv(index=False).encode('utf-8-sig'),'finsight_source.csv','text/csv',use_container_width=True)
with st.expander('Inspect source data'):st.dataframe(source,use_container_width=True,hide_index=True)
st.caption('Developed by CA Finalist Ansh Bhayana | FinSight FP&A portfolio prototype. Simplified management P&L based on uploaded Type classifications; validate accounting treatments before professional use.')