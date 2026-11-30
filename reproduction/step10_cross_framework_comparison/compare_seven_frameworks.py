"""Reproducible seven-framework comparison using saved included-bug evidence.
Run from any directory: python compare_seven_frameworks.py
"""
from pathlib import Path
import re
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
REP=HERE.parent
PAPER=HERE.parents[1]/'paper_reproduction'/'step4_own_pr_analysis'/'analysis_data.csv'
S6=REP/'step6_individual_framework_analysis'/'results'
S9=REP/'step9_individual_framework_analysis'/'results'
FRAMEWORKS=['LangChain','LlamaIndex','Haystack','AutoGen','CrewAI','Google ADK','OpenAI Agents SDK']
SOURCES=[('AutoGen',S6/'autogen','table'),('CrewAI',S6/'crewai','table'),('Google ADK',S9/'google_adk','distribution'),('OpenAI Agents SDK',S9/'openai_agents_sdk','distribution')]
OUT=HERE/'results_seven_frameworks'
CAUSES=[f'R{i}' for i in range(1,10)]
SYMPTOMS=[f'S{i}' for i in range(1,7)]

def load_count(path,codes):
    df=pd.read_csv(path)
    col=[c for c in df.columns if c.lower().strip()=='count']
    if len(col)!=1: raise ValueError(f'Missing single Count column in {path}')
    cat_col=next(c for c in df.columns if c!=col[0])
    extracted=df[cat_col].astype(str).str.extract(r'^\s*([RS]\d+)')[0]
    if extracted.isna().any() or extracted.duplicated().any() or not set(extracted).issubset(codes):raise ValueError(f'Invalid labels {path}')
    values=pd.to_numeric(df[col[0]], errors='raise')
    if values.isna().any() or (values<0).any() or (values%1!=0).any():raise ValueError(f'Invalid counts {path}')
    return pd.Series(values.astype(int).values,index=extracted).reindex(codes,fill_value=0)

def main():
    OUT.mkdir(exist_ok=True)
    orig=pd.read_csv(PAPER)
    if orig[['Framework','Root_Cause','Symptom']].isna().any().any():raise ValueError('Missing original dataset labels')
    causes={}; symptoms={}; sizes={}
    for fw, rows in orig.groupby('Framework'):
        if fw not in FRAMEWORKS:raise ValueError(f'Unknown original framework {fw}')
        c=rows.Root_Cause.astype(str).str.extract(r'^\s*(R\d+)')[0]
        s=rows.Symptom.astype(str).str.extract(r'^\s*(S\d+)')[0]
        if c.isna().any() or s.isna().any() or not set(c).issubset(CAUSES) or not set(s).issubset(SYMPTOMS): raise ValueError(f'Bad original labels {fw}')
        causes[fw]=c.value_counts().reindex(CAUSES,fill_value=0)
        symptoms[fw]=s.value_counts().reindex(SYMPTOMS,fill_value=0)
        sizes[fw]=len(rows)
    for fw,root,suffix in SOURCES:
        causes[fw]=load_count(root/f'root_cause_{suffix}.csv',CAUSES)
        symptoms[fw]=load_count(root/f'symptom_{suffix}.csv',SYMPTOMS)
        sizes[fw]=int(causes[fw].sum())
        if int(symptoms[fw].sum())!=sizes[fw]:raise ValueError(f'Cause/symptom count mismatch in {fw}')
    if set(sizes)!=set(FRAMEWORKS):raise ValueError(f'Missing frameworks: {set(FRAMEWORKS)-set(sizes)}')
    pd.DataFrame({'Framework':FRAMEWORKS,'Included':[sizes[f] for f in FRAMEWORKS]}).to_csv(OUT/'framework_sample_sizes.csv',index=False)
    for prefix,records,codes in [('root_cause',causes,CAUSES),('symptom',symptoms,SYMPTOMS)]:
        count=pd.DataFrame({fw:records[fw] for fw in FRAMEWORKS}).reindex(codes).fillna(0).astype(int)
        count.index.name='Category'
        pct=count.div(pd.Series(sizes),axis='columns').mul(100)
        count.to_csv(OUT/f'{prefix}_comparison_counts.csv')
        pct.round(2).to_csv(OUT/f'{prefix}_comparison_percentages.csv')
        fig,ax=plt.subplots(figsize=(14,6))
        pct.plot.bar(ax=ax,width=.83,rot=0)
        ax.set_title(f'{prefix.replace("_"," ").title()} across seven frameworks')
        ax.set(xlabel='Taxonomy category',ylabel='Percentage of included bugs',ylim=(0,100))
        ax.legend([f'{fw} (n={sizes[fw]})' for fw in FRAMEWORKS],loc='upper center',bbox_to_anchor=(0.5,-0.14),ncol=4,frameon=False)
        ax.grid(axis='y',alpha=.2)
        fig.savefig(OUT/f'{prefix}_comparison.png',dpi=230,bbox_inches='tight')
        plt.close(fig)
        fig,ax=plt.subplots(figsize=(11,5))
        im=ax.imshow(pct.T.values,aspect='auto',vmin=0,vmax=100,cmap='Blues')
        ax.set_xticks(range(len(codes)),codes)
        ax.set_yticks(range(len(FRAMEWORKS)),[f'{fw} (n={sizes[fw]})' for fw in FRAMEWORKS])
        for j in range(len(FRAMEWORKS)):
            for i in range(len(codes)):
                v=pct.iloc[i,j]
                ax.text(i,j,f'{v:.1f}%',ha='center',va='center',fontsize=8,color='white' if v>55 else 'black')
        ax.set_title(f'{prefix.replace("_"," ").title()} (within-framework %)')
        fig.colorbar(im,ax=ax,label='Percent of included bugs')
        fig.savefig(OUT/f'{prefix}_heatmap.png',dpi=230,bbox_inches='tight')
        plt.close(fig)
    # Contextual case candidates drawn from code-evidence text; not validated metamorphic relations.
    cases=[]
    original=orig.copy()
    original['Evidence']=original['Notes'].fillna('')
    original['PR_URL']=original['Page_URL']
    original['PR_Title']=original['Title']
    for fw in ['AutoGen','CrewAI']:
        d=pd.read_csv(S6/('autogen' if fw=='AutoGen' else 'crewai')/'included_bugs.csv')
        d['Evidence']=d['Final_Evidence'].fillna('')
        d['Root_Cause']=d['Final_Root_Cause'];d['Symptom']=d['Final_Symptom']
        original=pd.concat([original,d[['Framework','PR_URL','PR_Title','Evidence','Root_Cause','Symptom']]],ignore_index=True)
    key=re.compile(r'persist|restor|session|shard|tool.call|tool result|async|concurren|order|resum|terminat|finish.reason',re.I)
    for _,r in original.iterrows():
        description=str(r.get('PR_Title',''))+' '+str(r.get('Evidence',''))
        if key.search(description):
            cases.append({'Framework':r.Framework,'PR_URL':r.PR_URL,'PR_Title':r.PR_Title,'Root_Cause':r.Root_Cause,'Symptom':r.Symptom,'Evidence':str(r.Evidence)[:450]})
    pd.DataFrame(cases).to_csv(OUT/'metamorphic_candidate_prs.csv',index=False)
    n=sum(sizes.values());print('Framework counts:',sizes,'Grand total:',n)
    print('Overall R5:',sum(causes[x]['R5'] for x in FRAMEWORKS),'Overall S2:',sum(symptoms[x]['S2'] for x in FRAMEWORKS))
    print(f'Outputs: {OUT}')

if __name__=='__main__':main()
