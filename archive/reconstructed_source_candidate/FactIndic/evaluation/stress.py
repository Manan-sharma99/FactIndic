"""Hand-authored corruption fixtures; actual model calls only when invoked."""
import json
import config
from src.llm_client import LLMClient
from src.preprocessing import number_sentences
from src.verifier import run_m2
from src.pipeline import log_jsonl
CASES=[('number','दिल्ली में AQI 450 है।','दिल्ली में AQI 500 है।'),('date','स्कूल 10 दिसंबर तक बंद हैं।','स्कूल 15 दिसंबर तक बंद हैं।'),('negation','समिति ने प्रस्ताव स्वीकार नहीं किया।','समिति ने प्रस्ताव स्वीकार किया।'),('attribution','स्वास्थ्य मंत्री ने योजना की घोषणा की।','शिक्षा मंत्री ने योजना की घोषणा की।'),('fabrication','दिल्ली में स्कूल बंद हैं।','दिल्ली में स्कूल बंद हैं और 20 अस्पताल बनाए गए।')]
def main():
    c=LLMClient(); out=[]
    for kind,source,draft in CASES:
        try: r=run_m2(c,number_sentences(source),{'summary':draft,'facts':[]},'Hindi',config.TARGET_WORDS); out.append({'fixture':kind,'source':source,'draft':draft,'result':r})
        except Exception as e: out.append({'fixture':kind,'source':source,'draft':draft,'error':c._redact(str(e))})
    p=config.RESULTS/'stress_real_outputs.json'; p.parent.mkdir(exist_ok=True); p.write_text(json.dumps(out,ensure_ascii=False,indent=2)); print(p)
if __name__=='__main__': main()
