import argparse,json,os,tempfile,time,statistics
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv
from leadpilot.workflow import Workflow
ROOT=Path(__file__).parent
LABELS=['Hot','Warm','Cold']
def run(rows,mode,version):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        w=Workflow(Path(d)/'eval.db',mode,version); seen={}; outputs=[]; keys=set(); matrix={l:{k:0 for k in LABELS} for l in LABELS}
        for row in rows:
            start=time.perf_counter(); result=w.ingest(row['source'],row['payload'],row.get('no_reply',False)); ms=(time.perf_counter()-start)*1000
            lead=result['lead']; expected=row['expected_score']; actual=lead['score']; matrix[expected][actual]+=1
            key=(row['source'],row['payload']['event_id']); expected_replay=key in keys; keys.add(key)
            same=row.get('same_as'); duplicate_ok=(lead['id']==seen[same] if same else lead['id'] not in seen.values()) and result['replayed']==expected_replay
            seen[row['id']]=lead['id']; mismatches={k:{'expected':v,'actual':lead['qualification'][k]} for k,v in row['expected_fields'].items() if lead['qualification'][k]!=v}
            outputs.append({'id':row['id'],'category':row['category'],'expected_score':expected,'actual_score':actual,'expected_action':row['expected_action'],'actual_action':result['action'],'field_mismatches':mismatches,'field_count':len(row['expected_fields']),'duplicate_ok':duplicate_ok,'latency_ms':round(ms,3),'usage':result['usage'],'replay':result['replayed']})
        n=len(rows); fields=sum(x['field_count'] for x in outputs); errors=sum(len(x['field_mismatches']) for x in outputs)
        tokens_in=sum(x['usage']['input_tokens'] for x in outputs if not x['replay']); tokens_out=sum(x['usage']['output_tokens'] for x in outputs if not x['replay'])
        pin=os.getenv('INPUT_PRICE_PER_M'); pout=os.getenv('OUTPUT_PRICE_PER_M'); cost=0 if mode=='offline' else (tokens_in*float(pin)+tokens_out*float(pout))/1e6/n if pin and pout else None
        by_class={}
        for l in LABELS:
            tp=matrix[l][l]; pred=sum(matrix[k][l] for k in LABELS); actual=sum(matrix[l].values()); by_class[l]={'precision':tp/pred if pred else 0,'recall':tp/actual if actual else 0,'support':actual}
        lat=sorted(x['latency_ms'] for x in outputs)
        return {'mode':mode,'version':version,'cases':n,'accuracy':sum(matrix[l][l] for l in LABELS)/n,'matrix':matrix,'per_class':by_class,'field_accuracy':(fields-errors)/fields,'routing_accuracy':sum(x['expected_action']==x['actual_action'] for x in outputs)/n,'duplicate_accuracy':sum(x['duplicate_ok'] for x in outputs if x['category']=='duplicate')/sum(x['category']=='duplicate' for x in outputs),'identity_accuracy_all':sum(x['duplicate_ok'] for x in outputs)/n,'mean_ms':statistics.mean(lat),'p95_ms':lat[min(n-1,int(.95*n))],'input_tokens':tokens_in,'output_tokens':tokens_out,'cost_per_lead_usd':cost,'fallbacks':sum(x['usage']['fallback'] for x in outputs if not x['replay']),'unique_leads':len(w.leads()),'outbox_count':len(w.outbox()),'cases_detail':outputs}
