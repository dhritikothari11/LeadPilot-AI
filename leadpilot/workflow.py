import json, re, sqlite3, time, uuid, os
from pathlib import Path
from datetime import datetime, timezone
from .schema import LeadInput, Qualification
from .qualify import extract, INJECTION, SENSITIVE, OPT_OUT
from .policy import score, route, TRANSITIONS

def now(): return datetime.now(timezone.utc).isoformat()
def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True)
def mask(s):
    if not isinstance(s,str): s=dump(s)
    s=re.sub(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}','[email]',s)
    s=re.sub(r'(?<!\w)\+?\d[\d ()-]{8,}\d(?!\w)','[phone]',s)
    return re.sub(r'(?<!\w)@[\w.]+','[handle]',s)

def normalize(source,payload):
    if source=='instagram':
        sender=payload.get('sender') or {}; m=payload.get('message')
        return LeadInput(source=source,event_id=payload.get('event_id'),message=m.get('text') if isinstance(m,dict) else m,email=sender.get('email'),phone=sender.get('phone'),handle=sender.get('username'),name=sender.get('name'))
    form=payload.get('form') or payload
    return LeadInput(source=source,event_id=payload.get('event_id'),message=form.get('message'),email=form.get('email'),phone=form.get('phone'),handle=form.get('instagram'),name=form.get('name'))

def identities(lead):
    result={}
    email=(lead.email or '').strip().lower()
    if not email:
        found=re.search(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}',lead.message); email=found[0].lower() if found else ''
    if re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): result['email']=email
    phone=re.sub(r'\D','',lead.phone or '')
    if len(phone)==10: phone='91'+phone # explicit India demo assumption
    if 10<=len(phone)<=15: result['phone']=phone
    handle=(lead.handle or '').strip().lower().lstrip('@')
    if re.fullmatch(r'[a-z0-9_.]{1,40}',handle): result['handle']=handle
    return result

