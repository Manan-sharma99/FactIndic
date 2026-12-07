import json
from decimal import Decimal
import regex as re
import config
from src.preprocessing import extract_numbers, comparison_form, validate_evidence, summary_checks
from src.summarizer import _nonempty

MONTHS='january february march april may june july august september october november december जनवरी फ़रवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर सितम्बर अक्टूबर नवंबर नवम्बर दिसंबर दिसम्बर जानेवारी फेब्रुवारी एप्रिल ऑगस्ट सप्टेंबर ऑक्टोबर डिसेंबर'.split()
MONTH_GROUPS=['january जनवरी जानेवारी','february फ़रवरी फरवरी फेब्रुवारी','march मार्च','april अप्रैल एप्रिल','may मई मे','june जून','july जुलाई जुलै','august अगस्त ऑगस्ट','september सितंबर सितम्बर सप्टेंबर','october अक्टूबर ऑक्टोबर','november नवंबर नवम्बर नोव्हेंबर','december दिसंबर दिसम्बर डिसेंबर']
MONTH_MAP={m:i for i,g in enumerate(MONTH_GROUPS,1) for m in g.split()}

def quantities(text):
    t=comparison_form(text)
    out=set()
    for m in re.finditer(r'(\d+(?:\.\d+)?)\s*(%|प्रतिशत|टक्के|percent)',t): out.add(('percent',format(Decimal(m[1]).normalize(),'f')))
    for m in re.finditer(r'(\d{1,2})\s*('+ '|'.join(MONTH_MAP)+r')\b',t): out.add(('date',f'{int(m[1])}/{MONTH_MAP[m[2]]}'))
    for m in re.finditer(r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b',t): out.add(('date',f'{int(m[1])}/{int(m[2])}/{m[3]}'))
    for m in re.finditer(r'(?:₹|\$|€)\s*(\d[\d,]*(?:\.\d+)?(?:\s*(?:crore|lakh|million|करोड़|कोटी|लाख))?)|(\d[\d,]*(?:\.\d+)?(?:\s*(?:crore|lakh|million|करोड़|कोटी|लाख))?)\s*(?:रुपये|रुपए|रुपयां|rupees|inr|usd)',t):
        raw=m[1] or m[2]; currency='USD' if '$' in m[0] or 'usd' in m[0] else 'EUR' if '€' in m[0] else 'INR'
        for n in extract_numbers(raw): out.add(('currency',currency+':'+n))
    return out

def factual_warnings(source,summary):
    warnings=[{'type':'number','value':n,'reason':'not matched in source'} for n in sorted(set(extract_numbers(summary))-set(extract_numbers(source)))]
    warnings.extend({'type':k,'value':v,'reason':'not matched in source; check equivalent formats'} for k,v in sorted(quantities(summary)-quantities(source)))
    return warnings

def run_m2(client,sentences,m1,lang_name,words):
    source='\n'.join(f"[{s['id']}] {s['text']}" for s in sentences)
    raw=' '.join(s['text'] for s in sentences)
    warnings=factual_warnings(raw,m1['summary'])
    p=(config.PROMPTS/'verify_correct.txt').read_text().format(source=source,summary=m1['summary'],facts=json.dumps(m1.get('facts',[]),ensure_ascii=False),warnings=json.dumps(warnings,ensure_ascii=False),language=lang_name,lo=words[0],hi=words[1])
    def validate(d):
        _nonempty(d,'corrected_summary')
        if not isinstance(d.get('claims'),list) or not d['claims']: raise ValueError('claims required')
        if not isinstance(d.get('omissions'),list): raise ValueError('omissions must be list')
        for c in d['claims']:
            _nonempty(c,'claim')
            if c.get('verdict') not in {'SUPPORTED','CONTRADICTED','UNSUPPORTED'}: raise ValueError('invalid verdict')
            if not isinstance(c.get('evidence_ids'),list): raise ValueError('invalid IDs')
    r=client.generate_json(p,validate=validate); d=r['data']; flags=[]
    for c in d['claims']:
        if c['verdict']=='UNSUPPORTED' and not c['evidence_ids'] and not c.get('evidence_quote'): c['evidence_ok']=None
        else:
            c['evidence_ok'],c['evidence_issue']=validate_evidence(sentences,c['evidence_ids'],c.get('evidence_quote',''))
            if not c['evidence_ok']: flags.append('invalid claim evidence: '+c['claim'])
    for o in d['omissions']:
        if not isinstance(o,dict) or not validate_evidence(sentences,o.get('evidence_ids',[]),o.get('evidence_quote',''))[0]: flags.append('invalid omission evidence')
    corrected=d['corrected_summary'].strip(); post=factual_warnings(raw,corrected)
    checks=summary_checks(corrected,lang_name,words); flags.extend(checks['flags'])
    if post: flags.append('unresolved deterministic warnings')
    return {'status':'ok_with_flags' if flags else 'ok','summary':corrected,'claims':d['claims'],'omissions':d['omissions'],'warnings':warnings,'post_warnings':post,'output_checks':checks,'flags':flags,'meta':r['meta']}
