import json
import config
from src.preprocessing import number_sentences,validate_evidence

def evaluate(client,source,summary,facts):
    if not summary.strip(): raise ValueError('empty summary')
    sents=number_sentences(source); numbered='\n'.join(f"[{s['id']}] {s['text']}" for s in sents)
    prompt=(config.PROMPTS/'evaluation.txt').read_text().format(source=numbered,summary=summary,facts=json.dumps(facts,ensure_ascii=False))
    expected={f['fact_id'] for f in facts}
    def validate(d):
        if not isinstance(d.get('claims'),list) or not d['claims']: raise ValueError('claims required')
        for c in d['claims']:
            if not str(c.get('claim','')).strip() or c.get('verdict') not in ('SUPPORTED','CONTRADICTED','UNSUPPORTED'): raise ValueError('invalid claim')
            if c['verdict']!='UNSUPPORTED' and not validate_evidence(sents,c.get('evidence_ids',[]),c.get('evidence_quote',''))[0]: raise ValueError('invalid judge evidence')
            if c['verdict']!='SUPPORTED' and c.get('error_category') not in config.ERROR_CATEGORIES: raise ValueError('invalid error category')
        k=d.get('key_facts')
        if not isinstance(k,list) or len(k)!=len(expected) or {x['fact_id'] for x in k}!=expected or any(type(x.get('retained')) is not bool for x in k): raise ValueError('key-fact IDs or labels invalid')
        if type(d.get('meaning_score')) is not int or d['meaning_score'] not in (0,1,2): raise ValueError('meaning_score must be 0, 1 or 2')
    return client.generate_json(prompt,validate=validate)
