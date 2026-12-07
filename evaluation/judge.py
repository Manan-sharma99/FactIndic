import json
import config
from src.preprocessing import number_sentences,validate_evidence

def evaluate(client,source,summary,facts):
    if not summary.strip(): raise ValueError('empty summary')
    sents=number_sentences(source); numbered='\n'.join(f"[{s['id']}] {s['text']}" for s in sents)
    prompt=(config.PROMPTS/'evaluation.txt').read_text().format(source=numbered,summary=summary,facts=json.dumps(facts,ensure_ascii=False))
    expected={f['fact_id'] for f in facts}
    lookup={s['id']:s['text'] for s in sents}
    def validate(d):
        if not isinstance(d.get('claims'),list) or not d['claims']: raise ValueError('claims required')
        for c in d['claims']:
            if not str(c.get('claim','')).strip() or c.get('verdict') not in ('SUPPORTED','CONTRADICTED','UNSUPPORTED'): raise ValueError('invalid claim')
            ids=c.get('evidence_ids',[])
            if not isinstance(ids,list) or any(not isinstance(i,str) or i not in lookup for i in ids):
                raise ValueError('invalid judge evidence IDs')
            if c['verdict']!='UNSUPPORTED' and not ids:
                raise ValueError('missing judge evidence IDs')
            if c['verdict']!='SUPPORTED' and c.get('error_category') not in config.ERROR_CATEGORIES: raise ValueError('invalid error category')
        k=d.get('key_facts')
        if not isinstance(k,list) or len(k)!=len(expected) or {x['fact_id'] for x in k}!=expected or any(type(x.get('retained')) is not bool for x in k): raise ValueError('key-fact IDs or labels invalid')
        entities=d.get('key_entities',[])
        if not isinstance(entities,list) or any(not isinstance(x.get('entity'),str) or not x['entity'].strip() or type(x.get('retained')) is not bool for x in entities): raise ValueError('invalid entity assessment')
        if len({x['entity'].casefold() for x in entities})!=len(entities) or (not facts and entities): raise ValueError('duplicate or ungrounded key entities')
        if type(d.get('meaning_score')) is not int or d['meaning_score'] not in (0,1,2): raise ValueError('meaning_score must be 0, 1 or 2')
    rec=client.generate_json(prompt,validate=validate)
    # The evaluator chooses IDs; the program copies actual source sentences.
    # Exact quotation by construction does not establish semantic entailment.
    for c in rec['data']['claims']:
        if not validate_evidence(sents,c.get('evidence_ids',[]),c.get('evidence_quote',''))[0]:
            c['evidence_quote']=' '.join(lookup[i] for i in c.get('evidence_ids',[]))
    return rec
