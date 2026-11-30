"""Generate the five ASE-style plots from final_analysis_data.csv.
Usage from step5_cross_repo_validation directory:
    python generate_cross_repo_figures.py
Produces results/figures/*.png and results/figures/*.csv.
"""
from pathlib import Path
import argparse
import re
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MPath

R=[f'R{i}' for i in range(1,10)]
S=[f'S{i}' for i in range(1,7)]
C=['DP','CS','AC','FM']
R_NAME={'R1':'API Misuse','R2':'Incompatibility','R3':'Assignment','R4':'Parameter/Argument','R5':'Code Logic','R6':'Import Error','R7':'Typo','R8':'Exception Handling','R9':'Numerical Computation'}
S_NAME={'S1':'Crash','S2':'Incorrect Functionality','S3':'Unexpected Output','S4':'Hang','S5':'External Connection Failure','S6':'Unidentified'}
C_NAME={'DP':'Data Preprocessing','CS':'Core Schema','AC':'Agent Construction','FM':'Featured Module'}

def code(x):
    match=re.match(r'^([A-Z]{1,2}\d?|[A-Z]{2})(?:\b|\s)',str(x).strip())
    return match.group(1) if match else str(x).strip()

def matrix(df,rowname,groups,cats):
    count=pd.crosstab(df[rowname],df['Framework' if groups==['AutoGen','CrewAI'] else 'Final_Component'])
    return count.reindex(index=cats,columns=groups,fill_value=0)

def heat(count,title,filename,output,rowlabels):
    cols=list(count.columns)
    denom=count.sum(axis=0)
    perc=count.div(denom.replace(0,np.nan),axis=1).fillna(0)*100
    fig,ax=plt.subplots(figsize=(max(9,1.7*len(cols)+4),max(5,0.6*len(count)+2.0)),dpi=180)
    im=ax.imshow(perc.to_numpy(),aspect='auto',cmap='Blues',vmin=0,vmax=max(50,float(perc.max().max())))
    ax.set_xticks(range(len(cols)),[{'DP':'DP','CS':'CS','AC':'AC','FM':'FM'}.get(x,x) for x in cols])
    ax.set_yticks(range(len(count)),[f'{v}  {rowlabels[v]}' for v in count.index])
    for i in range(len(count)):
        for j in range(len(cols)):
            v=perc.iat[i,j]; n=int(count.iat[i,j]); color='white' if v>0.67*im.norm.vmax else '#18293b'
            ax.text(j,i,f'{v:.1f}%\n({n})',ha='center',va='center',fontsize=8.7,color=color)
    for spine in ax.spines.values():spine.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title,fontsize=15,weight='bold',pad=18)
    ax.set_xlabel('Percentage normalized within each column (n shown in parentheses)',fontsize=9,labelpad=13)
    plt.colorbar(im,ax=ax,fraction=.027,pad=.02,label='Within-column percentage (%)')
    fig.tight_layout(); fig.savefig(output/filename,bbox_inches='tight');plt.close(fig)
    count.to_csv(output/filename.replace('.png','_counts.csv'))
    perc.round(3).to_csv(output/filename.replace('.png','_percent.csv'))

