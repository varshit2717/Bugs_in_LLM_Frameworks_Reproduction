from pathlib import Path
import re
import pandas as pd

# Parent directory of the analysis folder
BASE = Path(__file__).resolve().parent.parent

# Input datasets
ORIGINAL = BASE / "data" / "previous_205_analysis_data.csv"
VALIDATION = BASE / "data" / "final_analysis_data.csv"

# Comparison output directory
OUT = BASE / "results" / "comparison"
OUT.mkdir(parents=True, exist_ok=True)

PAPER = {
 'Root_Cause': dict(zip([f'R{i}' for i in range(1,10)],[254,56,41,160,390,36,48,31,10])),
 'Symptom': dict(zip([f'S{i}' for i in range(1,7)],[326,315,169,29,103,84])),
 'Component': {'DP':408,'CS':247,'AC':100,'FM':271},
}
LABELS = {
 'Root_Cause':{'R1':'API Misuse','R2':'Incompatibility','R3':'Assignment Issue','R4':'Parameter/Argument Issue','R5':'Code Logic Issue','R6':'Import Error','R7':'Typo','R8':'Incorrect Exception Handling','R9':'Incorrect Numerical Computation'},
 'Symptom':{'S1':'Crash','S2':'Incorrect Functionality','S3':'Unexpected Output','S4':'Hang','S5':'External Connection Failure','S6':'Unidentified'},
 'Component':{'DP':'Data Preprocessing','CS':'Core Schema','AC':'Agent Construction','FM':'Featured Module'}
}

def clean(series,kind):
    pat={'Root_Cause':r'^(R[1-9])\b','Symptom':r'^(S[1-6])\b','Component':r'^(DP|CS|AC|FM)\b'}[kind]
    return series.astype('string').str.strip().str.extract(pat,expand=False)

def get_series(df,kind):
    candidates=[kind,'Final_'+kind]
    column=next((x for x in candidates if x in df.columns),None)
    if column is None: raise ValueError(f'Missing {kind}; found: {df.columns.tolist()}')
    a=clean(df[column],kind)
    invalid=a.isna()
    if invalid.any(): raise ValueError(f'{invalid.sum()} invalid {kind} labels in {column}')
    return a

def main():
    if not ORIGINAL.exists() or not VALIDATION.exists():
        raise FileNotFoundError('Place previous_205_analysis_data.csv and final_analysis_data.csv inside the data/ directory.')
    orig=pd.read_csv(ORIGINAL)
    valid=pd.read_csv(VALIDATION)
    print(f'Original reproduction: {len(orig)} rows; new validation: {len(valid)} rows')
    if len(orig)!=205 or len(valid)!=64:
        print('WARNING: expected 205 and 64 rows respectively. Check that input files have not changed.')
    records=[]
    for dimension,codes in LABELS.items():
        orig_counts=get_series(orig,dimension).value_counts().to_dict()
        val_counts=get_series(valid,dimension).value_counts().to_dict()
        paper_counts=PAPER[dimension]
        assert sum(paper_counts.values())==1026
        for code,label in codes.items():
            row={'Dimension':dimension,'Code':code,'Category':label}
            for prefix,counts,n in [('Paper',paper_counts,1026),('Reproduction',orig_counts,len(orig)),('Validation',val_counts,len(valid))]:
                count=int(counts.get(code,0))
                row[f'{prefix}_Count']=count
                row[f'{prefix}_Pct']=round(100*count/n,2)
            row['Validation_minus_Paper_pp']=round(row['Validation_Pct']-row['Paper_Pct'],2)
            row['Validation_minus_Reproduction_pp']=round(row['Validation_Pct']-row['Reproduction_Pct'],2)
            records.append(row)
    result=pd.DataFrame(records)
    path=OUT/'comparison_all_categories.csv'
    result.to_csv(path,index=False)
    for dim in LABELS:
        subset=result[result.Dimension==dim]
        subset.to_csv(OUT/f'comparison_{dim.lower()}.csv',index=False)
    print('Created:',path)
    for code in ['R5','S2','AC']:
        a=result[result.Code==code].iloc[0]
        print(f'{code}: Paper={a.Paper_Pct:.1f}%, 205={a.Reproduction_Pct:.1f}%, 64={a.Validation_Pct:.1f}%')

if __name__=='__main__':
    main()