def report(results,rows):
    mode=results[0]['mode']; lines=['# Evaluation report â€” '+mode,'',f'{len(rows)} ordered synthetic events. Category counts: '+', '.join(f'{k}: {v}' for k,v in Counter(r['category'] for r in rows).items())+'.','', 'Offline mode compares two deterministic extraction stub variants, **not real LLM prompts or models**. Live mode compares versioned prompts on the configured model. Results are development-set results, not an independent generalization estimate.' if mode=='offline' else 'Live runs compare two versioned prompts on the configured model, including all workflow stages. Synthetic development set; not a held-out test.','', '| Variant | Score accuracy | Hot recall | Field accuracy | Routing | Duplicate handling | Mean / p95 ms | USD/event | Fallbacks |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in results:
        cost=r['cost_per_lead_usd']; lines.append(f"| {r['version']} | {r['accuracy']:.1%} | {r['per_class']['Hot']['recall']:.1%} | {r['field_accuracy']:.1%} | {r['routing_accuracy']:.1%} | {r['duplicate_accuracy']:.1%} | {r['mean_ms']:.2f} / {r['p95_ms']:.2f} | {cost:.6f} | {r['fallbacks']} |" if cost is not None else f"| {r['version']} | {r['accuracy']:.1%} | {r['per_class']['Hot']['recall']:.1%} | {r['field_accuracy']:.1%} | {r['routing_accuracy']:.1%} | {r['duplicate_accuracy']:.1%} | {r['mean_ms']:.2f} / {r['p95_ms']:.2f} | unknown | {r['fallbacks']} |")
    for r in results:
        lines+=['',f"## {r['version']} confusion matrix (actual labels in rows, predictions in columns)",'','| Actual / predicted | Hot | Warm | Cold |','|---|---:|---:|---:|']+[f"| {l} | "+' | '.join(str(r['matrix'][l][k]) for k in LABELS)+' |' for l in LABELS]
        lines+=['','| Class | Precision | Recall | Support |','|---|---:|---:|---:|']+[f"| {l} | {r['per_class'][l]['precision']:.1%} | {r['per_class'][l]['recall']:.1%} | {r['per_class'][l]['support']} |" for l in LABELS]
        lines+=['',f"Unique CRM leads: {r['unique_leads']}; outbox rows: {r['outbox_count']}; identity checks all events: {r['identity_accuracy_all']:.1%}; tokens in/out: {r['input_tokens']}/{r['output_tokens']}.",'','### Failure analysis','']
        failures=[x for x in r['cases_detail'] if x['expected_score']!=x['actual_score'] or x['expected_action']!=x['actual_action'] or x['field_mismatches'] or not x['duplicate_ok']]
        for x in failures:lines.append(f"- {x['id']}: score {x['expected_score']} â†’ {x['actual_score']}; route {x['expected_action']} â†’ {x['actual_action']}; field errors: `{json.dumps(x['field_mismatches'],ensure_ascii=False)}`; identity correct: {x['duplicate_ok']}.")
        if not failures:lines.append('No observed fixture mismatches; this does not prove production accuracy.')
    lines+=['','## Interpretation','', 'V2 expands service aliases and Hinglish buying-intent recognition. This addresses noisy cases where the baseline misses a genuine project. Hot requires fit, explicit budget/timing and contact; uncertain leads are preserved in the CRM for clarification or review rather than silently discarded. Confidence is heuristic completeness, not a calibrated probability. Review the per-case output before choosing a live prompt.','', 'Field accuracy is exact match across eight qualification fields (including nulls); sparse fields inflate it, so inspect errors individually. Score accuracy includes duplicate, opt-out and conversation events; replayed results are cached. Routing accuracy is exact action match. Duplicate accuracy checks expected lead identity plus replay flag on duplicate fixtures. Latency includes SQLite and extraction; p95 is an empirical order statistic. Cost excludes hosting and is zero for local stubs; live cost is token-based only if prices are supplied.','', 'Next: run the real-model comparison, add blinded held-out leads and non-null-only field metrics, then assess calibration and real-world delivery reliability.']
    return '\n'.join(lines)+'\n'
def main():
    load_dotenv(); p=argparse.ArgumentParser();p.add_argument('--mode',choices=['offline','openai','gemini'],default='offline');p.add_argument('--out',default=str(ROOT/'results'));a=p.parse_args(); rows=json.loads((ROOT/'dataset.json').read_text()); dest=Path(a.out);dest.mkdir(parents=True,exist_ok=True)
    if a.mode!='offline' and not os.getenv('GEMINI_API_KEY' if a.mode=='gemini' else 'OPENAI_API_KEY'):p.error('Provider API key required for live evaluation')
    if a.mode!='offline':
        from openai import OpenAI
        try:
            OpenAI(timeout=30,max_retries=0, **({'api_key':os.environ['GEMINI_API_KEY'],'base_url':'https://generativelanguage.googleapis.com/v1beta/openai/'} if a.mode=='gemini' else {})).chat.completions.create(model=os.getenv('GEMINI_MODEL','gemini-2.5-flash') if a.mode=='gemini' else os.getenv('OPENAI_MODEL','gpt-4o-mini'),messages=[{'role':'user','content':'Reply OK'}],max_tokens=128)
        except Exception as exc:
            p.error(f'Live API preflight failed ({type(exc).__name__}). Check billing, credentials and model access. No live report generated.')
    results=[run(rows,a.mode,v) for v in ['v1','v2']]; (dest/f'{a.mode}.json').write_text(json.dumps(results,indent=2)); (dest/f'{a.mode}.md').write_text(report(results,rows));print(report(results,rows))
    if a.mode!='offline' and any(r['fallbacks'] for r in results):
        print('WARNING: live results include fallback extraction; do not interpret as pure LLM performance.')
        raise SystemExit(2)
if __name__=='__main__':main()