def sankey(count,output):
    total=count.to_numpy().sum()
    # Matplotlib alluvial: flows preserve exact frequency; no extra dependency required.
    lc=count.sum(axis=1);rc=count.sum(axis=0)
    fig,ax=plt.subplots(figsize=(13,8),dpi=180)
    ax.set_xlim(0,1);ax.set_ylim(-.02,1.02);ax.axis('off')
    colors=plt.cm.tab20(np.linspace(0,0.85,len(count)))
    gap=.014
    span=1-gap*(max(len(count),len(count.columns))-1)
    left_heights=(lc/total)*span
    right_heights=(rc/total)*span
    lx,rx=.22,.77; bar_w=.025
    lpos={};rpos={};y=1
    for i,k in enumerate(count.index):
        h=left_heights[k]; y-=h; lpos[k]=y;ax.add_patch(Rectangle((lx,y),bar_w,h,facecolor=colors[i],edgecolor='none'));ax.text(lx-.012,y+h/2,f'{k} ({int(lc[k])})',ha='right',va='center',fontsize=10);y-=gap
    y=1
    for j,k in enumerate(count.columns):
        h=right_heights[k];y-=h;rpos[k]=y;ax.add_patch(Rectangle((rx,y),bar_w,h,facecolor='#46627a',edgecolor='none'));ax.text(rx+bar_w+.01,y+h/2,f'{k} ({int(rc[k])})',ha='left',va='center',fontsize=10);y-=gap
    left_used={k:0.0 for k in count.index};right_used={k:0.0 for k in count.columns}
    for i,a in enumerate(count.index):
        for b in count.columns:
            v=int(count.loc[a,b]);
            if not v:continue
            h=v/total*span
            y0=lpos[a]+left_used[a];y1=rpos[b]+right_used[b]
            left_used[a]+=h;right_used[b]+=h
            x0=lx+bar_w;x1=rx
            verts=[(x0,y0),(0.5,y0),(0.5,y1),(x1,y1),(x1,y1+h),(0.5,y1+h),(0.5,y0+h),(x0,y0+h),(x0,y0)]
            cmds=[MPath.MOVETO,MPath.CURVE4,MPath.CURVE4,MPath.CURVE4,MPath.LINETO,MPath.CURVE4,MPath.CURVE4,MPath.CURVE4,MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts,cmds),facecolor=colors[i],alpha=.58,edgecolor='none'))
    ax.text(.23,1.018,'ROOT CAUSE',ha='center',weight='bold',fontsize=12)
    ax.text(.78,1.018,'SYMPTOM',ha='center',weight='bold',fontsize=12)
    ax.set_title(f'Figure 9 equivalent — Root cause to symptom (n={total})',fontsize=16,weight='bold',pad=22)
    fig.savefig(output/'fig9_cause_symptom_sankey.png',bbox_inches='tight');plt.close(fig)
    count.to_csv(output/'fig9_cause_symptom_matrix.csv')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',default='data/final_analysis_data.csv');parser.add_argument('--output',default='results/figures');args=parser.parse_args()
    input_path=Path(args.input);output=Path(args.output);output.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(input_path)
    assert df['Blind_ID'].is_unique,'Duplicate Blind_IDs'
    assert len(df)==64, f'Expected locked sample 64, found {len(df)}'
    assert set(df['Framework'])=={'AutoGen','CrewAI'}
    for col,allowed in [('Final_Root_Cause',R),('Final_Symptom',S),('Final_Component',C)]:
        df[col]=df[col].map(code)
        assert df[col].isin(allowed).all(),f'Invalid {col}: {df.loc[~df[col].isin(allowed),col].unique()}'
    fw=['AutoGen','CrewAI']
    rootfw=pd.crosstab(df['Final_Root_Cause'],df['Framework']).reindex(index=R,columns=fw,fill_value=0)
    symptomfw=pd.crosstab(df['Final_Symptom'],df['Framework']).reindex(index=S,columns=fw,fill_value=0)
    rootcomp=pd.crosstab(df['Final_Root_Cause'],df['Final_Component']).reindex(index=R,columns=C,fill_value=0)
    symptomcomp=pd.crosstab(df['Final_Symptom'],df['Final_Component']).reindex(index=S,columns=C,fill_value=0)
    cause_symptom=pd.crosstab(df['Final_Root_Cause'],df['Final_Symptom']).reindex(index=R,columns=S,fill_value=0)
    for t in [rootfw,symptomfw,rootcomp,symptomcomp,cause_symptom]:assert t.values.sum()==len(df)
    heat(rootfw,'Figure 4 equivalent — Root causes across frameworks','fig4_root_cause_framework.png',output,R_NAME)
    heat(rootcomp,'Figure 5 equivalent — Root causes across components','fig5_root_cause_component.png',output,R_NAME)
    heat(symptomfw,'Figure 7 equivalent — Symptoms across frameworks','fig7_symptom_framework.png',output,S_NAME)
    heat(symptomcomp,'Figure 8 equivalent — Symptoms across components','fig8_symptom_component.png',output,S_NAME)
    sankey(cause_symptom,output)
    print(f'PASS: {len(df)} included PRs, framework counts = {df.Framework.value_counts().to_dict()}')
    print('Root causes:',df.Final_Root_Cause.value_counts().to_dict())
    print('Symptoms:',df.Final_Symptom.value_counts().to_dict())
    print('Components:',df.Final_Component.value_counts().to_dict())
    print('Figures created in:',output.resolve())

if __name__=='__main__':main()
