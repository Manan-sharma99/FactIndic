import config
from src.preprocessing import validate_evidence, summary_checks

def _nonempty(d,key):
    if not isinstance(d.get(key),str) or not d[key].strip(): raise ValueError(f'{key} must be nonempty text')

def run_m0(client,document,lang_name,words):
    p=(config.PROMPTS/'standard.txt').read_text().format(document=document,language=lang_name,lo=words[0],hi=words[1])
    r=client.generate_json(p,validate=lambda d:_nonempty(d,'summary'))
    checks=summary_checks(r['data']['summary'],lang_name,words)
    return {'status':'ok_with_flags' if checks['flags'] else 'ok','summary':r['data']['summary'].strip(),'output_checks':checks,'meta':r['meta']}

def run_m1(client,sentences,lang_name,words):
    source='\n'.join(f"[{s['id']}] {s['text']}" for s in sentences)
    p=(config.PROMPTS/'fact_first.txt').read_text().format(source=source,language=lang_name,lo=words[0],hi=words[1])
    def validate(d):
        _nonempty(d,'summary')
        if not isinstance(d.get('facts'),list) or not d['facts']: raise ValueError('facts required')
        for f in d['facts']:
            _nonempty(f,'text')
            if not isinstance(f.get('evidence_ids'),list): raise ValueError('evidence IDs required')
    r=client.generate_json(p,validate=validate)
    facts=r['data']['facts']
    for f in facts:
        f['evidence_ok'],f['evidence_issue']=validate_evidence(sentences,f['evidence_ids'],f.get('evidence_quote',''))
    checks=summary_checks(r['data']['summary'],lang_name,words)
    return {'output_checks':checks,'status':'ok_with_flags' if checks['flags'] or any(not f['evidence_ok'] for f in facts) else 'ok','summary':r['data']['summary'].strip(),'facts':facts,'meta':r['meta']}
