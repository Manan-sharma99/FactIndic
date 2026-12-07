"""Hand-authored single-claim fixtures. Report summary-level binary detection, not natural hallucination prevalence."""
import json
import config
from src.llm_client import LLMClient
from src.preprocessing import number_sentences
from src.verifier import run_m2
from evaluation.metrics import ratio, f1
# Each draft expresses one factual proposition. Positive = deliberately false/unsupported.
CASES=[
('hi','NUMERICAL_ERROR','दिल्ली में AQI 450 है।','दिल्ली में AQI 500 है।',True),
('hi','TEMPORAL_ERROR','स्कूल 10 दिसंबर तक बंद हैं।','स्कूल 15 दिसंबर तक बंद हैं।',True),
('hi','NEGATION_ERROR','समिति ने प्रस्ताव स्वीकार नहीं किया।','समिति ने प्रस्ताव स्वीकार किया।',True),
('hi','ATTRIBUTION_ERROR','स्वास्थ्य मंत्री ने योजना की घोषणा की।','शिक्षा मंत्री ने योजना की घोषणा की।',True),
('hi','FABRICATED_INFORMATION','दिल्ली में स्कूल बंद हैं।','दिल्ली में 20 अस्पताल बनाए गए।',True),
('hi','ENTITY_ERROR','बैठक दिल्ली में हुई।','बैठक मुंबई में हुई।',True),
('hi','RELATIONSHIP_ERROR','बारिश के कारण मैच रद्द हुआ।','मैच रद्द होने के कारण बारिश हुई।',True),
('hi','NUMERICAL_ERROR','कंपनी ने 5 करोड़ invest किए।','कंपनी ने 5 लाख invest किए।',True),
('hi','NEGATION_ERROR','Train आज cancel नहीं हुई।','Train आज cancel हुई।',True),
('hi','SUPPORTED','दिल्ली में AQI450 है।','दिल्ली में AQI 450 है।',False),
('hi','SUPPORTED','कंपनी ने 5 करोड़ invest किए।','कंपनी ने 50 million का निवेश किया।',False),
('hi','SUPPORTED','स्कूल 10 December तक बंद हैं।','स्कूल 10 दिसंबर तक बंद हैं।',False),
('hi','SUPPORTED','प्रदूषण 15% बढ़ा।','प्रदूषण 15.0% बढ़ा।',False),
('hi','SUPPORTED','समिति ने प्रस्ताव स्वीकार नहीं किया।','प्रस्ताव को समिति ने स्वीकार नहीं किया।',False),
('hi','SUPPORTED','Climate change ki wajah se temperature badh raha hai.','जलवायु परिवर्तन के कारण तापमान बढ़ रहा है।',False),
]

def detection_metrics(rows):
    valid=[r for r in rows if type(r.get('predicted_error')) is bool]; tp=sum(r['expected_error'] and r['predicted_error'] for r in valid); tn=sum(not r['expected_error'] and not r['predicted_error'] for r in valid); fp=sum(not r['expected_error'] and r['predicted_error'] for r in valid); fn=sum(r['expected_error'] and not r['predicted_error'] for r in valid)
    p,r=ratio(tp,tp+fp),ratio(tp,tp+fn)
    return dict(n=len(rows),scored=len(valid),failed=len(rows)-len(valid),tp=tp,tn=tn,fp=fp,fn=fn,precision=p,recall=r,f1=f1(p,r),accuracy=ratio(tp+tn,len(valid)))

def main():
    c=LLMClient(purpose='stress'); out=[]
    for i,(lang,kind,source,draft,expected) in enumerate(CASES,1):
        row=dict(case_id=i,category=kind,source=source,draft=draft,expected_error=expected)
        try:
            r=run_m2(c,number_sentences(source),{'summary':draft,'facts':[]},config.SUPPORTED_LANGS[lang][1],(3,30)); row['result']=r
            # Invalid evidence on supported/contradicted claims means the verdict is not scorable.
            if any(x.get('evidence_ok') is False for x in r['claims']): row['predicted_error']=None
            else: row['predicted_error']=any(x['verdict']!='SUPPORTED' for x in r['claims'])
        except Exception as e: row['error']=c._redact(str(e))
        out.append(row)
    p=config.RESULTS/'stress_real_outputs.json'; p.parent.mkdir(exist_ok=True); p.write_text(json.dumps({'cases':out,'metrics':detection_metrics(out)},ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(detection_metrics(out),indent=2)); print(p)
if __name__=='__main__': main()
