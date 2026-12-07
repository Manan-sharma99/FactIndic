"""Offline regressions only. No dataset downloads, network, or actual model judgments."""
import json
from pathlib import Path
import pandas as pd
import pytest
import config
from src import pipeline,dataset
from src.preprocessing import cmi,summary_checks,format_numbered
from src.verifier import factual_warnings
from src.llm_client import LLMClient,LLMError
from evaluation.stress import CASES,detection_metrics
from evaluation.metrics import score
from evaluation.analysis import analyze
from test_reconstructed import row,make_client


def test_prune_stale_predictions(tmp_path):
    c=make_client(tmp_path); a=row(); b={**a,'document_id':'b','pair_id':'b'}
    ds=pd.DataFrame([a,b]); kw=dict(logs=tmp_path/'logs',pred_dir=tmp_path/'pred')
    pipeline.run_batch(c,ds,'dev','x',**kw)
    p=tmp_path/'pred/x.jsonl'; assert len(pipeline.read_jsonl(p))==2
    pipeline.run_batch(c,ds,'dev','x',limit_pairs=1,**kw); assert len(pipeline.read_jsonl(p))==1
    pipeline.run_batch(c,ds,'dev','x',limit_pairs=0,**kw); assert pipeline.read_jsonl(p)==[]


def test_resume_settings(tmp_path,monkeypatch):
    c=make_client(tmp_path); ds=pd.DataFrame([row()]); kw=dict(logs=tmp_path/'logs',pred_dir=tmp_path/'pred')
    pipeline.run_batch(c,ds,'dev','x',**kw)
    monkeypatch.setattr(config,'SEED',43); assert pipeline.run_batch(c,ds,'dev','x',**kw)['run']==1


def test_freeze_non_overwriting(tmp_path,monkeypatch):
    monkeypatch.setattr(config,'PROCESSED',tmp_path); p=tmp_path/'dataset.csv'; p.write_text('id\na\n'); f=tmp_path/'freeze.json'
    first=pipeline.freeze(f); assert pipeline.freeze(f)==first
    p.write_text('id\nb\n'); before=f.read_bytes()
    with pytest.raises(RuntimeError): pipeline.freeze(f)
    assert f.read_bytes()==before


def test_api_retry_audit(tmp_path):
    responses=iter(['invalid','{"a":1}']); c=LLMClient(model='test',backend=lambda p:{'text':next(responses),'prompt_tokens':5},cache_dir=tmp_path,logs=tmp_path/'log',sleep=lambda _:None)
    c.generate_json('a'); c.generate_json('a'); records=pipeline.read_jsonl(tmp_path/'log/api_attempts.jsonl'); assert [x['status'] for x in records]==['failed','ok','cached']; assert records[0]['prompt_tokens']==5; assert all(x['mock'] for x in records)
    assert pipeline.usage_summary(tmp_path/'log').empty


def test_number_and_percentage():
    assert factual_warnings('AQI450','AQI500')
    assert not factual_warnings('15%','15.0%')


def test_latin_cmi():
    assert cmi('English text')['cmi'] is None
    assert cmi('Climate change ki wajah se')['cmi'] is None
    assert summary_checks('English text','Hindi',(1,10))['flags']


def test_human_fact_evidence():
    f={'fact_id':'F1','text':'AQI 450','annotator_id':'reviewer','evidence_ids':['S9']}
    with pytest.raises(ValueError): dataset._checked_facts('a',[f],{'a':'AQI 450 है।'})
    f['evidence_ids']=['S1']; assert dataset._checked_facts('a',[f],{'a':'AQI 450 है।'})['complete']


