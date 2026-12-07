import argparse,hashlib,json,random
import pandas as pd
import config
from src.pipeline import read_jsonl,STAGES

def export(name,per_language=2):
    ds=pd.read_csv(config.PROCESSED/'dataset.csv',dtype=str,keep_default_na=False).set_index('document_id')
    records=read_jsonl(config.PRED/f'{name}.jsonl'); rng=random.Random(config.SEED); ids={}
    for lang in sorted({r['language'] for r in records}):
        pairs=sorted({r['pair_id'] for r in records if r['language']==lang}); ids[lang]=set(rng.sample(pairs,min(per_language,len(pairs))))
    rows=[]; mapping=[]
    for r in records:
        if r['pair_id'] not in ids[r['language']]: continue
        d=ds.loc[r['document_id']]
        for method in STAGES:
            s=r[method].get('summary','')
            if not s: continue
            aid=hashlib.sha256(f'{name}:{r["document_id"]}:{method}:{s}:{d.input_document}:{d.annotated_key_facts}'.encode()).hexdigest()[:16]
            rows.append({'anonymous_id':aid,'source':d.input_document,'summary':s,'approved_key_facts':d.annotated_key_facts,'claims_json':'','retained_fact_ids_json':'','meaning_score':'','annotator_id':''}); mapping.append({'anonymous_id':aid,'document_id':r['document_id'],'method':method,'content_hash':hashlib.sha256((s+'\0'+d.input_document+'\0'+d.annotated_key_facts).encode()).hexdigest()})
    rng.shuffle(rows); config.ANNOT.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(rows).to_csv(config.ANNOT/f'{name}_blind.csv',index=False,encoding='utf-8-sig'); pd.DataFrame(mapping).to_csv(config.ANNOT/f'{name}_private_mapping.csv',index=False)

def import_labels(name,path):
    from evaluation.metrics import score
    d=pd.read_csv(path,dtype=str,keep_default_na=False); mapping=pd.read_csv(config.ANNOT/f'{name}_private_mapping.csv',dtype=str)
    ds=pd.read_csv(config.PROCESSED/'dataset.csv',dtype=str,keep_default_na=False).set_index('document_id')
    preds={r['document_id']:r for r in read_jsonl(config.PRED/f'{name}.jsonl')}; rows=[]
    if not set(d.anonymous_id)<=set(mapping.anonymous_id): raise ValueError('Unknown annotation IDs')
    for r in d.merge(mapping,on='anonymous_id',validate='one_to_one').to_dict('records'):
        if not r['annotator_id'].strip(): continue
        c=json.loads(r['claims_json']); ids=json.loads(r['retained_fact_ids_json']); m=int(r['meaning_score']); source=ds.loc[r['document_id']]; facts=json.loads(source.annotated_key_facts or '[]')
        if not c or any(x['verdict'] not in ('SUPPORTED','CONTRADICTED','UNSUPPORTED') or not x.get('claim') for x in c) or m not in (0,1,2) or not set(ids)<= {x['fact_id'] for x in facts}: raise ValueError('invalid human labels')
        j={'claims':c,'key_facts':[{'fact_id':x['fact_id'],'retained':x['fact_id'] in ids} for x in facts],'meaning_score':m}
        original=preds[r['document_id']][r['method']]['summary']
        if hashlib.sha256((original+'\0'+source.input_document+'\0'+source.annotated_key_facts).encode()).hexdigest()!=r['content_hash'] or r['summary']!=original or r['source']!=source.input_document or r['approved_key_facts']!=source.annotated_key_facts: raise ValueError('Stale or modified annotation content')
        rows.append({'anonymous_id':r['anonymous_id'],'document_id':r['document_id'],'method':r['method'],'annotator_id':r['annotator_id'],'judgment':j,'metrics':score(original,source.input_document,source.reference_summary,j)})
    path=config.PRED/f'{name}_human.jsonl'; path.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8'); print('human scored summaries:',len(rows))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('cmd',choices=['export','import']); p.add_argument('--name',default='pilot'); p.add_argument('--file'); p.add_argument('--per-language',type=int,default=2); a=p.parse_args(); export(a.name,a.per_language) if a.cmd=='export' else import_labels(a.name,a.file)
