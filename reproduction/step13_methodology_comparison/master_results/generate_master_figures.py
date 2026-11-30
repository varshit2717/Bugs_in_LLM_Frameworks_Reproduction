"""Regenerate the two master comparison figures from recorded counts."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from consolidate_master_results import BASE, load_experiments

def plot(labels, series, title, filename):
    fig, ax = plt.subplots(figsize=(10,5))
    width = 0.8 / len(series)
    x = list(range(len(labels)))
    for i,(name,values) in enumerate(series.items()):
        bars=ax.bar([v+(i-(len(series)-1)/2)*width for v in x],values,width,label=name)
        ax.bar_label(bars,padding=3,fontsize=9)
    ax.set_xticks(x,labels); ax.set_ylabel('Number of tests'); ax.set_title(title)
    ax.set_ylim(0,max(max(v) for v in series.values())*1.2+1)
    ax.legend(); ax.spines[['top','right']].set_visible(False); fig.tight_layout()
    fig.savefig(BASE/filename,dpi=300,bbox_inches='tight'); plt.close(fig)

def main():
    rows=load_experiments()
    fields=['Buggy failures','Fixed passes']
    plot([r['Experiment'] for r in rows],{k:[r[k] for r in rows] for k in fields},'Historical defect evaluation by experiment','experiment_comparison.png')
    fields=['Buggy failures','Buggy passes','Fixed passes','Fixed failures']
    plot(['MR','EV'],{k:[sum(r[k] for r in rows if r['Phase']==p) for p in ('MR','EV')] for k in fields},'Recorded test outcomes by phase','phase_comparison.png')
    print('Created experiment_comparison.png and phase_comparison.png')

if __name__=='__main__':
    main()
