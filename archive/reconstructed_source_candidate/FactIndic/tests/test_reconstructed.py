import json
from collections import Counter
import pandas as pd
import pytest
import config
from src.preprocessing import *
from src.verifier import factual_warnings,run_m2
from src.llm_client import LLMClient,LLMError,parse_json
from src.pipeline import run_document,run_batch,select_rows,is_complete
from src.dataset import check_variant,sample_originals
from evaluation.metrics import score,rouge
from evaluation.judge import evaluate

@pytest.mark.parametrize('raw,expected',[('५ करोड़','50000000'),('5 crore','50000000'),('50 million','50000000'),('१,५००','1500'),('15.5%','15.5'),('५० लाख','5000000')])
def test_numbers(raw,expected): assert extract_numbers(raw)==Counter({expected:1})
@pytest.mark.parametrize('s,t',[('AQI 450','AQI 500'),('10 December','15 December'),('15%','50%'),('₹500','₹700'),('5 crore','5 lakh')])
def test_warnings(s,t): assert factual_warnings(s,t)
def test_equivalent(): assert not factual_warnings('5 crore','50 million')
def test_script(): assert cmi('भारत में pollution level')['cmi']==50
@pytest.mark.parametrize('s,n',[('भारत में प्रदूषण बढ़ा।',4),('hello world',2),('१२३',1),('',0)])
def test_words(s,n): assert word_count(s)==n
def test_evidence():
    s=number_sentences('स्कूल बंद हैं। AQI 450 है।'); assert len(s)==2; assert validate_evidence(s,['S2'],'AQI 450')[0]; assert not validate_evidence(s,['S1'],'AQI 450')[0]; assert not validate_evidence(s,['S9'],'AQI')[0]
def test_json(): assert parse_json('```json\n{"a":1}\n```')=={'a':1}
@pytest.mark.parametrize('text',['[]','broken','null'])
def test_json_fail(text):
    with pytest.raises(LLMError): parse_json(text)
def test_cache(tmp_path):
    c=LLMClient(model='mock',backend=lambda p:{'text':'{"ok":true}'},cache_dir=tmp_path,sleep=lambda _:None)
    assert not c.generate_json('test')['meta']['cached']; assert c.generate_json('test')['meta']['cached']; assert c.calls==1

def test_retry(tmp_path):
    c=LLMClient(model='mock',backend=lambda p:{'text':'invalid'},cache_dir=tmp_path,sleep=lambda _:None,max_retries=2)
    with pytest.raises(LLMError): c.generate_json('test')
    assert c.calls==2

def test_sample():
    d=pd.DataFrame({'id':[str(i) for i in range(30)]}); a=sample_originals(d,'hi',25,5); b=sample_originals(d,'hi',25,5); assert a.equals(b); assert (a.split=='dev').sum()==5

def test_variant(): assert not check_variant('भारत में 15 लोग हैं','भारत में 50 people हैं')['ok']

def row(): return dict(document_id='a',pair_id='a',language='hi',language_type='monolingual',split='dev',validation_status='original',input_document='AQI 450 है।')
def make_client(tmp):
    def fake(p):
        if 'source-grounded editor' in p: d={'claims':[{'claim':'AQI 500','verdict':'CONTRADICTED','evidence_ids':['S1'],'evidence_quote':'AQI 450','error_category':'NUMERICAL_ERROR'}],'omissions':[],'corrected_summary':'AQI 450 है।'}
        elif 'First extract' in p: d={'facts':[{'text':'AQI 450','evidence_ids':['S1'],'evidence_quote':'AQI 450'}],'summary':'AQI 500 है।'}
        else: d={'summary':'AQI 500 है।'}
        return {'text':json.dumps(d)}
    return LLMClient(model='explicit-test',backend=fake,cache_dir=tmp,sleep=lambda _:None)
def test_pipeline(tmp_path):
    c=make_client(tmp_path); out=run_document(c,row(),logs=tmp_path/'logs'); assert c.calls==3; assert is_complete(out); assert out['m2']['summary']=='AQI 450 है।'; assert out['m2']['warnings']; assert not out['m2']['post_warnings']
def test_resume(tmp_path):
    c=make_client(tmp_path); ds=pd.DataFrame([row()]); kw=dict(logs=tmp_path/'logs',pred_dir=tmp_path/'pred'); assert run_batch(c,ds,'dev','demo',**kw)['run']==1; assert run_batch(c,ds,'dev','demo',**kw)['run']==0; ds.loc[0,'input_document']='AQI 550 है।'; assert run_batch(c,ds,'dev','demo',**kw)['run']==1

def test_metrics():
    j={'claims':[{'claim':'AQI 450','verdict':'SUPPORTED'},{'claim':'AQI 500','verdict':'CONTRADICTED','error_category':'NUMERICAL_ERROR'}],'key_facts':[{'fact_id':'F1','retained':True},{'fact_id':'F2','retained':False}],'meaning_score':1}; d=score('AQI 450','AQI 450 है।','AQI 450',j); assert d['precision']==d['recall']==d['f1']==.5; assert score('','x','x',j)['precision'] is None; assert rouge('भारत में','भारत में')==1

def test_judge(tmp_path):
    d={'claims':[{'claim':'AQI 450','verdict':'SUPPORTED','evidence_ids':['S1'],'evidence_quote':'AQI 450'}],'key_facts':[],'meaning_score':2}; c=LLMClient(model='mock-judge',backend=lambda p:{'text':json.dumps(d)},cache_dir=tmp_path,sleep=lambda _:None); assert evaluate(c,'AQI 450 है।','AQI 450',[])['data']==d
