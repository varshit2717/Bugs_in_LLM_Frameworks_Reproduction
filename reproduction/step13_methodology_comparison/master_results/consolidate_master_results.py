"""Regenerate the master workbook from recorded CSV evidence (not live tests)."""
import csv
from pathlib import Path
from collections import Counter
import xlsxwriter

BASE = Path(__file__).resolve().parent
FIELDS = ['Tests', 'Buggy failures', 'Buggy passes', 'Fixed passes', 'Fixed failures']

def read_csv(name):
    with (BASE / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def load_experiments():
    rows = read_csv('master_experiments.csv')
    if not rows or len({r['Experiment'] for r in rows}) != len(rows):
        raise ValueError('Missing or duplicate experiment IDs')
    for r in rows:
        for k in FIELDS:
            r[k] = int(r[k])
        if min(r[k] for k in FIELDS) < 0 or r['Tests'] != r['Buggy failures'] + r['Buggy passes'] or r['Tests'] != r['Fixed passes'] + r['Fixed failures']:
            raise ValueError(f"Inconsistent counts: {r['Experiment']}")
        if r['Phase'] not in ('MR', 'EV'):
            raise ValueError('Unknown phase')
    return rows

def main():
    rows = load_experiments()
    evidence = read_csv('ev_test_evidence.csv')
    taxonomy = read_csv('ev_taxonomy_source.csv')
    ev = {r['Experiment']: r for r in rows if r['Phase'] == 'EV'}
    if len({(r['EV ID'], r['Test']) for r in evidence}) != len(evidence):
        raise ValueError('Duplicate EV test identifiers')
    if set(r['EV ID'] for r in evidence) != set(ev):
        raise ValueError('EV evidence IDs mismatch')
    for eid, r in ev.items():
        tests = [t for t in evidence if t['EV ID'] == eid]
        b, f = Counter(t['Buggy'] for t in tests), Counter(t['Fixed'] for t in tests)
        if [len(tests), b['FAIL'], b['PASS'], f['PASS'], f['FAIL']] != [r[k] for k in FIELDS]:
            raise ValueError(f'Evidence mismatch: {eid}')
    with xlsxwriter.Workbook(str(BASE / 'master_research_results.xlsx')) as wb:
        header = wb.add_format({'bold': True, 'bg_color': '#17365D', 'font_color': 'white', 'text_wrap': True, 'valign': 'vcenter'})
        body = wb.add_format({'text_wrap': True, 'valign': 'top'})
        pct = wb.add_format({'num_format': '0.00%'})
        summary = wb.add_worksheet('Summary')
        summary.write_row(0, 0, ['Phase','Defects'] + FIELDS + ['Fault-revealing fraction'], header)
        summary.set_column(0, 7, 20); summary.set_row(0, 32); summary.freeze_panes(1, 0)
        n = len(rows) + 1
        for i, phase in enumerate(('MR','EV'), 1):
            subset = [r for r in rows if r['Phase'] == phase]
            summary.write(i, 0, phase)
            summary.write_formula(i, 1, f'=COUNTIF(Experiments!$B$2:$B${n},A{i+1})', None, len(subset))
            for j, field in enumerate(FIELDS, 2):
                col = chr(ord('E') + j - 2)
                summary.write_formula(i,j,f'=SUMIF(Experiments!$B$2:$B${n},A{i+1},Experiments!${col}$2:${col}${n})',None,sum(r[field] for r in subset))
            summary.write_formula(i,7,f'=IFERROR(D{i+1}/C{i+1},0)',pct,sum(r['Buggy failures'] for r in subset)/max(1,sum(r['Tests'] for r in subset)))
        summary.write(3,0,'Combined')
        for j,val in enumerate([len(rows)]+[sum(r[k] for r in rows) for k in FIELDS],1):
            col=chr(65+j); summary.write_formula(3,j,f'=SUM({col}2:{col}3)',None,val)
        summary.write_formula(3,7,'=IFERROR(D4/C4,0)',pct,sum(r['Buggy failures'] for r in rows)/max(1,sum(r['Tests'] for r in rows)))
        def sheet(name, data):
            ws=wb.add_worksheet(name); keys=list(data[0]); ws.write_row(0,0,keys,header); ws.set_row(0,32)
            for j,k in enumerate(keys):
                ws.set_column(j,j,min(55,max(15,len(k)+2,max(len(str(r[k])) for r in data))))
            for i,r in enumerate(data,1):
                ws.write_row(i,0,[r[k] for k in keys],body); ws.set_row(i,65)
            ws.freeze_panes(1,1); ws.autofilter(0,0,len(data),len(keys)-1)
        sheet('Experiments',rows); sheet('EV test evidence',evidence); sheet('EV taxonomy source',taxonomy)
        sheet('Audit notes',[{'Item':'MR evidence','Note':'MR aggregate counts are recorded summaries; original 21 test-level records are not included.'},{'Item':'EV evidence','Note':f'{len(evidence)} individual EV records validated against experiment summaries.'},{'Item':'Revision metadata','Note':'Pending or unverified fields are preserved in the source CSV; verify locally.'},{'Item':'Interpretation','Note':'Selected retrospective defects; no population detection rate or fair baseline comparison.'},{'Item':'Execution','Note':'Regenerates recorded analysis only; does not rerun historical tests.'}])
    print(f"Created workbook: {len(rows)} defects, {sum(r['Tests'] for r in rows)} tests, {sum(r['Buggy failures'] for r in rows)} buggy failures, {sum(r['Fixed passes'] for r in rows)} fixed passes.")

if __name__ == '__main__':
    main()
