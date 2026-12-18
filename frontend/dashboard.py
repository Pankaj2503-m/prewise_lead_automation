import streamlit as st, requests, pandas as pd
API='http://127.0.0.1:8000'
st.set_page_config(page_title='Prewise Lead Desk',layout='wide')
st.title('Prewise Lead Desk')
try: rows=requests.get(API+'/leads',timeout=3).json()
except Exception: st.error('Start the FastAPI service first: uvicorn backend.main:app --reload'); st.stop()
df=pd.DataFrame(rows)
if df.empty: st.info('No leads yet. Submit a lead to the API to begin.'); st.stop()
a,b,c,d=st.columns(4)
a.metric('Total leads',len(df)); b.metric('Hot',int((df.tier=='HOT').sum())); c.metric('Warm',int((df.tier=='WARM').sum())); d.metric('Cold',int((df.tier=='COLD').sum()))
st.bar_chart(df.tier.value_counts())
q=st.text_input('Search name, email, company or requirement')
tiers=st.multiselect('Classification',sorted(df.tier.unique()),default=sorted(df.tier.unique()))
view=df[df.tier.isin(tiers)]
if q:
    view=view[view.astype(str).apply(lambda col: col.str.contains(q,case=False,na=False)).any(axis=1)]
st.dataframe(view[['id','source','tier','score','confidence','status','created_at']],use_container_width=True,hide_index=True)
st.subheader('Lead detail and review queue')
for _,r in view.iterrows():
    with st.expander(f"{r.get('tier')} · {r.get('fields',{}).get('name') or r.get('id')[:8]} · {r.get('status')}"):
        st.write(r.get('reason')); st.json(r.get('fields',{})); st.caption(f"Confidence: {r.get('confidence',0):.2f} · Signals/scoring: {r.get('score')}/100")
        if r.get('status')=='HUMAN_REVIEW': st.warning('Human review required')
        detail=requests.get(f"{API}/leads/{r['id']}",timeout=3).json(); st.write(detail.get('activity',[]))
        choice=st.selectbox('Manual status', ['HUMAN_REVIEW','NURTURE','OPTED_OUT'],key=r['id'])
        if st.button('Update status',key='btn'+r['id']):
            res=requests.patch(f"{API}/leads/{r['id']}/status",params={'new_status':choice},timeout=3)
            st.success(res.text) if res.ok else st.error(res.text)
st.subheader('Failed action queue')
try:
    failed=requests.get(API+'/errors',timeout=3).json()
    st.dataframe(pd.DataFrame(failed),use_container_width=True,hide_index=True) if failed else st.caption('No failed actions or qualification errors.')
except Exception: st.warning('Could not load the error queue.')
