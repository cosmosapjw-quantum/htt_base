"""Conservative line inventory at the frozen baseline, not a semantic re-review."""
import subprocess,re,json
from collections import Counter
from scripts.r159.baseline import dump
BASE='ee194df4e84e27a8fd6327dcc386cd3fb2fd93e2'
root='docs/research_program/observational_publication_20261015/'
# Include every R54--R94 record, scripts and manuscripts, at the original commit.
paths=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines()
eligible=[p for p in paths if (re.match(re.escape(root)+r'R(5[4-9]|[6-8][0-9]|9[0-4])(?:_|/)',p) or re.match(r'scripts/r(5[4-9]|[6-8][0-9]|9[0-4])/',p) or p.startswith('docs/manuscript/') or re.match(r'(manuscript|manuscripts|paper|papers)/',p)) and p.lower().endswith(('.md','.tex','.json','.py','.csv','.rst','.txt','.yaml','.yml'))]
pattern=r'CF4|cf4|Cosmicflows.?4|35970|35,970|selected_source_observables|J/ApJ/944/94'
direct=re.compile(r'selected_source_observables|cf4_full[/"]|J/ApJ/944/94|35,970|35970',re.I)
records={}
for i in range(0,len(eligible),120):
    r=subprocess.run(['git','grep','-n','-I','-E',pattern,BASE,'--',*eligible[i:i+120]],capture_output=True,text=True)
    if r.returncode not in (0,1):raise RuntimeError(r.stderr)
    for line in r.stdout.splitlines():
        m=re.match(r'^[^:]+:(.*?):(\d+):(.*)$',line)
        if not m:continue
        p,lineno,s=m.groups()
        # Explicit old data/cohort binding means numerical re-evaluation is necessary;
        # narrative references alone cannot establish whether the statement changes.
        cls='값이 바뀜' if direct.search(s) and (re.search(r'35970|35,970',s) or re.search(r'load|source|path|input|\.npz|table[234]|catalog|cohort',s,re.I)) else '판단 불가'
        records.setdefault(p,[]).append({'line':int(lineno),'impact':cls,'excerpt':s[:240]})
out={'base':BASE,'searched_files':len(eligible),'matched_files':len(records),
     'counts':dict(Counter(x['impact'] for rows in records.values() for x in rows)),
     'classification_note':'값이 바뀜: explicit old input or cohort binding; downstream numeric rerun necessary, not a verified value replacement for each file. 판단 불가: textual match alone. No verified sign-only or unaffected classifications from grep. Binary figures and unmentioned transitive consumers not resolved.',
     'files':records}
dump('P7.json',out)
print({k:v for k,v in out.items() if k!='files'},flush=True)
