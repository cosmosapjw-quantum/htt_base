"""Publication-style plots of already computed R150 aggregate numbers.

This module never launches a native run or projects the coarse mixture rays
into all-m maps. It requires matplotlib only when figures are generated.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def _sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def plot_results(report,output_dir):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=True)
    stems=('MATRIX_EB_CORRECTION','NUMERICAL_REFINEMENT','SOURCE_TAIL_RESPONSES')
    paths=[out/(name+ext) for name in stems for ext in ('.png','.pdf')]
    if any(p.exists() for p in paths):raise FileExistsError('figure output already exists')
    rows=report['job_summary'];by_id={r['id']:r for r in rows};generated=[]
    plt.rcParams.update({'font.size':10,'axes.titlesize':12,'axes.labelsize':10,
                         'figure.dpi':120,'savefig.dpi':220,'axes.spines.top':False,
                         'axes.spines.right':False,'pdf.fonttype':42})
    def save(fig,stem):
        fig.savefig(out/(stem+'.png'),bbox_inches='tight')
        fig.savefig(out/(stem+'.pdf'),bbox_inches='tight')
        generated.extend([out/(stem+'.png'),out/(stem+'.pdf')]);plt.close(fig)
    def base(r):
        return (r['geometry'] in ('VIh','VIIh') and r['z_observer']==0 and
                r['arm']=='actual' and r['tail']=='he30' and r['mixture_bins']==0 and r['tail_cells']==256)
    selected=sorted([r for r in rows if base(r) and r['steps']==2048 and r['harmonic_lmax']==12],key=lambda r:r['geometry'])
    if selected:
        fig,ax=plt.subplots(figsize=(6.4,4.0),layout='constrained')
        x=np.arange(len(selected));width=.32
        for shift,channel,color in ((-width/2,'E','#0072B2'),(width/2,'B','#D55E00')):
            vals=[None if r['matrix_minus_old_'+channel+'_relative'] is None else 100*r['matrix_minus_old_'+channel+'_relative'] for r in selected]
            finite=[k for k,v in enumerate(vals) if v is not None]
            bars=ax.bar(x[finite]+shift,[vals[k] for k in finite],width,label=channel,color=color)
            ax.bar_label(bars,fmt='%.3g',padding=3,fontsize=9)
        ax.set_yscale('log');ax.set_ylim(.005,35)
        ax.set_xticks(x,[r['geometry'] for r in selected]);ax.set_ylabel('RMS(matrix − bolometric) / RMS(bolometric) [%]')
        ax.set_title('Finite-amplitude polarization representation')
        ax.legend(frameon=False);ax.grid(axis='y',alpha=.22);ax.set_axisbelow(True)
        fig.supxlabel('Conditional z=0; actual REC + he30 tail; 2048 steps, l=12',fontsize=9)
        save(fig,'MATRIX_EB_CORRECTION')
    refinement=[r for r in rows if base(r)]
    if refinement:
        fig,axes=plt.subplots(1,2,figsize=(11.2,4.2),layout='constrained')
        for geo,color in (('VIh','#0072B2'),('VIIh','#D55E00')):
            for ell,marker in ((12,'o'),(16,'s')):
                group=sorted([r for r in refinement if r['geometry']==geo and r['harmonic_lmax']==ell],key=lambda r:r['steps'])
                if not group:continue
                label=f'{geo}, l={ell}';steps=[r['steps'] for r in group]
                axes[0].plot(steps,[r['gauss_max_abs'] for r in group],marker=marker,color=color,
                             linestyle='-' if ell==12 else '--',label=label)
                reference=next(r['y_log_mean'] for r in refinement if r['geometry']==geo and r['steps']==8192 and r['harmonic_lmax']==16)
                axes[1].plot(steps,[100*(r['y_log_mean']-reference)/abs(reference) for r in group],marker=marker,color=color,
                             linestyle='-' if ell==12 else '--',label=label)
        axes[0].set_ylabel('Maximum |Gauss residual|');axes[0].set_yscale('log')
        axes[1].set_ylabel('Mean $y_{log}$ offset from 8192 / l=16 [%]')
        for ax in axes:
            ax.set_xscale('log',base=2);ax.set_xticks([2048,4096,8192],['2048','4096','8192'])
            ax.set_xlabel('Native time steps');ax.grid(alpha=.2);ax.legend(frameon=False,fontsize=9)
        axes[0].set_title('Constraint resolution');axes[1].set_title('Spectral-moment resolution')
        fig.supxlabel('Conditional source held fixed; l changes also change the collision quadrature',fontsize=9)
        save(fig,'NUMERICAL_REFINEMENT')
    pairs=[]
    for p in report['comparisons']:
        if p.get('status')!='computed' or p['kind'] not in ('REC_source','REI_source','late_tail'):continue
        j=by_id.get(p['first'])
        if j and j['geometry'] in ('VIh','VIIh') and j['z_observer']==0 and j['steps']==2048 and j['harmonic_lmax']==12 and j['tail_cells']==256 and j['mixture_bins']==0:
            label={'REC_source':'REC','REI_source':'REI'}.get(p['kind'],j['tail']+' − he30')
            pairs.append((j['geometry'],label,p['matrix_alm_difference']['channel_rms']))
    if pairs:
        fig,axes=plt.subplots(1,2,figsize=(12.0,4.6),layout='constrained')
        for ax,geo in zip(axes,('VIh','VIIh')):
            group=[p for p in pairs if p[0]==geo];x=np.arange(len(group));width=.24
            for channel,color,offset in ((0,'#009E73',-width),(1,'#0072B2',0),(2,'#D55E00',width)):
                ax.bar(x+offset,[p[2][channel] for p in group],width,color=color,label=('T','E','B')[channel])
            positives=[v for p in group for v in p[2] if v>0]
            if positives:ax.set_yscale('log');ax.set_ylim(min(positives)/3,max(positives)*3)
            ax.set_xticks(x,[p[1] for p in group],rotation=20,ha='right')
            ax.set_title(geo);ax.set_ylabel('Signed all-m difference RMS, l=2…8')
            ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.legend(frameon=False)
        fig.supxlabel('Dimensionless matrix-bolometric responses; REC/REI interventions and conditional low-z tail alternatives',fontsize=9)
        save(fig,'SOURCE_TAIL_RESPONSES')
    return {p.name:{'sha256':_sha(p),'bytes':p.stat().st_size} for p in generated}


def main():
    p=argparse.ArgumentParser();p.add_argument('--aggregate',required=True,type=Path)
    p.add_argument('--output-dir',required=True,type=Path);a=p.parse_args()
    receipt=a.output_dir/'PLOT_RECEIPT.json'
    if receipt.exists():raise FileExistsError('plot receipt already exists')
    report=json.loads(a.aggregate.read_text());files=plot_results(report,a.output_dir)
    r={'schema':'htt.r150.scientific_plots.v1','aggregate_sha256':_sha(a.aggregate),'files':files,
       'scope':'plots of committed aggregate numbers; no native rerun; no coarse-mixture all-m projection'}
    with receipt.open('x') as f:f.write(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r))


if __name__=='__main__':main()
