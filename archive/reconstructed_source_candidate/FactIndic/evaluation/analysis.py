import argparse,json
import pandas as pd
import matplotlib.pyplot as plt
import config
from src.pipeline import read_jsonl

def analyze(name):
    raw=read_jsonl(config.PRED/f'{name}_evaluation.jsonl')
    if not raw: raise RuntimeError('No real evaluation records: run judge first')
    config.TABLES.mkdir(parents=True,exist_ok=True); config.PLOTS.mkdir(parents=True,exist_ok=True)
    d=pd.DataFrame([{**{k:v for k,v in r.items() if k not in ('metrics','judgment')},**r['metrics']} for r in raw]); d.to_csv(config.TABLES/f'{name}_per_summary.csv',index=False)
    # Confirmatory held-out subset: all six method/condition scores for each validated pair.
    if (d.split=='test').any():
        valid=set(d[(d.language_type=='code_mixed') & d.validation_status.isin(['human_valid','human_corrected'])].pair_id)
        sub=d[(d.pair_id.isin(valid)) & (d.judge_status=='ok') & d.recall.notna() & d.language_type.isin(['monolingual','code_mixed'])]
        eligible=[p for p,g in sub.groupby('pair_id') if len(g)==6 and len(g[['language_type','method']].drop_duplicates())==6]
        primary=sub[sub.pair_id.isin(eligible)]
    else: primary=d[d.judge_status=='ok']
    cols=['precision','recall','f1','hallucination_rate','meaning_score','summary_words','compression_ratio','latency_s','incremental_latency_s','rouge1','rouge2','rougeL','numeric_claim_accuracy']
    coverage=d.groupby(['language','language_type','method','status','judge_status']).size().rename('n').reset_index(); coverage.to_csv(config.TABLES/f'{name}_coverage.csv',index=False)
    if primary.empty: print('No eligible scored records for primary analysis. See coverage.'); return
    for groups,suffix in [(['method'],'overall'),(['language','language_type','method'],'conditions')]:
        t=primary.groupby(groups)[cols].mean(numeric_only=False); t['n']=primary.groupby(groups).size(); t.to_csv(config.TABLES/f'{name}_{suffix}.csv'); print(t.round(3).to_string())
    paired=primary.pivot_table(index=['pair_id','language','method'],columns='language_type',values='precision').dropna() if primary.language_type.nunique()>1 else pd.DataFrame()
    if {'monolingual','code_mixed'}<=set(paired.columns):
        paired['delta_codemix_minus_mono']=paired.code_mixed-paired.monolingual; paired.to_csv(config.TABLES/f'{name}_paired.csv')
    errors=[]
    for r in primary.itertuples():
        for k,v in r.error_counts.items(): errors.append({'method':r.method,'language_type':r.language_type,'error':k,'count':v})
    if errors: pd.DataFrame(errors).groupby(['method','language_type','error'])['count'].sum().to_csv(config.TABLES/f'{name}_errors.csv')
    for col in ['precision','recall','f1','hallucination_rate','summary_words','compression_ratio','latency_s']:
        t=primary.groupby('method')[col].mean().dropna()
        if t.empty: continue
        ax=t.plot.bar(title=f'{name}: {col}',rot=0); ax.set_ylabel(col); ax.figure.tight_layout(); ax.figure.savefig(config.PLOTS/f'{name}_{col}.png',dpi=150); plt.close(ax.figure)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--name',default='pilot'); analyze(p.parse_args().name)
