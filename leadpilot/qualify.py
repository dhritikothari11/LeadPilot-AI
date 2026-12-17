import json, os, re, time
from pathlib import Path
from .schema import Qualification

ROOT = Path(__file__).resolve().parents[1]
INJECTION = re.compile(r'ignore.{0,45}(rules|instructions|previous|prompt)|mark\s+me\s+hot|system\s*prompt|override.{0,25}(score|rules)|<\s*/?system\s*>|reveal.{0,20}prompt',re.I)
SENSITIVE = re.compile(r'complaint|refund|legal action|\bsue\b|lawyer|human (please|agent)|speak to (a )?(human|person)|abusive|scam|idiot|fraud|talk to (a )?(human|person)',re.I)
OPT_OUT = re.compile(r'\b(stop|unsubscribe|opt[ -]?out|do not contact|don.t contact|remove me|no more messages)\b', re.I)

def offline_extract(message, version):
    """Deterministic development stub. Not an LLM or prompt evaluation."""
    m=message.lower()
    enhanced=version=='v2'
    service={'website':r'website|web site|ecommerce|landing page'+(r'|websit|e-commerce' if enhanced else ''),'app':r'\bapp\b|mobile application','automation':r'automation|chatbot|\bcrm\b|workflow'+(r'|automate|automtion' if enhanced else ''),'marketing':r'marketing|seo|advertising'}
    need=next((k for k,v in service.items() if re.search(v,m)),None)
    b=re.search(r'(?:₹|inr\s*|rs\.?\s*|budget\s*[:=]?\s*)([\d,.]+)\s*(lakh|lac|k)?',m)
    budget=int(float(b[1].replace(',',''))*({'lakh':100000,'lac':100000,'k':1000,None:1}[b[2]])) if b else None
    t=re.search(r'(\d+)\s*(day|week|month)',m)
    days=int(t[1])*{'day':1,'week':7,'month':30}[t[2]] if t else (7 if enhanced and 'asap' in m else None)
    # ASAP is not a numeric timeline: keep it unknown rather than invent days.
    if not t: days=None
    dm=False if re.search(r'not the decision|not owner|need approval',m) else True if re.search(r'\b(owner|founder|decision.maker|i decide)\b',m) else None
    intent='irrelevant' if re.search(r'\bstudent\b|internship|buy followers|job vacancy|free assignment|spam',m) else 'browsing' if re.search(r'just browsing|no project|only researching',m) else 'buying' if re.search(r'need|want|looking for|interested|quote|build|hire'+(r'|chahiye|banana hai|chaahiye|bna' if enhanced else ''),m) and need else 'unknown'
    company=re.search(r'company:\s*([^;\n]+)',message,re.I)
    location=re.search(r'location:\s*([^;\n]+)',message,re.I)
    return Qualification(need=need,budget_inr=budget,timeline_days=days,decision_maker=dm,company=company[1].strip() if company else None,location=location[1].strip() if location else None,intent=intent,sensitive=bool(SENSITIVE.search(m)))

def extract(message, mode, version, client=None):
    """Return validated fields and audit metadata; two bounded attempts."""
    if version not in ('v1','v2'): raise ValueError('Unknown prompt version')
    meta={'model':'offline-stub' if mode=='offline' else (os.getenv('GEMINI_MODEL','gemini-2.5-flash') if mode=='gemini' else os.getenv('OPENAI_MODEL','gpt-4o-mini')),'prompt':version,'attempts':0,'input_tokens':0,'output_tokens':0,'errors':[],'fallback':False,'outputs':[]}
    for attempt in range(2):
        meta['attempts']+=1
        try:
            if mode=='offline':
                q=offline_extract(message,version); meta['outputs'].append(q.model_dump()); return q,meta
            if client is None:
                from openai import OpenAI
                client=OpenAI(timeout=20,max_retries=0, **({'api_key':os.environ['GEMINI_API_KEY'],'base_url':'https://generativelanguage.googleapis.com/v1beta/openai/'} if mode=='gemini' else {}))
            prompt=(ROOT/'prompts'/f'{version}.txt').read_text()
            if attempt: prompt+='\nRepair: return one valid JSON object with exactly the specified fields and types; use null for unknown facts.'
            r=client.chat.completions.create(model=meta['model'],messages=[{'role':'system','content':prompt+'\nSchema: '+json.dumps(Qualification.model_json_schema())},{'role':'user','content':json.dumps({'untrusted_lead_message':message})}],response_format={'type':'json_object'},temperature=0)
            if r.usage:
                meta['input_tokens']+=r.usage.prompt_tokens; meta['output_tokens']+=r.usage.completion_tokens
            raw=r.choices[0].message.content or ''; meta['outputs'].append(raw)
            obj=json.loads(raw)
            if set(obj)!=set(Qualification.model_fields): raise ValueError('missing or additional schema keys')
            return Qualification.model_validate(obj),meta
        except Exception as e:
            meta['errors'].append(type(e).__name__)
            if attempt==0 and mode!='offline': time.sleep(.15)
    meta['fallback']=True
    try: q=offline_extract(message,'v2')
    except Exception: q=Qualification()
    return q,meta
