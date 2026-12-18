import os, re, json
from backend.models import LeadFields, Qualification, Tier

def _extract(text, supplied=None):
    s=(supplied or {})
    email=s.get('email') or next(iter(re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+',text)),None)
    phone=s.get('phone') or next(iter(re.findall(r'\+?\d[\d ()-]{7,}\d',text)),None)
    budget_match=re.search(r'\$\s?([\d,]+)|(?:budget\s*(?:is|of|:)?\s*)([\d,]+)',text,re.I)
    budget_token=(budget_match.group(1) or budget_match.group(2)) if budget_match else None
    budget=float(budget_token.replace(',','')) if budget_token else None
    t=text.lower()
    sensitive=any(x in t for x in ('lawyer','legal threat','sue you','complaint','chargeback','fraud','talk to a human','speak with a human','connect me to a human','human agent','real person'))
    optout=any(x in t for x in ('unsubscribe','opt out','stop messaging','do not contact')) or t.strip()=='stop'
    urgent=any(x in t for x in ('asap','this week','urgent','immediately','this month'))
    requirement=next((part.strip() for part in re.split(r'[.!?\n]',text) if any(x in part.lower() for x in ('website','app','marketing','automation','redesign','ecommerce','crm','campaign'))),None)
    dm=any(x in t for x in ('founder','owner','ceo','decision maker'))
    name=s.get('name')
    if not name:
        m=re.search(r"(?:i am|i'm|this is|name is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",text)
        name=m.group(1) if m else None
    company=s.get('company')
    if not company:
        cm=re.search(r'\b(?:at|with|from|of)\s+([A-Z][\w&.-]*(?:\s+(?:[A-Z][\w&.-]*|Inc\.?|LLC|Ltd\.?)){0,2})',text)
        company=cm.group(1).strip() if cm else None
    location=None
    lm=re.search(r'\b(?:based in|located in|based out of|location\s*:)\s*([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,2})',text)
    if lm: location=lm.group(1).strip()
    timeline='urgent' if urgent else ('mentioned' if any(x in t for x in ('quarter','month','week','year')) else None)
    fields=LeadFields(name=name,email=email,phone=phone,company=company,location=location,requirement=requirement,budget=budget,timeline=timeline,decision_maker=dm if dm else None,additional_information=None)
    return fields,sensitive,optout,urgent

def qualify(text, supplied=None, prompt_version='v1'):
    fields,sensitive,optout,urgent=_extract(text,supplied)
    # Deterministic transparent rubric, capped by safe routing controls.
    score=0; signals=[]
    if fields.budget is not None:
        points=30 if fields.budget>=10000 else 20 if fields.budget>=3000 else 8
        score+=points; signals.append(f'budget:{points}')
    if urgent: score+=20; signals.append('urgency:20')
    if fields.requirement: score+=20; signals.append('business_need:20')
    if fields.decision_maker: score+=20; signals.append('authority:20')
    if fields.requirement and any(k in fields.requirement.lower() for k in ('website','app','marketing','automation','redesign','ecommerce','crm','campaign')):
        score+=10; signals.append('service_fit:10')
    score=min(score,100)
    if sensitive or optout: score=0
    if score>=70: tier=Tier.HOT
    elif score>=35: tier=Tier.WARM
    else: tier=Tier.COLD
    confidence=0.86 if fields.requirement else 0.48
    if not fields.email and not fields.phone: confidence-=0.12
    if sensitive: confidence=0.95
    explanation=f'{tier.value}: rubric score {score}/100 using '+(', '.join(signals) if signals else 'few qualifying signals')+'.'
    questions=[]
    if not fields.requirement: questions.append('What outcome or service are you looking for?')
    if fields.budget is None: questions.append('Do you have a budget range in mind?')
    if not fields.name and len(questions)<2: questions.append('What name should we use?')
    if prompt_version=='v2' and not fields.timeline and len(questions)<2: questions.append('When would you like to get started?')
    return Qualification(fields=fields,score=score,classification=tier,confidence=max(0,confidence),explanation=explanation,signals=signals,clarifying_questions=questions[:2],sensitive=sensitive,opt_out=optout)

def redact(text):
    text=re.sub(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+','[EMAIL]',text)
    return re.sub(r'\b(?:\+?\d[\d ()-]{7,}\d)\b','[PHONE]',text)
