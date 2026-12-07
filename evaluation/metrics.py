from collections import Counter
from src.preprocessing import tokens,word_count

def ratio(a,b): return a/b if b else None

def f1(p,r): return None if p is None or r is None else 2*p*r/(p+r) if p+r else 0.0

def rouge(summary,reference,n=1):
    a,b=tokens(summary.casefold()),tokens(reference.casefold())
    x,y=Counter(zip(*(a[i:] for i in range(n)))),Counter(zip(*(b[i:] for i in range(n))))
    return f1(ratio(sum((x&y).values()),sum(x.values())),ratio(sum((x&y).values()),sum(y.values())))

def rouge_l(summary,reference):
    a,b=tokens(summary.casefold()),tokens(reference.casefold()); row=[0]*(len(b)+1)
    for x in a:
        prev=0
        for j,y in enumerate(b,1):
            old=row[j]; row[j]=prev+1 if x==y else max(row[j-1],row[j]); prev=old
    return f1(ratio(row[-1],len(a)),ratio(row[-1],len(b)))

def score(summary,source,reference,judgment=None):
    n=word_count(summary); d={'summary_words':n,'compression_ratio':ratio(n,word_count(source)),'rouge1':None,'rouge2':None,'rougeL':None,'precision':None,'recall':None,'f1':None,'hallucination_rate':None,'meaning_score':None,'claims':None,'supported_claims':None,'retained_facts':None,'gold_facts':None,'numeric_claim_accuracy':None,'entity_preservation':None,'error_counts':{}}
    if not n: return d
    if reference: d.update(rouge1=rouge(summary,reference),rouge2=rouge(summary,reference,2),rougeL=rouge_l(summary,reference))
    if judgment:
        c=judgment['claims']; k=judgment['key_facts']; supported=sum(x['verdict']=='SUPPORTED' for x in c); retained=sum(x['retained'] for x in k)
        errors=Counter(x.get('error_category') or 'OTHER_UNSUPPORTED_INFORMATION' for x in c if x['verdict']!='SUPPORTED')
        p=ratio(supported,len(c)); r=ratio(retained,len(k))
        from src.preprocessing import extract_numbers
        nc=[x for x in c if extract_numbers(x['claim'])]
        entities=judgment.get('key_entities',[])
        d.update(entity_preservation=ratio(sum(x['retained'] for x in entities),len(entities)),precision=p,recall=r,f1=f1(p,r),hallucination_rate=ratio(len(c)-supported,len(c)),meaning_score=judgment['meaning_score'],claims=len(c),supported_claims=supported,retained_facts=retained,gold_facts=len(k),numeric_claim_accuracy=ratio(sum(x['verdict']=='SUPPORTED' for x in nc),len(nc)),error_counts=dict(errors))
    return d
