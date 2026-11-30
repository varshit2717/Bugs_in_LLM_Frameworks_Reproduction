"""Generate figures from recorded EV CSVs. Requires matplotlib."""
import csv
from pathlib import Path
from collections import Counter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'figures';OUT.mkdir(exist_ok=True)
def read(f):
    with (ROOT/f).open(encoding='utf-8-sig',newline='') as s:return list(csv.DictReader(s))
cases=read('evaluation_test_evidence.csv'); meta=read('evaluation_taxonomy.csv');ids=[m['EV ID'] for m in meta]
def plot(name,labels,series,ylabel,title):
    fig,ax=plt.subplots(figsize=(8,4.5),layout='constrained');w=.75/len(series)
    for i,(label,vals) in enumerate(series):
        b=ax.bar([j-.375+w*(i+.5) for j in range(len(labels))],vals,w,label=label);ax.bar_label(b,padding=3)
    ax.set_xticks(range(len(labels)),labels);ax.set_ylabel(ylabel);ax.set_title(title);ax.set_ylim(0,max(1,max(max(v) for _,v in series))*1.25);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    if len(series)>1:ax.legend(frameon=False)
    fig.savefig(OUT/(name+'.png'),dpi=220);plt.close(fig)
plot('01_outcomes_by_experiment',ids,[(s,[sum(r['EV ID']==k and r[col]==val for r in cases) for k in ids]) for s,col,val in [('Buggy failures','Buggy','FAIL'),('Fixed passes','Fixed','PASS')]],'Test cases','Historical revision outcomes by experiment')
plot('02_revision_comparison',['Buggy','Fixed'],[(s,[sum(r[c]==v for r in cases) for c in ['Buggy','Fixed']]) for s,v in [('Failed','FAIL'),('Passed','PASS')]],'Test cases','Buggy versus fixed outcomes')
for i,key in enumerate(['Framework','Root cause','Symptom','Component'],3):
    c=Counter(r[key] for r in meta);plot(f'{i:02d}_{key.lower().replace(" ","_")}',list(c),[(key,list(c.values()))],'Historical defects',key+' coverage (provisional taxonomy)' if key!='Framework' else 'Framework coverage')
print('Created six figures in',OUT)
