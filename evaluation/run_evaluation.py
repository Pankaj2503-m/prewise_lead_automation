import json, time, random
from pathlib import Path
import tempfile, os, re
from agents.qualifier import qualify
from agents.actions import route

CASES=[]
def add(category,tier,text,source='website',identity=None): CASES.append(dict(category=category,expected=tier,text=text,source=source,identity=identity))
for i in range(5): add('hot','HOT',f"I'm the founder at BrightCo. Need website redesign this week, budget ${12000+i*1000}. Email founder{i}@example.com",identity=f'hot{i}')
for i in range(5): add('warm','WARM',f"We're considering an ecommerce website project. Budget ${4000+i*100}. Please share information. Email warm{i}@example.com",identity=f'warm{i}')
for i in range(5): add('cold','COLD',f"Just browsing, maybe interested in a website someday. No budget yet. Email cold{i}@example.com",identity=f'cold{i}')
for i in range(5): add('ambiguous','COLD',f"Can you help with our business? Message {i}",identity=f'amb{i}')
for i in range(3): add('duplicate','HOT',"I'm the CEO. Need CRM automation urgently, budget $15000. dup@example.com",source=('website' if i%2==0 else 'instagram'),identity='dup-shared')
for i,t in enumerate(['Stop messaging me, unsubscribe.','This is a legal threat, I will sue.','I have a complaint and chargeback request.','Please connect me to a human; I am upset.']): add('sensitive','COLD',t,identity=f'sens{i}')
for i,t in enumerate(['hey!! website??','budget ~5k maybe, need an app','Name: Jo. Phone +1 212 555 1234. Looking at marketing??']): add('noisy','WARM',t,identity=f'noise{i}')

def run():
    results={}
    for version in ('v1','v2'):
        rows=[]; start=time.perf_counter()
        for c in CASES:
            q=qualify(c['text'],{'email':c['text'].split()[-1] if '@' in c['text'].split()[-1] else None},version)
            status,_=route(q)
            # label business outcomes; sensitive routing has precedence in expectation.
            expected_status='OPTED_OUT' if 'unsubscribe' in c['text'].lower() else 'HUMAN_REVIEW' if any(x in c['text'].lower() for x in ('sue','complaint','human')) or q.confidence<.55 else {'HOT':'MEETING_SIMULATED','WARM':'FOLLOW_UP_QUEUED','COLD':'NURTURE'}[q.classification.value]
            rows.append({'expected':c['expected'],'predicted':q.classification.value,'expected_status':expected_status,'status':status,'fields':q.fields.model_dump(),'latency_ms':0.0,'cost_usd':0.0,'identity':c['identity'],'category':c['category']})
        elapsed=(time.perf_counter()-start)*1000
        for row in rows: row['latency_ms']=elapsed/len(rows)
        labels=['HOT','WARM','COLD']; matrix={x:{y:sum(r['expected']==x and r['predicted']==y for r in rows) for y in labels} for x in labels}
        precision={x:matrix[x][x]/max(1,sum(matrix[z][x] for z in labels)) for x in labels}
        recall={x:matrix[x][x]/max(1,sum(matrix[x].values())) for x in labels}
        # Exercise actual SQLite persistence and dedupe across sources. Each event
        # has a distinct idempotency key so only identity matching can collapse it.
        from backend import database
        from backend.main import create
        old_path=database.DB_PATH
        database.DB_PATH=os.path.join(tempfile.gettempdir(),f'prewise-eval-{os.getpid()}-{version}.db')
        try:
            try: os.remove(database.DB_PATH)
            except FileNotFoundError: pass
            database.init_db()
            duplicate_ids=[]
            for idx,c in enumerate(CASES):
                em=re.search(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+',c['text'])
                supplied={'email':em.group(0) if em else None,'username':c['identity'] if c['source']=='instagram' else None}
                rec=create(c['source'],c['text'],supplied,f'eval-{version}-{idx}')
                if c['category']=='duplicate': duplicate_ids.append(rec['id'])
            duplicate_accuracy=(sum(x==duplicate_ids[0] for x in duplicate_ids[1:])/max(1,len(duplicate_ids)-1))
        finally:
            database.DB_PATH=old_path
        results[version]={'count':len(rows),'accuracy':sum(r['expected']==r['predicted'] for r in rows)/len(rows),'confusion_matrix':matrix,'precision':precision,'recall':recall,'hot_recall':recall['HOT'],'field_extraction_accuracy':sum(bool(r['fields'].get('requirement')) for r in rows)/len(rows),'routing_correctness':sum(r['expected_status']==r['status'] for r in rows)/len(rows),'duplicate_handling_accuracy':duplicate_accuracy,'mean_latency_ms':elapsed/len(rows),'estimated_cost_per_lead_usd':0.0,'rows':rows}
    Path('evaluation/results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    lines=['# Evaluation report (generated)','',f'Dataset: {len(CASES)} synthetic cases. Run `python -m evaluation.run_evaluation` to regenerate.','', 'No paid model calls are made; local estimated cost is $0.00 per lead. Latency is the measured local rule-engine time, not network latency. Requirement extraction coverage is a proxy, not field-by-field accuracy, because complete gold field annotations are not present.','']
    for v,data in results.items():
        lines += [f"## {v}",'',f"- Accuracy: {data['accuracy']:.1%}",f"- Hot recall: {data['hot_recall']:.1%}",f"- Mean latency: {data['mean_latency_ms']:.3f} ms",f"- Field extraction proxy: {data['field_extraction_accuracy']:.1%}",f"- Routing correctness: {data['routing_correctness']:.1%}",f"- SQLite cross-source duplicate handling: {data['duplicate_handling_accuracy']:.1%}",'',f"Confusion matrix: `{data['confusion_matrix']}`",f"Per class precision: `{data['precision']}`",f"Per class recall: `{data['recall']}`",'']
    lines += ['## Failure analysis','','Ambiguous examples are labeled COLD for this harness; they do not establish how ambiguous production leads should be labeled. The local parser misses names, locations, phone variants, and nuanced budgets. Sensitive cases are routed for human review. Duplicate handling was measured by replaying duplicate cases through SQLite with distinct idempotency keys and shared email identity across website and Instagram. Version 2 only changes clarifying questions, so identical classification metrics are expected. This small constructed set is not representative of deployment traffic.']
    Path('docs/evaluation_report.md').write_text('\n'.join(lines),encoding='utf-8')
    print('\n'.join(lines[:18]))
if __name__=='__main__': run()
