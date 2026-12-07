import argparse,json
import pandas as pd
import config
from src.llm_client import LLMClient,LLMError
from src.pipeline import run_batch,freeze,read_jsonl,log_jsonl,STAGES,usage_summary,assert_frozen,row_hash
from evaluation.judge import evaluate
from evaluation.metrics import score

def run_judge(name,client=None,proxy_facts=None):
    proxy={}
    if proxy_facts:
        if not name.endswith('_exploratory'):
            raise ValueError('Proxy facts are permitted only for explicitly exploratory runs')
        sheet=pd.read_csv(proxy_facts,dtype=str,keep_default_na=False)
        sheet=sheet[(sheet.evidence_ok.str.lower()=='true') & sheet.suggested_text.str.strip().ne('')]
        for pid,g in sheet.groupby('pair_id'):
            proxy[pid]=[{'fact_id':x.fact_id,'text':x.suggested_text,'evidence_ids':x.evidence_ids.split(','),'origin':'unvalidated_llm_suggestion'} for x in g.itertuples()]
    if client is None:
        if not config.EVAL_MODEL: raise ValueError('Set EVAL_MODEL explicitly')
        client=LLMClient(model=config.EVAL_MODEL,purpose="judge")
    ds=pd.read_csv(config.PROCESSED/'dataset.csv',dtype=str,keep_default_na=False).set_index('document_id')
    records=read_jsonl(config.PRED/f'{name}.jsonl')
    if not records: raise RuntimeError('No predictions to judge')
    if any(r['split']=='test' for r in records):
        assert_frozen()
        if client.model!=config.EVAL_MODEL or client.is_mock or client.temp!=config.TEMPERATURE or client.pv!=config.PROMPT_VERSION: raise RuntimeError('Judge does not match frozen configuration')
    if any(r.get('row_hash')!=row_hash(ds.loc[r['document_id']].to_dict() | {'document_id':r['document_id']}) for r in records): raise RuntimeError('Predictions are stale; rerun batch before judging')
    path=config.PRED/f'{name}_evaluation.jsonl'; path.parent.mkdir(parents=True,exist_ok=True)
    # Always reconstruct output from current predictions and dataset; individual requests are cached.
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        for rec in records:
            r=ds.loc[rec['document_id']]; facts=json.loads(r.annotated_key_facts or '[]')
            basis='human_approved' if facts else 'none'
            if not facts and proxy_facts and proxy.get(rec['pair_id']):
                facts=proxy[rec['pair_id']]
                basis='llm_suggested_proxy_unvalidated'
            for method in STAGES:
                x=rec[method]; summary=x.get('summary',''); j=None; error=''; meta={}
                if x.get('status') in ('ok','ok_with_flags') and summary:
                    try:
                        jrec=evaluate(client,r.input_document,summary,facts); j=jrec['data']; meta=jrec['meta']
                        log_jsonl(config.LOGS/'calls.jsonl',{'stage':'judge','document_id':rec['document_id'],**meta})
                    except (LLMError,ValueError,KeyError,TypeError) as e:
                        error=str(e)[:300]; log_jsonl(config.LOGS/'errors.jsonl',{'stage':'judge','document_id':rec['document_id'],'error':error})
                row={'document_id':rec['document_id'],'pair_id':rec['pair_id'],'language':rec['language'],'language_type':rec['language_type'],'split':rec['split'],'method':method,'validation_status':r.validation_status,'status':x['status'],'judge_status':'ok' if j else 'failed_or_missing','judge_model':client.model,'same_model_judge':client.model==rec['run']['model'],'error':error,'latency_s':x.get('latency_total_s',x.get('latency_s')),'incremental_latency_s':x.get('latency_s'),'summary':summary,'judgment':j,'key_fact_basis':basis,'metrics':score(summary,r.input_document,r.reference_summary,j)}
                f.write(json.dumps(row,ensure_ascii=False)+'\n'); f.flush()
    tmp.replace(path); return path

def main():
    p=argparse.ArgumentParser(); p.add_argument('cmd',choices=['run','judge','freeze','usage']); p.add_argument('--split',default='dev'); p.add_argument('--name',default='pilot'); p.add_argument('--per-lang',type=int); p.add_argument('--limit-pairs',type=int); p.add_argument('--langs',nargs='+'); p.add_argument('--human-valid',action='store_true'); p.add_argument('--paired-only',action='store_true'); p.add_argument('--proxy-facts'); a=p.parse_args()
    if a.cmd=='freeze': print(freeze()); return
    if a.cmd=='usage': print(usage_summary().to_string(index=False)); return
    if a.cmd=='judge': print(run_judge(a.name,proxy_facts=a.proxy_facts)); return
    ds=pd.read_csv(config.PROCESSED/'dataset.csv',dtype=str,keep_default_na=False)
    print(run_batch(LLMClient(purpose="summarization"),ds,a.split,a.name,a.limit_pairs,a.human_valid,a.per_lang,a.langs,a.paired_only))
if __name__=='__main__': main()