def test_partial_review_not_imported(tmp_path,monkeypatch):
    original=tmp_path/'originals.csv'; keyfacts=tmp_path/'facts.json'; rev=tmp_path/'review.csv'
    pd.DataFrame([{'pair_id':'a','text':'AQI 450 है।'}]).to_csv(original,index=False)
    monkeypatch.setattr(dataset,'F_ORIG',original); monkeypatch.setattr(dataset,'F_KF',keyfacts); monkeypatch.setattr(dataset,'cmd_assemble',lambda:None)
    a={'pair_id':'a','fact_id':'F1','suggested_text':'AQI 450','decision(approve/reject/edit/add)':'approve','reviewer_id':'r','evidence_ids':'S1','edited_text':'','source_numbered':format_numbered('AQI 450 है।'),'review_complete(yes)':''}
    b={**a,'fact_id':'F2','decision(approve/reject/edit/add)':'','source_numbered':''}
    pd.DataFrame([a,b]).to_csv(rev,index=False); dataset.cmd_import_keyfacts_review(rev); assert json.loads(keyfacts.read_text())=={}
    a['review_complete(yes)']='yes'; pd.DataFrame([a,b]).to_csv(rev,index=False)
    with pytest.raises(ValueError): dataset.cmd_import_keyfacts_review(rev)
    b['decision(approve/reject/edit/add)']='reject'; pd.DataFrame([a,b]).to_csv(rev,index=False); dataset.cmd_import_keyfacts_review(rev); assert len(json.loads(keyfacts.read_text())['a']['facts'])==1


def test_stress_metrics():
    assert len(CASES)==15
    rows=[dict(expected_error=True,predicted_error=True),dict(expected_error=False,predicted_error=True),dict(expected_error=True,predicted_error=False),dict(expected_error=False,predicted_error=False),dict(expected_error=True)]
    d=detection_metrics(rows); assert d['f1']==.5 and d['failed']==1


def test_entity_metric():
    j={'claims':[{'claim':'Delhi','verdict':'SUPPORTED'}],'key_facts':[],'meaning_score':2,'key_entities':[{'entity':'Delhi','retained':True},{'entity':'India','retained':False}]}
    assert score('Delhi','Delhi','Delhi',j)['entity_preservation']==.5


def test_analysis_with_missing_recall_and_human(tmp_path,monkeypatch):
    for k in ('PRED','TABLES','PLOTS'): monkeypatch.setattr(config,k,tmp_path/k.lower()); getattr(config,k).mkdir()
    j={'claims':[{'claim':'Delhi','verdict':'SUPPORTED'}],'key_facts':[],'meaning_score':2}
    rows=[]
    for condition in ('monolingual','code_mixed'):
        for method in pipeline.STAGES:
            rows.append(dict(document_id=condition,pair_id='p',language='hi',language_type=condition,method=method,split='dev',validation_status='original',status='ok',judge_status='ok',latency_s=1,incremental_latency_s=1,metrics=score('Delhi','Delhi','Delhi',j)))
    (config.PRED/'pilot_evaluation.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    (config.PRED/'pilot_human.jsonl').write_text(json.dumps(dict(document_id='monolingual',method='m0',annotator_id='r',metrics=rows[0]['metrics']))+'\n')
    analyze('pilot'); assert (config.TABLES/'pilot_human_precision.csv').exists()


def test_source_sentence_ids_consistent():
    from src.preprocessing import normalize_text,number_sentences
    s='पहली पंक्ति\nअगली पंक्ति। एक और बात।'
    assert number_sentences(s)==number_sentences(normalize_text(s))


def test_offline_batch_to_judge(tmp_path,monkeypatch):
    from evaluation.run_experiments import run_judge
    for k in ('PRED','PROCESSED','LOGS'): monkeypatch.setattr(config,k,tmp_path/k.lower()); getattr(config,k).mkdir()
    a={**row(),'reference_summary':'AQI 450 है।','annotated_key_facts':'','original_document':'AQI 450 है।','source':'synthetic'}
    ds=pd.DataFrame([a]); ds.to_csv(config.PROCESSED/'dataset.csv',index=False)
    pipeline.run_batch(make_client(tmp_path/'cache'),ds,'dev','p',logs=config.LOGS,pred_dir=config.PRED)
    response={'claims':[{'claim':'AQI 450','verdict':'SUPPORTED','evidence_ids':['S1'],'evidence_quote':'AQI 450'}],'key_facts':[],'meaning_score':2,'key_entities':[]}
    judge=LLMClient(model='explicit-test-judge',backend=lambda p:{'text':json.dumps(response)},cache_dir=tmp_path/'judge',sleep=lambda _:None)
    p=run_judge('p',judge); assert len(pipeline.read_jsonl(p))==3
    ds.loc[0,'input_document']='changed'; ds.to_csv(config.PROCESSED/'dataset.csv',index=False)
    with pytest.raises(RuntimeError):run_judge('p',judge)
