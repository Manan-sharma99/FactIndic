import argparse,json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import config
from src.pipeline import read_jsonl

def paired_intervals(primary, name):
    rows=[]; rng=np.random.default_rng(config.SEED)
    for metric in ['precision','recall','hallucination_rate','meaning_score']:
        pivot=primary.pivot_table(index=['pair_id','language'],columns=['language_type','method'],values=metric)
        contrasts=[]
        for m in ['m0','m1','m2']:
            contrasts.append((f'{m}: code-mixed minus monolingual',('code_mixed',m),('monolingual',m)))
        for condition in ['monolingual','code_mixed']:
            for a,b in [('m1','m0'),('m2','m1'),('m2','m0')]: contrasts.append((f'{condition}: {a} minus {b}',(condition,a),(condition,b)))
        for label,a,b in contrasts:
            if a not in pivot or b not in pivot: continue
            v=(pivot[a]-pivot[b]).dropna().to_numpy()
            if len(v)<2: continue
            means=rng.choice(v,size=(2000,len(v)),replace=True).mean(axis=1)
            lo,hi=np.quantile(means,[.025,.975]); rows.append(dict(metric=metric,contrast=label,n_pairs=len(v),mean_delta=v.mean(),ci_low=lo,ci_high=hi))
    pd.DataFrame(rows).to_csv(config.TABLES/f'{name}_paired_intervals.csv',index=False)


def human_comparison(name, automated):
    human=read_jsonl(config.PRED/f'{name}_human.jsonl')
    if not human: return
    h=pd.DataFrame([{**{k:r[k] for k in ('document_id','method','annotator_id')},**r['metrics']} for r in human])
    cols=['precision','recall','f1','hallucination_rate','meaning_score']
    h=h.merge(automated[['document_id','method','judge_status']+cols],on=['document_id','method'],suffixes=('_human','_auto'),validate='one_to_one')
    h.to_csv(config.TABLES/f'{name}_human_vs_auto.csv',index=False)
    for metric in cols:
        a,b=f'{metric}_human',f'{metric}_auto'; pairs=h[h.judge_status=='ok'].dropna(subset=[a,b])
        if pairs.empty: continue
        t=pairs.groupby('method')[[a,b]].mean(); t['n_matched']=pairs.groupby('method').size(); t['mean_absolute_difference']=pairs.assign(delta=(pairs[a]-pairs[b]).abs()).groupby('method').delta.mean()
        t.to_csv(config.TABLES/f'{name}_human_{metric}.csv'); ax=t[[a,b]].plot.bar(rot=0,title=f'Human vs automated: {metric} (matched subset)'); ax.figure.tight_layout(); ax.figure.savefig(config.PLOTS/f'{name}_human_{metric}.png',dpi=150); plt.close(ax.figure)


def analyze(name, exploratory=False):
    if exploratory and not name.endswith("_exploratory"):
        raise ValueError("Exploratory results must use a name ending in _exploratory")
    raw=read_jsonl(config.PRED/f'{name}_evaluation.jsonl')
    if not raw: raise RuntimeError('No real evaluation records: run judge first')
    config.TABLES.mkdir(parents=True,exist_ok=True); config.PLOTS.mkdir(parents=True,exist_ok=True)
    for folder in (config.TABLES,config.PLOTS):
        for f in folder.glob(f"{name}_*"): f.unlink()
    d=pd.DataFrame([{**{k:v for k,v in r.items() if k not in ('metrics','judgment')},**r['metrics']} for r in raw]); d.to_csv(config.TABLES/f'{name}_per_summary.csv',index=False)
    # Confirmatory held-out subset: all six method/condition scores for each validated pair.
    if exploratory:
        sub=d[(d.judge_status=='ok') & d.language_type.isin(['monolingual','code_mixed'])]
        eligible=[p for p,g in sub.groupby('pair_id') if len(g)==6 and len(g[['language_type','method']].drop_duplicates())==6]
        primary=sub[sub.pair_id.isin(eligible)]
        print('EXPLORATORY: no human equivalence or key-fact validation assumed. Recall/F1 may be undefined.')
    elif (d.split=='test').any():
        valid=set(d[(d.language_type=='code_mixed') & d.validation_status.isin(['human_valid','human_corrected'])].pair_id)
        sub=d[(d.pair_id.isin(valid)) & (d.judge_status=='ok') & d.recall.notna() & d.language_type.isin(['monolingual','code_mixed'])]
        eligible=[p for p,g in sub.groupby('pair_id') if len(g)==6 and len(g[['language_type','method']].drop_duplicates())==6]
        primary=sub[sub.pair_id.isin(eligible)]
    else: primary=d[d.judge_status=='ok']
    cols=['precision','recall','f1','hallucination_rate','meaning_score','summary_words','compression_ratio','latency_s','incremental_latency_s','rouge1','rouge2','rougeL','numeric_claim_accuracy','entity_preservation']
    for k in cols: d[k]=pd.to_numeric(d[k],errors='coerce')
    primary=d.loc[primary.index]
    if exploratory:
        auto_pass=set(d[(d.language_type=='code_mixed') & d.validation_status.eq('pending_human_validation')].pair_id)
        screened=primary[primary.pair_id.isin(auto_pass)]
        if not screened.empty:
            t=screened.groupby(['language','language_type','method'])[cols].mean()
            t['n']=screened.groupby(['language','language_type','method']).size()
            t.to_csv(config.TABLES/f'{name}_auto_screened_conditions.csv')
        pd.DataFrame([{'complete_scored_pairs':primary.pair_id.nunique(),'auto_screened_complete_pairs':screened.pair_id.nunique(),'human_equivalence_assumed':False}]).to_csv(config.TABLES/f'{name}_exploratory_scope.csv',index=False)
    coverage=d.groupby(['language','language_type','method','status','judge_status']).size().rename('n').reset_index(); coverage.to_csv(config.TABLES/f'{name}_coverage.csv',index=False)
    manifest=config.PRED/f'{name}_manifest.json'
    if manifest.exists():
        m=json.loads(manifest.read_text()); pd.DataFrame([{'dataset_inputs':m['dataset_inputs'],'selected_inputs':len(m['selected_ids']),'evaluated_inputs':d.document_id.nunique(),'primary_inputs':primary.document_id.nunique(),'primary_pairs':primary.pair_id.nunique()}]).to_csv(config.TABLES/f'{name}_sample_flow.csv',index=False)
    human_comparison(name,d)
    if primary.empty: print('No eligible scored records for primary analysis. See coverage.'); return
    paired_intervals(primary,name)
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
    p=argparse.ArgumentParser(); p.add_argument('--name',default='pilot'); p.add_argument('--exploratory',action='store_true'); a=p.parse_args(); analyze(a.name,a.exploratory)
