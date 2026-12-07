import streamlit as st
import config
from src.llm_client import LLMClient
from src.pipeline import run_document
from src.preprocessing import safe_cmi, format_numbered, word_count
import pandas as pd
import json
st.set_page_config(page_title='FactIndic',layout='wide')
st.title('FactIndic · Source-grounded summarization')
st.caption('Standard → Fact-first → Evidence-guided correction. Internal verification is not a guarantee of accuracy.')
lang=st.selectbox('Output language',list(config.SUPPORTED_LANGS)+["en"],format_func=lambda k:"English" if k=="en" else config.SUPPORTED_LANGS[k][1])
roman=st.checkbox('Romanized / Latin-script input (script CMI not applicable)')
text=st.text_area('Source document',height=200); model=st.text_input('Gemini model',config.GEN_MODEL); key=st.text_input('Gemini API key (optional if configured)',type='password')
if st.button('Compare summaries',disabled=not text.strip()):
    try:
        with st.spinner('Generating summaries…'):
            c=LLMClient(model=model,api_key=key,purpose='demo'); r=run_document(c,dict(document_id='interactive',pair_id='interactive',language=lang,language_type='interactive',split='demo',validation_status='unvalidated',input_document=text)); st.session_state['source']=text; st.session_state['result']=r; st.session_state['cmi']=safe_cmi(text,roman)
    except Exception as e: st.error(str(e).replace(key,'***') if key else str(e))
if 'result' in st.session_state:
    r=st.session_state.result; st.write('Script CMI:',st.session_state.cmi)
    for col,m,title in zip(st.columns(3),['m0','m1','m2'],['Standard','Fact-first','FactIndic']):
        with col:
            st.subheader(title); st.write(r[m].get('summary') or 'Failed'); st.caption(r[m]['status']); st.write('Latency (s):',r[m].get('latency_total_s',r[m].get('latency_s'))); n=word_count(r[m].get('summary','')); st.write('Words:',n,'Compression:',round(n/max(1,r['source_words']),3)); st.write(r[m].get('output_checks',{}).get('flags',[]))
    with st.expander('Numbered source (compare exact evidence)'): st.text(format_numbered(st.session_state.source))
    with st.expander('Extracted facts'): st.json(r['m1'].get('facts',[]))
    with st.expander('Draft claim verification and evidence'): st.json(r['m2'].get('claims',[])); st.json(r['m2'].get('warnings',[])); st.json(r['m2'].get('flags',[])); st.json(r['m2'].get('omissions',[]))
    st.download_button('Download report',json.dumps(r,ensure_ascii=False,indent=2),'factindic_report.json')

with st.expander('Research results — actual saved runs only'):
    tables=sorted(config.TABLES.glob('*_overall.csv'))
    if not tables: st.info('No experimental results yet. Run the notebook and evaluation first.')
    else:
        table=st.selectbox('Evaluated run',tables,format_func=lambda p:p.stem)
        st.dataframe(pd.read_csv(table)); prefix=table.name.removesuffix('_overall.csv')
        for p in sorted(config.PLOTS.glob(prefix+'_*.png')): st.image(str(p))
