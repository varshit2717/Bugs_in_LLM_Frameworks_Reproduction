#!/usr/bin/env python3
"""Regenerate six MR01–MR05 comparison figures from the consolidated .xlsx.

Requires: pip install matplotlib
Run: python generate_mr_figures.py
Reads XLSX directly using Python's standard-library ZIP/XML reader; no Excel required.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
S = {'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
     'rel':'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
     'p':'http://schemas.openxmlformats.org/package/2006/relationships'}


def read_sheet(zipfile: ZipFile, sheet_name: str):
    """Read cell values from xlsx. Source input columns are literals; formulas not required."""
    workbook=ET.fromstring(zipfile.read('xl/workbook.xml'))
    rels=ET.fromstring(zipfile.read('xl/_rels/workbook.xml.rels'))
    relation={r.attrib['Id']:r.attrib['Target'] for r in rels}
    sheet=next((x for x in workbook.findall('.//m:sheets/m:sheet',S) if x.get('name')==sheet_name),None)
    if sheet is None:raise ValueError(f'Missing sheet: {sheet_name}')
    rid=sheet.get(f'{{{S["rel"]}}}id'); target=relation[rid].lstrip('/')
    path=target if target.startswith('xl/') else 'xl/'+target
    shared=[]
    if 'xl/sharedStrings.xml' in zipfile.namelist():
        sharedroot=ET.fromstring(zipfile.read('xl/sharedStrings.xml'))
        shared=[''.join(el.itertext()) for el in sharedroot.findall('m:si',S)]
    root=ET.fromstring(zipfile.read(path))
    rows=[]
    for row in root.findall('.//m:sheetData/m:row',S):
        cells={}
        for c in row.findall('m:c',S):
            letters=re.match(r'[A-Z]+',c.get('r')).group()
            col=0
            for ch in letters:col=col*26+(ord(ch)-64)
            node=c.find('m:v',S); inline=c.find('m:is',S)
            if c.get('t')=='s' and node is not None:val=shared[int(node.text)]
            elif inline is not None:val=''.join(inline.itertext())
            elif node is not None:val=node.text or ''
            else:val=''
            cells[col-1]=val
        if cells:rows.append([cells.get(i,'') for i in range(max(cells)+1)])
    headers=rows[0]
    return [dict(zip(headers,r+['']*(len(headers)-len(r)))) for r in rows[1:] if r and r[0]]


def plot_bar(outpath,labels,series,title,ylabel='Number of tests',legend=True):
    import numpy as np
    x=np.arange(len(labels))
    fig,ax=plt.subplots(figsize=(10.5,5.8),layout='constrained')
    width=.75/max(1,len(series))
    for i,(name,values) in enumerate(series):
        bars=ax.bar(x-.375+width*(i+.5),values,width,label=name)
        ax.bar_label(bars,padding=3,fontsize=9)
    ax.set_xticks(x,labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title,fontsize=14,weight='semibold',pad=14)
    ax.set_ylim(0,max([*sum((v for _,v in series),[]),1])*1.25)
    ax.grid(axis='y',alpha=.17)
    ax.set_axisbelow(True)
    if legend and len(series)>1:ax.legend(frameon=False)
    fig.savefig(outpath,dpi=220,bbox_inches='tight')
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workbook',type=Path,default=HERE/'metamorphic_testing_MR01_MR05_reproduced.xlsx')
    p.add_argument('--output-dir',type=Path,default=HERE/'comparison_figures')
    args=p.parse_args()
    with ZipFile(args.workbook) as book:
        experiments=read_sheet(book,'Master Results')
        cases=read_sheet(book,'Test Evidence')
    ids=[r['MR ID'] for r in experiments]
    outcomes=defaultdict(Counter)
    for row in cases:
        mrid=row['MR ID']
        if mrid not in ids:raise ValueError(f'Unrecognized experiment ID: {mrid}')
        outcomes[mrid][f"buggy_{row['Buggy status'].lower()}"]+=1
        outcomes[mrid][f"fixed_{row['Fixed status'].lower()}"]+=1
    for r in experiments:
        mrid=r['MR ID']; exp=int(float(r['Total tests']))
        if sum(outcomes[mrid][f'buggy_{s}'] for s in ('pass','fail'))!=exp:
            raise ValueError(f'Count mismatch in {mrid}')
    args.output_dir.mkdir(parents=True,exist_ok=True)
    f=lambda idx:args.output_dir/f'Fig_11_5_{idx}.png'
    plot_bar(f('1_buggy_outcomes_by_MR'),ids,
             [('Failed (bug exposed)',[outcomes[x]['buggy_fail'] for x in ids]),
              ('Passed (controls/other)',[outcomes[x]['buggy_pass'] for x in ids])],
             'Figure 11.5.1  |  Historical buggy-revision test outcomes')
    plot_bar(f('2_buggy_vs_fixed'),['Buggy','Fixed'],
             [('Failed',[sum(outcomes[x][f'{v}_fail'] for x in ids) for v in ('buggy','fixed')]),
              ('Passed',[sum(outcomes[x][f'{v}_pass'] for x in ids) for v in ('buggy','fixed')])],
             'Figure 11.5.2  |  Buggy versus fixed test results')
    byfw=defaultdict(list)
    for r in experiments:byfw[r['Framework']].append(r['MR ID'])
    fw=list(byfw)
    plot_bar(f('3_framework_test_counts'),fw,
             [('Tests',[sum(outcomes[m]['buggy_fail']+outcomes[m]['buggy_pass'] for m in byfw[name]) for name in fw]),
              ('Buggy failures',[sum(outcomes[m]['buggy_fail'] for m in byfw[name]) for name in fw])],
             'Figure 11.5.3  |  Tests by framework')
    for n,key,caption in [
        ('4_root_causes','Root cause R1–R9','Figure 11.5.4  |  Primary root causes (selected PRs)'),
        ('5_symptoms_provisional','Symptom S1–S6','Figure 11.5.5  |  Primary symptoms (MR-05 provisional)'),
        ('6_components','Component','Figure 11.5.6  |  Structural components (selected PRs)')]:
        counts=Counter((r[key].split(' – ',1)[0] if ' – ' in r[key] else r[key].split(' ',1)[0]) for r in experiments)
        keys=sorted(counts)
        plot_bar(f(n),keys,[('Historical PRs',[counts[k] for k in keys])],caption,
                 ylabel='Number of historical pull requests',legend=False)
    print(f'Created 6 figures from {len(experiments)} experiments and {len(cases)} tests: {args.output_dir}')

if __name__=='__main__':main()
