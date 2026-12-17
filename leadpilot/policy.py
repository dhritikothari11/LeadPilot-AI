from .schema import Qualification

MAX_MESSAGES=3
TRANSITIONS={
 'New':{'Qualifying','Opted-out'},'Qualifying':{'Scored','Opted-out'},
 'Scored':{'Follow-up Sent','Handed Over','Parked','Awaiting Reply','Booking Offered','Booked (simulated)','Opted-out'},
 'Follow-up Sent':{'Qualifying','Opted-out','Closed'},'Awaiting Reply':{'Qualifying','Opted-out','Closed'},
 'Booking Offered':{'Qualifying','Opted-out','Closed'},'Booked (simulated)':{'Qualifying','Opted-out','Closed'},
 'Parked':{'Qualifying','Opted-out','Closed'},'Handed Over':{'Qualifying','Opted-out','Closed'},'Closed':{'Opted-out'},'Opted-out':set()}

def score(q:Qualification, contact:bool):
    signals={'service_fit':30 if q.need in ('website','app','automation','marketing') and q.intent=='buying' else 0,
             'budget':25 if (q.budget_inr or 0)>=25000 else 10 if (q.budget_inr or 0)>0 else 0,
             'timeline':20 if q.timeline_days is not None and q.timeline_days<=30 else 10 if q.timeline_days is not None else 0,
             'authority':15 if q.decision_maker is True else 0,'contact':10 if contact else 0}
    points=sum(signals.values()); known=sum([q.need is not None,q.budget_inr is not None,q.timeline_days is not None,q.decision_maker is not None,contact])
    confidence=round(.35+.13*known,2)
    if q.intent in ('irrelevant','browsing'): label='Cold'; confidence=.90
    elif q.intent=='unknown': label='Cold'; confidence=min(.55,confidence)
    elif signals['service_fit']==0: label='Cold'; confidence=min(.65,confidence)
    elif points>=75 and q.budget_inr is not None and q.timeline_days is not None and contact: label='Hot'
    else: label='Warm'
    return {'score':label,'points':points,'confidence':confidence,'signals':signals,'reason':f'{label}: {points}/100; intent={q.intent}; '+', '.join(f'{k}={v}' for k,v in signals.items())}

def route(q, decision, *, contact, injected, opted, fallback, sent, previous_status, message, no_reply=False):
    if opted: return 'opt_out','Opted-out',None
    if injected or q.sensitive or fallback or previous_status=='Handed Over': return 'human_review','Handed Over',None
    if previous_status=='Closed': return 'closed','Closed',None
    if decision['score']=='Cold' and q.intent in ('irrelevant','browsing'): return 'park','Parked',None
    if not contact or decision['confidence']<.60: return 'human_review','Handed Over',None
    if previous_status=='Booked (simulated)': return 'park','Parked',None
    if sent>=MAX_MESSAGES: return 'human_review','Handed Over',None
    if decision['score']=='Hot':
        if previous_status=='Booking Offered' and message.strip().lower() in ('slot a','slot b'):
            return 'booking_confirmed','Booked (simulated)',f'Demo only: {message.strip().upper()} recorded as your consultation preference. No live meeting has been booked.'
        return 'booking_offer','Booking Offered','Would you like a Google Meet consultation? Reply SLOT A (morning) or SLOT B (afternoon) to record a demo preference; actual availability is not confirmed.'
    if decision['score']=='Warm':
        missing=[]
        if q.budget_inr is None: missing.append('What budget range are you considering?')
        if q.timeline_days is None: missing.append('When would you like the project completed?')
        if missing and not no_reply and previous_status!='Awaiting Reply': return 'clarify','Awaiting Reply','Thanks for your enquiry. '+ ' '.join(missing[:2])
        return 'warm_followup','Follow-up Sent',f'Thanks for your interest in {q.need or "our services"}. Would you like to discuss your requirements with our team?'
    return 'park','Parked',None
