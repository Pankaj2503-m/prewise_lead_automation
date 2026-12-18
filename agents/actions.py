def route(q):
    if q.opt_out: return 'OPTED_OUT','Opt-out recorded; no further contact.'
    if q.sensitive: return 'HUMAN_REVIEW','Sensitive content routed for human review.'
    if q.confidence<0.55: return 'HUMAN_REVIEW','Low confidence routed for human review.'
    if q.classification.value=='HOT': return 'MEETING_SIMULATED','Simulated consultation invitation and meeting booking.'
    if q.classification.value=='WARM': return 'FOLLOW_UP_QUEUED','Personalized follow-up queued for simulation.'
    return 'NURTURE','Placed in low-priority nurture.'
