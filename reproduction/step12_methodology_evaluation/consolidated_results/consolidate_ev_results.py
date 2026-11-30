"""Rebuild evaluation workbook from recorded evidence. Install xlsxwriter."""
import csv
from pathlib import Path
from collections import Counter
import xlsxwriter
ROOT=Path(__file__).resolve().parent

def read(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
    cases=read('evaluation_test_evidence.csv'); meta=read('evaluation_taxonomy.csv')
    ids=[r['EV ID'] for r in meta]
    assert len(ids)==len(set(ids)) and len({(r['EV ID'],r['Test']) for r in cases})==len(cases)
    assert all(r['EV ID'] in ids and r['Buggy'] in ('PASS','FAIL') and r['Fixed'] in ('PASS','FAIL') for r in cases)
    wb=xlsxwriter.Workbook(str(ROOT/'evaluation_results.xlsx'))
    hdr=wb.add_format({'bold':True,'bg_color':'#173B53','font_color':'white','text_wrap':True,'valign':'vcenter'})
    body=wb.add_format({'text_wrap':True,'valign':'top'}); pct=wb.add_format({'num_format':'0.0%'})
    summary=wb.add_worksheet('Summary'); summary.set_column('A:A',15);summary.set_column('B:B',25);summary.set_column('C:H',17);summary.set_row(0,32)
    summary.write_row(0,0,['EV ID','Framework','Tests','Buggy failures','Buggy passes','Fixed passes','Fail to pass','Fixed failures'],hdr)
    for name,rows in [('Test Evidence',cases),('Taxonomy',meta)]:
        sh=wb.add_worksheet(name); keys=list(rows[0]);sh.write_row(0,0,keys,hdr);sh.set_row(0,32);sh.freeze_panes(1,0)
        for j,k in enumerate(keys):sh.set_column(j,j,48 if k in ('Evidence','Limitations','PR URL','Buggy commit','Fixed commit','Test SHA256','Evidence source') else 24)
        for i,r in enumerate(rows,1):sh.write_row(i,0,[r[k] for k in keys],body);sh.set_row(i,58 if name=='Taxonomy' else 40)
        sh.autofilter(0,0,len(rows),len(keys)-1)
    n=len(cases)+1
    for i,m in enumerate(meta,1):
        a=[r for r in cases if r['EV ID']==m['EV ID']];assert a
        summary.write_row(i,0,[m['EV ID'],m['Framework']]);r=i+1
        base=f"'Test Evidence'!$A$2:$A${n},A{r}"
        for j,formula,val in [(2,f'=COUNTIF({base})',len(a)),(3,f'=COUNTIFS({base},\'Test Evidence\'!$D$2:$D${n},"FAIL")',sum(t['Buggy']=='FAIL' for t in a)),(4,f'=COUNTIFS({base},\'Test Evidence\'!$D$2:$D${n},"PASS")',sum(t['Buggy']=='PASS' for t in a)),(5,f'=COUNTIFS({base},\'Test Evidence\'!$E$2:$E${n},"PASS")',sum(t['Fixed']=='PASS' for t in a)),(6,f'=COUNTIFS({base},\'Test Evidence\'!$D$2:$D${n},"FAIL",\'Test Evidence\'!$E$2:$E${n},"PASS")',sum(t['Buggy']=='FAIL' and t['Fixed']=='PASS' for t in a)),(7,f'=COUNTIFS({base},\'Test Evidence\'!$E$2:$E${n},"FAIL")',sum(t['Fixed']=='FAIL' for t in a))]:summary.write_formula(i,j,formula,None,val)
    summary.write(len(meta)+1,0,'TOTAL',hdr)
    for j,key in enumerate('CDEFGH',2):summary.write_formula(len(meta)+1,j,f'=SUM({key}2:{key}{len(meta)+1})',None,sum([1,r['Buggy']=='FAIL',r['Buggy']=='PASS',r['Fixed']=='PASS',r['Buggy']=='FAIL' and r['Fixed']=='PASS',r['Fixed']=='FAIL'][j-2] for r in cases))
    summary.freeze_panes(1,0);wb.close();print(f'Created evaluation_results.xlsx: {len(ids)} experiments, {len(cases)} tests, {sum(r["Buggy"]=="FAIL" for r in cases)} buggy failures, {sum(r["Fixed"]=="PASS" for r in cases)} fixed passes.')
if __name__=='__main__':main()
