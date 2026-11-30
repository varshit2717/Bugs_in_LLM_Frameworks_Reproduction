#!/usr/bin/env python3
"""Rebuild consolidated MR01–MR05 workbook from CSV evidence.

Install: python -m pip install xlsxwriter matplotlib numpy
Run: python consolidate_mr_results.py
"""
from __future__ import annotations
import argparse
import csv
from collections import Counter
from pathlib import Path
import xlsxwriter

HERE = Path(__file__).resolve().parent
INPUTS = {
    'Master Results': 'mr_experiments.csv',
    'Test Evidence': 'mr_test_evidence.csv',
    'Paper Taxonomy': 'paper_taxonomy.csv',
    'Method & Notes': 'method_notes.csv',
    'Taxonomy Evidence': 'mr_taxonomy_evidence.csv',
    'Evidence & Limitations': 'evidence_limitations.csv',
}
NUMERIC_COLUMNS = {'PR #','Total tests','Buggy failed','Buggy passed','Fixed passed','Fixed failed',
                   'Failure-to-pass count','Buggy detection %','Fixed pass %'}

def load_csv(path):
    if not path.exists():
        raise FileNotFoundError(f'Missing input: {path}')
    with path.open(newline='', encoding='utf-8-sig') as f:
        rows = list(csv.reader(f))
    if not rows or not rows[0]:
        raise ValueError(f'Empty source file: {path}')
    headers = rows[0]
    result = [headers]
    for row in rows[1:]:
        row = (row + [''] * len(headers))[:len(headers)]
        values = []
        for name, val in zip(headers, row):
            if name in NUMERIC_COLUMNS and val.strip():
                values.append(float(val) if '%' in name else int(float(val)))
            else:
                values.append(val)
        result.append(values)
    return result

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data-dir', type=Path, default=HERE / 'input_data')
    ap.add_argument('--output', type=Path, default=HERE / 'metamorphic_testing_MR01_MR05_reproduced.xlsx')
    args = ap.parse_args()
    data = {name: load_csv(args.data_dir / file) for name, file in INPUTS.items()}
    exps, tests = data['Master Results'], data['Test Evidence']
    head = exps[0]
    get = lambda row, name: row[head.index(name)]
    ids = [get(row, 'MR ID') for row in exps[1:]]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate experiment IDs')
    by_id = Counter(t[0] for t in tests[1:])
    for row in exps[1:]:
        mrid = get(row, 'MR ID')
        relevant = [t for t in tests[1:] if t[0] == mrid]
        total = int(get(row, 'Total tests'))
        counts = {'Buggy failed': sum(t[3] == 'FAIL' for t in relevant),
                  'Buggy passed': sum(t[3] == 'PASS' for t in relevant),
                  'Fixed passed': sum(t[4] == 'PASS' for t in relevant),
                  'Fixed failed': sum(t[4] == 'FAIL' for t in relevant)}
        if by_id[mrid] != total or any(counts[k] != int(get(row, k)) for k in counts):
            raise ValueError(f'Experiment/test evidence disagreement for {mrid}: {counts}')
        if total != counts['Buggy failed'] + counts['Buggy passed'] or total != counts['Fixed passed'] + counts['Fixed failed']:
            raise ValueError(f'Invalid status count in {mrid}')
    if set(by_id) != set(ids):
        raise ValueError('Test evidence contains unknown experiment IDs')

    args.output.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(str(args.output))
    header = wb.add_format({'bold': True, 'font_color': '#FFFFFF', 'bg_color': '#153450',
                             'valign': 'vcenter', 'text_wrap': True})
    regular = wb.add_format({'valign': 'top'})
    pct = wb.add_format({'num_format': '0.0%', 'valign': 'top'})
    dashboard_header = wb.add_format({'bold': True, 'bg_color': '#E7EEF5'})

    for name, rows in data.items():
        sheet = wb.add_worksheet(name)
        sheet.freeze_panes(1, 0)
        sheet.set_row(0, 32)
        for j, name_col in enumerate(rows[0]):
            wide = any(k in name_col.lower() for k in ('source','evidence','observation','limitation','rationale','relation','note','interpretation','follow-up'))
            sheet.set_column(j, j, 38 if wide else 22)
            sheet.write(0, j, name_col, header)
        for i, row in enumerate(rows[1:], start=1):
            sheet.set_row(i, 25)
            for j, val in enumerate(row):
                if val != '':
                    sheet.write(i, j, val, regular)
        if name == 'Master Results':
            sheet.set_column('R:S', 18, pct)
            for idx in range(2, len(rows) + 1):
                row = rows[idx - 1]
                sheet.write_formula(idx - 1, 16, f'=MIN(I{idx},K{idx})', regular, min(int(get(row,'Buggy failed')),int(get(row,'Fixed passed'))))
                total = int(get(row,'Total tests'))
                sheet.write_formula(idx - 1, 17, f'=IFERROR(I{idx}/H{idx},0)', pct, int(get(row,'Buggy failed')) / total)
                sheet.write_formula(idx - 1, 18, f'=IFERROR(K{idx}/H{idx},0)', pct, int(get(row,'Fixed passed')) / total)

    fw_order = list(dict.fromkeys(get(r, 'Framework') for r in exps[1:]))
    dashboard = wb.add_worksheet('Dashboard')
    dashboard.set_column('A:A', 30)
    dashboard.set_column('B:B', 74)
    dashboard.merge_range('A1:D1', 'METAMORPHIC TESTING | CROSS-FRAMEWORK EVALUATION', header)
    dashboard.write_row('A3', ['Metric','Value'], dashboard_header)
    metrics = [('MR experiments', len(ids)), ('Frameworks represented', len(fw_order)),
               ('Total tests', sum(int(get(r,'Total tests')) for r in exps[1:])),
               ('Buggy failures', sum(int(get(r,'Buggy failed')) for r in exps[1:])),
               ('Fixed passes', sum(int(get(r,'Fixed passed')) for r in exps[1:])),
               ('Historical faults detected', sum(int(get(r,'Buggy failed'))>0 for r in exps[1:]))]
    formulas = [f"=COUNTA('Master Results'!A2:A{len(exps)})",
                f'=COUNTA(Comparison!A2:A{len(fw_order)+1})',
                f"=SUM('Master Results'!H2:H{len(exps)})",
                f"=SUM('Master Results'!I2:I{len(exps)})",
                f"=SUM('Master Results'!K2:K{len(exps)})",
                f'=COUNTIF(\'Master Results\'!I2:I{len(exps)},">0")']
    for i, ((label,value), formula) in enumerate(zip(metrics,formulas), start=3):
        dashboard.write(i, 0, label)
        dashboard.write_formula(i, 1, formula, None, value)
    dashboard.write_row('A11', ['Interpretation', 'Deliberately selected historical faults; not a population estimate'])
    dashboard.write_row('A12', ['MR-05 symptom', 'S3 provisional; exceptions in T2/T3 require taxonomy review'])

    comp = wb.add_worksheet('Comparison')
    comp.freeze_panes(1,0)
    comp.set_column('A:A', 30)
    comp.set_column('B:E', 23)
    comp.write_row(0, 0, ['Framework','Number of experiments','Total tests','Buggy failures','Fixed passes'], header)
    for i, framework in enumerate(fw_order, start=1):
        relevant = [r for r in exps[1:] if get(r,'Framework')==framework]
        comp.write(i, 0, framework)
        comp.write_formula(i,1,f'=COUNTIF(\'Master Results\'!B2:B{len(exps)},A{i+1})',None,len(relevant))
        for j, src, label in [(2,'H','Total tests'),(3,'I','Buggy failed'),(4,'K','Fixed passed')]:
            value = sum(int(get(r,label)) for r in relevant)
            comp.write_formula(i,j,f'=SUMIF(\'Master Results\'!B2:B{len(exps)},A{i+1},\'Master Results\'!{src}2:{src}{len(exps)})',None,value)
    wb.close()
    print(f'Created: {args.output}')
    print(f'Validated {len(ids)} experiments, {len(tests)-1} test cases; '
          f'{metrics[3][1]} buggy failures; {metrics[4][1]} fixed passes.')

if __name__ == '__main__':
    main()
