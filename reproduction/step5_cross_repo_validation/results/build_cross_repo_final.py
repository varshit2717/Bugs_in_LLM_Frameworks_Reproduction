import csv, collections, hashlib, json
from pathlib import Path
from sklearn.metrics import cohen_kappa_score
P=Path('/mnt/data')
def read(fn):
 with (P/fn).open(encoding='utf-8-sig', newline='') as f:return {r['Blind_ID']:r for r in csv.DictReader(f)}
a=read('A1_assignments_labeled(1).csv');b=read('A2_assignments_independent_labeled(1).csv');resolved=read('cross_repo_disagreement_review(2).csv')
assert set(a)==set(b) and len(a)==100 and len(resolved)==26
for k in a: assert a[k]['PR_URL']==b[k]['PR_URL']
def short(x):return x.strip().split(' ')[0] if x.strip() else ''
keys=['Bug_Status','Root_Cause','Symptom','Component']
# independently compute discrepancies
mismatch={k for k in a if any((short(a[k][f]) if f!='Bug_Status' else a[k][f]) != (short(b[k][f]) if f!='Bug_Status' else b[k][f]) for f in keys)}
assert mismatch==set(resolved),(len(mismatch),len(resolved),mismatch^set(resolved))
headers=['Blind_ID','Framework','Round','PR_Title','PR_URL','A1_Bug_Status','A2_Bug_Status','Final_Bug_Status','Final_Root_Cause','Final_Symptom','Final_Component','Final_Evidence','Resolution_Rationale','Decision_Source','Review_Confidence','Linked_Issue_URL']
rows=[]
for k in sorted(a):
 x=a[k];y=b[k]; z=resolved.get(k)
 fw='AutoGen' if '/microsoft/autogen/' in x['PR_URL'] else 'CrewAI'
 if z:
  state=z['Final_Bug_Status'].strip();root=short(z['Final_Root_Cause']);sym=short(z['Final_Symptom']);comp=short(z['Final_Component']);evidence=z['Final_Evidence'].strip();reason=z['Resolution_Rationale'].strip();src='Resolved A1/A2 disagreement';conf=z.get('Review_Confidence','');linked=z.get('Linked_Issue_URL','')
 else:
  state=x['Bug_Status'].strip();root=short(x['Root_Cause']);sym=short(x['Symptom']);comp=short(x['Component']);evidence=x['Evidence_Notes'].strip();reason='A1 and A2 agreed; carried forward A1 classification without additional adjudication';src='A1/A2 agreement';conf='Not independently re-reviewed';linked=''
 if state!='Include':root=sym=comp=''
 else:
  assert root in [f'R{i}' for i in range(1,10)] and sym in [f'S{i}' for i in range(1,7)] and comp in ['AC','CS','DP','FM'],(k,root,sym,comp)
 assert state in {'Include','Exclude','Unsure'}
 rows.append(dict(zip(headers,[k,fw,x['Round'],x['PR_Title'],x['PR_URL'],x['Bug_Status'],y['Bug_Status'],state,root,sym,comp,evidence,reason,src,conf,linked])))
def write(fn,data,cols):
 with (P/fn).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(data)
write('final_validated_dataset.csv',rows,headers)
analysis=[r for r in rows if r['Final_Bug_Status']=='Include']
write('final_analysis_data.csv',analysis,headers)
C=collections.Counter((r['Framework'],r['Final_Bug_Status']) for r in rows)
counts=collections.Counter(r['Final_Bug_Status'] for r in rows)
original_status=[a[k]['Bug_Status'] for k in sorted(a)]; second_status=[b[k]['Bug_Status'] for k in sorted(b)]
agreement=[]
for dim in keys:
 eligible=[k for k in sorted(a) if dim=='Bug_Status' or (a[k]['Bug_Status']=='Include' and b[k]['Bug_Status']=='Include')]
 left=[a[k][dim] if dim=='Bug_Status' else short(a[k][dim]) for k in eligible]
 right=[b[k][dim] if dim=='Bug_Status' else short(b[k][dim]) for k in eligible]
 agreement.append({'Dimension':dim,'Compared_PRs':len(eligible),'Agreements':sum(u==v for u,v in zip(left,right)),'Exact_Agreement_Percent':round(100*sum(u==v for u,v in zip(left,right))/len(eligible),2),'Cohens_Kappa':round(cohen_kappa_score(left,right),4)})
write('test_retest_agreement.csv',agreement,['Dimension','Compared_PRs','Agreements','Exact_Agreement_Percent','Cohens_Kappa'])
# tables
summ=[]
for fw in ['AutoGen','CrewAI']:
 for status in ['Include','Exclude','Unsure']:
  summ.append({'Framework':fw,'Final_Status':status,'PR_Count':C[fw,status]})
write('final_status_summary.csv',summ,['Framework','Final_Status','PR_Count'])
for cat,name in [('Final_Root_Cause','root_cause'),('Final_Symptom','symptom'),('Final_Component','component')]:
 cats=([f'R{i}' for i in range(1,10)] if name=='root_cause' else [f'S{i}' for i in range(1,7)] if name=='symptom' else ['DP','CS','AC','FM'])
 out=[]
 for fw in ['AutoGen','CrewAI']:
  sub=[r for r in analysis if r['Framework']==fw]
  cc=collections.Counter(r[cat] for r in sub)
  for code in cats:out.append({'Framework':fw,'Code':code,'Count':cc[code],'Within_Framework_Percent':round(100*cc[code]/len(sub),2) if sub else 0})
 write(f'final_{name}_distribution.csv',out,['Framework','Code','Count','Within_Framework_Percent'])
# cause-symptom matrix
pairs=collections.Counter((r['Final_Root_Cause'],r['Final_Symptom']) for r in analysis)
write('final_cause_symptom_counts.csv',[{'Root_Cause':f'R{i}','Symptom':f'S{j}','Count':pairs[f'R{i}',f'S{j}']} for i in range(1,10) for j in range(1,7)],['Root_Cause','Symptom','Count'])
rawhash={fn:hashlib.sha256((P/fn).read_bytes()).hexdigest() for fn in ['A1_assignments_labeled(1).csv','A2_assignments_independent_labeled(1).csv','cross_repo_disagreement_review(2).csv','final_validated_dataset.csv']}
(P/'cross_repo_merge_manifest.json').write_text(json.dumps({'sources_sha256':rawhash,'record_count':100,'disagreement_count':26,'final_status':dict(counts),'unresolved_ids':[r['Blind_ID'] for r in rows if r['Final_Bug_Status']=='Unsure'],'agreement':agreement,'caveats':['Single human annotator; test-retest not independent inter-rater reliability','Delay/blinding between passes not independently verified','74 agreement cases carried forward without external verification','V0063 previously exposed to suggested labels','Multi-bug PRs and PR-vs-bug unit differences may limit comparability']},indent=2),encoding='utf-8')
print('TOTAL',len(rows),'INCLUDED',len(analysis),'FINAL STATUS',counts,'BY FRAMEWORK',C,'UNRESOLVED',[r['Blind_ID'] for r in rows if r['Final_Bug_Status']=='Unsure']);print('AGREEMENT',agreement)
