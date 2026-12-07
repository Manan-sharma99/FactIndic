import argparse,json
import pandas as pd
import config
from src.llm_client import LLMClient,LLMError
from src.pipeline import run_batch,freeze,read_jsonl,log_jsonl,STAGES,usage_summary
from evaluation.judge import evaluate
from evaluation.metrics import score

def run_judge(name,client=None):
    if client is None:
        if not config.EVAL_MODEL: raise ValueError('Set EVAL_MODEL explicitly')
        client=LLMClient(model=config.EVAL_MODEL)
    ds=pd.read_csv(config.PROCESSED/'dataset.csv',dtype=str,keep_default_na=False).set_index('document_id')
    path=config.PRED/f'{name}_evaluation.jsonl'; path.parent.mkdir(parents=True,exist_ok=True)
    # Always reconstruct output from current predictions and dataset; individual requests are cached.
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        for rec in read_jsonl(config.PRED/f'{name}.jsonl'):
            r=ds.loc[rec['document_id']]; facts=json.loads(r.annotated_key_facts or '[]')
            for method in STAGES:
                x=rec[method]; summary=x.get('summary',''); j=None; error=''; meta={}
                if x.get('status') in ('ok','ok_with_flags') and summary:
                    try:
                        jrec=evaluate(client,r.input_document,summary,facts); j=jrec['data']; meta=jrec['meta']
                        log_jsonl(config.LOGS/'calls.jsonl',{'stage':'judge','document_id':rec['document_id'],**meta})
                    except (LLMError,ValueError,KeyError,TypeError) as e:
                        error=str(e)[:300]; log_jsonl(config.LOGS/'errors.jsonl',{'stage':'judge','document_id':rec['document_id'],'error':error})
                row={'document_id':rec['document_id'],'pair_id':rec['pair_id'],'language':rec['language'],'language_type':rec['language_type'],'split':rec['split'],'method':method,'validation_status':r.validation_status,'status':x['status'],'judge_status':'ok' if j else 'failed_or_missing','judge_model':client.model,'same_model_judge':client.model==rec['run']['model'],'error':error,'latency_s':x.get('latency_total_s',x.get('latency_s')),'incremental_latency_s':x.get('latency_s'),'summary':summary,'judgment':j,'metrics':score(summary,r.input_document,r.reference_summary,j)}
                f.write(json.dumps(row,ensure_ascii=False)+'\n'); f.flush()
    tmp.replace(path); return path

def main():
    p=argparse.ArgumentParser(); p.add_argument('cmd',choices=['run','judge','freeze','usage']); p.add_argument('--split',default='dev'); p.add_argument('--name',default='pilot'); p.add_argument('--per-lang',type=int); p.add_argument('--limit-pairs',type=int); p.add_argument('--langs',nargs='+'); p.add_argument('--human-valid',action='store_true'); p.add_argument('--paired-only',action='store_true'); a=p.parse_args()
    if a.cmd=='freeze': print(freeze()); return
    if a.cmd=='usage': print(usage_summary().to_string(index=False)); return
    if a.cmd=='judge': print(run_judge(a.name)); return
    ds=pd.read_csv(config.PROCESSED/'dataset.csv',dtype=str,keep_default_na=False)
    print(run_batch(LLMClient(),ds,a.split,a.name,a.limit_pairs,a.human_valid,a.per_lang,a.langs,a.paired_only))
if __name__=='__main__': main()