class Workflow:
    def __init__(self, db='leadpilot.db', mode='offline', version='v2', client=None, delivery=None):
        self.db=str(db); self.mode=mode; self.version=version; self.client=client; self.delivery=delivery
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS leads(id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS aliases(kind TEXT,value TEXT,lead_id TEXT,PRIMARY KEY(kind,value));
            CREATE TABLE IF NOT EXISTS events(source TEXT,event_id TEXT,lead_id TEXT,result TEXT,PRIMARY KEY(source,event_id));
            CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,lead_id TEXT,at TEXT,kind TEXT,details TEXT);
            CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY,lead_id TEXT,action TEXT,message TEXT,status TEXT);
            CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY,at TEXT,event_key TEXT,stage TEXT,detail TEXT);''')
    def connect(self):
        c=sqlite3.connect(self.db,timeout=3); c.row_factory=sqlite3.Row; c.execute('PRAGMA busy_timeout=3000'); return c
    def audit(self,c,lid,kind,details): c.execute('INSERT INTO activity(lead_id,at,kind,details) VALUES(?,?,?,?)',(lid,now(),kind,mask(details)))
    def error(self,c,key,stage,detail): c.execute('INSERT INTO errors(at,event_key,stage,detail) VALUES(?,?,?,?)',(now(),mask(key),stage,mask(detail)))
    def ingest(self,source,payload,no_reply=False):
        lead=normalize(source,payload); key=f'{source}:{lead.event_id}'
        for attempt in range(3):
            try: return self._process(lead,no_reply)
            except sqlite3.Error as e:
                if attempt<2: time.sleep(.05*(attempt+1))
                else:
                    # Independent local spool survives database unavailability. No PII in error details.
                    with open(self.db+'.errors.jsonl','a') as f: f.write(dump({'at':now(),'event_key':mask(key),'stage':'crm','detail':type(e).__name__,'recovery':'replay original event'})+'\n')
                    raise RuntimeError('CRM unavailable; event must be replayed') from e
    def _process(self,lead,no_reply):
        key=f'{lead.source}:{lead.event_id}'; ids=identities(lead)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE') # single writer protects identities, status and simulated outbox
            event=c.execute('SELECT result FROM events WHERE source=? AND event_id=?',(lead.source,lead.event_id)).fetchone()
            if event: return {**json.loads(event[0]),'replayed':True}
            matches={r[0] for k,v in ids.items() for r in c.execute('SELECT lead_id FROM aliases WHERE kind=? AND value=?',(k,v))}
            conflict=len(matches)>1
            existing=len(matches)==1
            if existing:
                lid=next(iter(matches)); data=json.loads(c.execute('SELECT data FROM leads WHERE id=?',(lid,)).fetchone()[0])
            else:
                lid=str(uuid.uuid4()); data={'id':lid,'sources':[],'contacts':{},'name':None,'status':'New','owner':'automation','created_at':now(),'messages_sent':0,'qualification':{}}
            prior=data['status']; data['sources']=sorted(set(data['sources']+[lead.source])); data['source']=data['sources'][0]; data['updated_at']=now()
            if not conflict:
                data['contacts'].update(ids); data['name']=lead.name or data['name']
                for k,v in ids.items(): c.execute('INSERT OR IGNORE INTO aliases VALUES(?,?,?)',(k,v,lid))
            self.audit(c,lid,'capture',{'source':lead.source,'event_id':lead.event_id,'message':lead.message.replace(lead.name,'[name]') if lead.name else lead.message,'contact_types':list(ids),'identity_conflict':conflict})
            def transition(target):
                old=data['status']
                if old==target:return
                if target not in TRANSITIONS[old]: raise RuntimeError(f'Invalid transition {old} -> {target}')
                data['status']=target; self.audit(c,lid,'transition',{'from':old,'to':target})
            opted=prior=='Opted-out' or bool(OPT_OUT.search(lead.message)); injected=bool(INJECTION.search(lead.message)); sensitive=bool(SENSITIVE.search(lead.message))
            oldq=Qualification.model_validate(data['qualification']) if data['qualification'] else Qualification()
            if opted or injected or sensitive or conflict or prior=='Closed' or no_reply or (prior=='Booking Offered' and lead.message.strip().lower() in ('slot a','slot b')):
                q=oldq.model_copy(update={'sensitive':sensitive or oldq.sensitive}); meta={'model':'policy-only','prompt':self.version,'attempts':0,'input_tokens':0,'output_tokens':0,'errors':[],'outputs':[],'fallback':False}
            else:
                newq,meta=extract(lead.message,self.mode,self.version,self.client)
                values=oldq.model_dump()
                for k,v in newq.model_dump().items():
                    if v is not None and not(k=='intent' and v=='unknown') and not(k=='sensitive' and not v):values[k]=v
                q=Qualification.model_validate(values)
            if meta['fallback']: self.error(c,key,'llm',meta['errors'])
            self.audit(c,lid,'extraction',{'model':meta['model'],'prompt':meta['prompt'],'outputs':meta['outputs'],'validated':q.model_dump(),'errors':meta['errors']})
            contact=bool(data['contacts']); decision=score(q,contact)
            if opted: action,target,message='opt_out','Opted-out',None; transition(target)
            elif prior=='Closed': action,target,message='closed','Closed',None
            else:
                transition('Qualifying'); transition('Scored')
                action,target,message=route(q,decision,contact=contact,injected=injected or conflict,opted=False,fallback=meta['fallback'],sent=data['messages_sent'],previous_status=prior,message=lead.message,no_reply=no_reply)
                if message:
                    oid=f'{key}:message'; delivery_ok=False
                    for attempt in range(3):
                        try:
                            if self.delivery: self.delivery(oid,message)
                            delivery_ok=True; break
                        except Exception as e: last=type(e).__name__; time.sleep(.02)
                    c.execute('INSERT INTO outbox VALUES(?,?,?,?,?)',(oid,lid,action,message,'simulated_sent' if delivery_ok else 'failed'))
                    if delivery_ok: data['messages_sent']+=1
                    else: self.error(c,key,'delivery',last); action,target,message='human_review','Handed Over',None
                transition(target)
            data.update(decision); data['qualification']=q.model_dump(); data['owner']='sales-review' if target=='Handed Over' else 'automation'; data['action']=action
            self.audit(c,lid,'decision',{'decision':decision,'action':action,'message':message,'prompt':meta['prompt'],'model':meta['model']})
            c.execute('INSERT INTO leads VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data',(lid,dump(data)))
            result={'lead':data,'action':action,'message':message,'replayed':False,'deduplicated':existing,'usage':{k:meta[k] for k in ('model','prompt','input_tokens','output_tokens','attempts','fallback')}}
            c.execute('INSERT INTO events VALUES(?,?,?,?)',(lead.source,lead.event_id,lid,dump(result)))
            return result
    def leads(self):
        with self.connect() as c:return [json.loads(r[0]) for r in c.execute('SELECT data FROM leads ORDER BY rowid DESC')]
    def history(self,lid):
        with self.connect() as c:return [dict(r) for r in c.execute('SELECT at,kind,details FROM activity WHERE lead_id=? ORDER BY id',(lid,))]
    def errors(self):
        with self.connect() as c:return [dict(r) for r in c.execute('SELECT * FROM errors ORDER BY id DESC')]
    def outbox(self):
        with self.connect() as c:return [dict(r) for r in c.execute('SELECT * FROM outbox ORDER BY rowid DESC')]
