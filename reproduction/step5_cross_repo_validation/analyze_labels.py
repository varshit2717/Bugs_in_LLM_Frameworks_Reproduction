"""Blind-review agreement, adjudication and original-schema comparison. Stdlib only.

python analyze_labels.py check
python analyze_labels.py finalize
python analyze_labels.py finalize --baseline "../step3/analysis_data.csv"
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
TAXONOMY = BASE / 'taxonomy.csv'
STATUS = {'Include', 'Exclude', 'Unsure'}
REVIEW_FIELDS = ['Bug_Status', 'Root_Cause', 'Symptom', 'Component', 'Evidence_Notes']
FINAL_FIELDS = ['Final_Bug_Status', 'Final_Root_Cause', 'Final_Symptom', 'Final_Component', 'Final_Notes']


def csv_rows(path: Path) -> list[dict]:
    if not path.exists():
        raise ValueError(f'Missing {path}; run collect_prs.py or supply completed label files.')
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save_csv(path: Path, fields: list[str], rows: list[dict]):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def codes():
    rows = csv_rows(TAXONOMY)
    by_dim = collections.defaultdict(list)
    for r in rows:
        by_dim[r['Dimension']].append(r['Label'])
    return {
        'Root_Cause': by_dim['Root Cause'],
        'Symptom': by_dim['Symptom'],
        'Component': by_dim['Component']
    }


def unique_by_id(rows: list[dict], source: str):
    ans = {}
    for x in rows:
        key = x.get('Blind_ID', '').strip()
        if not key or key in ans:
            raise ValueError(f'{source}: duplicate or empty Blind_ID {key}')
        ans[key] = x
    return ans


def validate_reviewer(name, rev, manifest, taxonomy):
    if set(rev) != set(manifest):
        raise ValueError(f'{name}: Blind_IDs do not match sampled manifest exactly')
    for k, x in rev.items():
        official = manifest[k]
        if x.get('PR_URL') != official.get('Page_URL') or x.get('PR_Title') != official.get('Title'):
            raise ValueError(f'{name}: PR metadata was modified for {k}; copy labels to an untouched original packet')
        status = x.get('Bug_Status', '').strip()
        if status not in STATUS - {'Unsure'}:
            raise ValueError(f'{name}: {k} must be Include/Exclude before agreement (found {status!r})')
        if status == 'Include':
            for f in ('Root_Cause', 'Symptom', 'Component'):
                if x.get(f, '').strip() not in taxonomy[f]:
                    raise ValueError(f'{name}: {k} has invalid/missing {f}: {x.get(f)!r}')
        if not x.get('Evidence_Notes', '').strip():
            raise ValueError(f'{name}: {k} needs an evidence note including a link/path and rationale')


def kappa(a, b):
    if not a:
        return None, None, 0
    n = len(a)
    labels = set(a) | set(b)
    pa = collections.Counter(a)
    pb = collections.Counter(b)
    po = sum(i == j for i, j in zip(a, b)) / n
    pe = sum(pa[z] * pb[z] for z in labels) / (n * n)
    if abs(pe - 1) < 1e-12:
        value = 1.0 if abs(po - 1) < 1e-12 else None
    else:
        value = (po - pe) / (1 - pe)
    return (round(value, 5) if value is not None else None), round(po, 5), n


def agreement(manifest, a1, a2):
    dims = ['Bug_Status', 'Root_Cause', 'Symptom', 'Component']
    ans = {}
    for f in dims:
        ids = list(manifest)
        if f != 'Bug_Status':
            ids = [k for k in ids if a1[k]['Bug_Status'].strip() == 'Include' and a2[k]['Bug_Status'].strip() == 'Include']
        av = [a1[k][f].strip() for k in ids]
        bv = [a2[k][f].strip() for k in ids]
        k, agreement_ratio, n = kappa(av, bv)
        ans[f] = {'n': n, 'observed_agreement': agreement_ratio, 'cohens_kappa': k}
    return ans


def disagreement_rows(manifest, a1, a2):
    rows = []
    for key, m in manifest.items():
        a, b = a1[key], a2[key]
        out = {
            'Blind_ID': key, 'Framework': m['Framework'], 'PR_Number': m['PR_Number'],
            'PR_URL': m['Page_URL'], 'PR_Title': m['Title'],
        }
        for field in REVIEW_FIELDS:
            out['A1_' + field] = a.get(field, '').strip()
            out['A2_' + field] = b.get(field, '').strip()
        same = all(a.get(x, '').strip() == b.get(x, '').strip() for x in REVIEW_FIELDS[:4])
        out['Has_Category_Disagreement'] = 'No' if same else 'Yes'
        for index, field in enumerate(REVIEW_FIELDS[:4]):
            out[FINAL_FIELDS[index]] = a.get(field, '').strip() if a.get(field, '').strip() == b.get(field, '').strip() else ''
        if a['Bug_Status'] == b['Bug_Status'] == 'Exclude':
            for f in FINAL_FIELDS[1:4]:
                out[f] = ''
        out['Final_Notes'] = ''
        rows.append(out)
    return rows


def load_and_validate():
    manifest = unique_by_id(csv_rows(DATA / 'sample_manifest.csv'), 'manifest')
    a1 = unique_by_id(csv_rows(DATA / 'A1_assignments.csv'), 'A1')
    a2 = unique_by_id(csv_rows(DATA / 'A2_assignments.csv'), 'A2')
    tax = codes()
    validate_reviewer('A1', a1, manifest, tax)
    validate_reviewer('A2', a2, manifest, tax)
    return manifest, a1, a2, tax


def check():
    manifest, a1, a2, _ = load_and_validate()
    out = DATA / 'adjudication.csv'
    if out.exists():
        raise ValueError('adjudication.csv already exists. Preserve completed review; do not overwrite it.')
    rows = disagreement_rows(manifest, a1, a2)
    save_csv(out, list(rows[0]), rows)
    a = agreement(manifest, a1, a2)
    report = {'review_n': len(manifest), 'agreements': a,
              'disagreement_n': sum(x['Has_Category_Disagreement']=='Yes' for x in rows),
              'a1_sha256': sha(DATA / 'A1_assignments.csv'),
              'a2_sha256': sha(DATA / 'A2_assignments.csv'),
              'manifest_sha256': sha(DATA / 'sample_manifest.csv')}
    (DATA / 'reliability.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    print('Review disagreements in data/adjudication.csv. Fill final labels and Final_Notes. Do not modify A1/A2 files.')


def stats(analysis, taxonomy):
    distributions = []
    matrices = []
    frameworks = sorted({r['Framework'] for r in analysis})
    for fw in frameworks + ['ALL']:
        rows = [r for r in analysis if fw == 'ALL' or fw == r['Framework']]
        n = len(rows)
        for f in ('Root_Cause', 'Symptom', 'Component'):
            count = collections.Counter(r[f] for r in rows)
            for label in taxonomy[f]:
                distributions.append({'Framework': fw, 'Dimension': f, 'Category': label,
                                      'Count': count[label], 'Denominator': n,
                                      'Percentage': round(count[label]*100/n, 2) if n else None})
        count = collections.Counter((r['Root_Cause'],r['Symptom']) for r in rows)
        for root in taxonomy['Root_Cause']:
            for symptom in taxonomy['Symptom']:
                matrices.append({'Framework': fw, 'Root_Cause': root, 'Symptom': symptom,
                                 'Count': count[(root,symptom)]})
    save_csv(DATA / 'category_distributions.csv', list(distributions[0]), distributions)
    save_csv(DATA / 'cause_symptom_matrix.csv', list(matrices[0]), matrices)
    return distributions


def baseline_comparison(analysis, taxonomy, baseline):
    base = csv_rows(baseline)
    fws = sorted({x['Framework'] for x in analysis})
    comparisons=[]
    for fw in fws + ['ALL']:
        observed = [r for r in analysis if fw == 'ALL' or r['Framework'] == fw]
        for field in ('Root_Cause', 'Symptom', 'Component'):
            for cat in taxonomy[field]:
                here = sum(r[field] == cat for r in observed)
                old = sum(r.get(field,'').strip() == cat for r in base)
                p_here = here / len(observed) * 100 if observed else 0
                p_old = old / len(base) * 100 if base else 0
                delta = p_here - p_old
                comparisons.append({'Validation_Framework': fw, 'Dimension': field, 'Category': cat,
                                    'Validation_N': len(observed), 'Validation_Count': here,
                                    'Validation_Pct': round(p_here,2), 'Baseline_N':len(base),
                                    'Baseline_Count':old, 'Baseline_Pct':round(p_old,2),
                                    'Difference_Points':round(delta,2),
                                    'Difference_At_Least_10pp': 'Yes' if abs(delta)>=10 else 'No'})
    save_csv(DATA / 'baseline_comparison.csv', list(comparisons[0]), comparisons)
    return len(base)


def finalize(baseline):
    manifest, a1, a2, taxonomy = load_and_validate()
    cons = unique_by_id(csv_rows(DATA / 'adjudication.csv'),'adjudication')
    if set(cons)!=set(manifest):
        raise ValueError('Adjudication file does not match the manifest')
    if (DATA/'analysis_data.csv').exists():
        raise ValueError('analysis_data.csv already exists. Preserve completed output and archive a new version if changes are needed.')
    analysis=[]
    excluded=[]
    for key,m in manifest.items():
        row = cons[key]
        status = row.get('Final_Bug_Status','').strip()
        if status not in {'Include','Exclude'}:
            raise ValueError(f'Adjudication {key}: Final_Bug_Status requires Include or Exclude')
        for idx,field in enumerate(['Root_Cause','Symptom','Component'],start=1):
            val = row.get(FINAL_FIELDS[idx],'').strip()
            if status=='Include' and val not in taxonomy[field]:
                raise ValueError(f'Adjudication {key}: missing/invalid Final_{field}')
        notes = row.get('Final_Notes','').strip()
        if row['Has_Category_Disagreement']=='Yes' and not notes:
            raise ValueError(f'Adjudication {key}: disagreement requires Final_Notes describing resolution')
        if status=='Exclude':
            excluded.append({'Framework':m['Framework'],'PR_Number':m['PR_Number'],
                             'Page_URL':m['Page_URL'],'Reason':notes or a1[key]['Evidence_Notes']})
            continue
        analysis.append({'Round':m['Round'],'Framework':m['Framework'], 'ID':m['PR_Number'],
                         'Title':m['Title'],'Page_URL':m['Page_URL'],
                         'Root_Cause':row['Final_Root_Cause'].strip(),
                         'Symptom':row['Final_Symptom'].strip(),
                         'Component':row['Final_Component'].strip(),
                         'Notes':notes or a1[key]['Evidence_Notes']})
    fields = ['Round','Framework','ID','Title','Page_URL','Root_Cause','Symptom','Component','Notes']
    save_csv(DATA/'analysis_data.csv', fields, analysis)
    save_csv(DATA/'excluded_prs.csv',['Framework','PR_Number','Page_URL','Reason'], excluded)
    if analysis:
        stats(analysis, taxonomy)
    base_n = baseline_comparison(analysis, taxonomy, baseline) if baseline and analysis else None
    counts=collections.Counter(r['Framework'] for r in analysis)
    selected=collections.Counter(x['Framework'] for x in manifest.values())
    receipt={'selected_n':len(manifest),'included_n':len(analysis),'excluded_n':len(excluded),
             'selected_per_framework':dict(selected),'included_per_framework':dict(counts),
             'baseline_n':base_n, 'kappas':agreement(manifest,a1,a2),
             'manifest_sha256':sha(DATA/'sample_manifest.csv'),
             'a1_final_sha256':sha(DATA/'A1_assignments.csv'),
             'a2_final_sha256':sha(DATA/'A2_assignments.csv'),
             'adjudication_sha256':sha(DATA/'adjudication.csv')}
    (DATA/'final_validation_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['check','finalize'])
    p.add_argument('--baseline',type=Path,help='Path to step3/analysis_data.csv from 205-PR reproduction')
    args=p.parse_args()
    if args.baseline and not args.baseline.exists():
        p.error('Baseline CSV does not exist: '+str(args.baseline))
    try:
        if args.stage=='check': check()
        else: finalize(args.baseline)
    except ValueError as e:
        p.exit(1,'Validation error: '+str(e)+'\n')
