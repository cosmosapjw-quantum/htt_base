"""Export source-bound research figures from the completed R152 applications."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scripts.r152.stage import DOC,sha,write_json


def main():
    base=DOC/'C7_APPLICATIONS';out=DOC/'FIGURES'
    if out.exists():raise FileExistsError('figure output must be fresh')
    ppath=base/'P1/P1_LAW_APPLICATION.json';fpath=base/'FIRAS/FIRAS_IDENTIFIABILITY.json'
    p=json.loads(ppath.read_text());f=json.loads(fpath.read_text())
    fig,axes=plt.subplots(2,2,figsize=(11.8,8.3),constrained_layout=True)
    colors={'pair':'#BCD5EC','triple':'#71B39D','observed':'#152E49','section':'#C25B24'}
    thresholds=np.array([r['threshold'] for r in p['rows']])
    for ax,event,title in zip(axes[0],['all_four','at_least_two'],['All four depths exceed t','At least two depths exceed t']):
        q=[r['queries'][event] for r in p['rows']]
        ax.fill_between(thresholds,[r['pairwise_region']['lower'] for r in q],
                        [r['pairwise_region']['upper'] for r in q],color=colors['pair'],label='Adjacent pairs: feasible range')
        ax.fill_between(thresholds,[r['triple_region']['lower'] for r in q],
                        [r['triple_region']['upper'] for r in q],color=colors['triple'],alpha=.8,label='Adjacent triples: feasible range')
        ax.plot(thresholds,[r['observed'] for r in q],'o-',color=colors['observed'],ms=4,label='Stored joint law')
        ax.plot(thresholds,[r['first_order_section'] for r in q],'x--',color=colors['section'],label='First-order section')
        ax.set(title=title,xlabel='Strict apparent-q threshold t',ylabel='Finite working-law probability',ylim=(-.025,1.025))
        ax.grid(alpha=.2)
    axes[0,0].legend(loc='upper right',fontsize=8)
    information=p['joint_threshold_bins']['information']
    ax=axes[1,0]
    values=[information[str(i)]['KL_nats'] for i in (1,2,3)]
    bars=ax.bar(['Order 1','Order 2','Order 3'],values,color=['#356D9E','#71B39D','#BBBBBB'],width=.6)
    for rect,value in zip(bars,values):ax.text(rect.get_x()+rect.get_width()/2,value+.001,f'{value:.5f}',ha='center',fontsize=9)
    maximum=max(r['information']['1']['KL_nats'] for r in p['rows'])
    ax.axhline(maximum,color='#C25B24',ls='--',label=f'Max single-threshold order-1 KL: {maximum:.6f}')
    ax.set(title='Memory retained by the joint threshold bins',ylabel='D(stored law || Markov section), nat',ylim=(0,.058))
    ax.text(.98,.95,'135 observed states / 560 Cartesian states',transform=ax.transAxes,ha='right',va='top',fontsize=8)
    ax.legend(loc='upper right',bbox_to_anchor=(1,.87),fontsize=8);ax.grid(axis='y',alpha=.2)
    ax=axes[1,1];records={}
    for row in f['results']:records.setdefault(row['job_id'],{})[row['covariance_model']]=row['retained_norm_fraction']
    pairs=np.array([[r['diagonal_working_metric'],r['fixsen1996_frequency_correlation']] for r in records.values()])
    if np.any(pairs<=0):raise ValueError('log plot needs explicit handling of an exact zero retained norm')
    ax.scatter(pairs[:,0],pairs[:,1],s=28,color='#356D9E',alpha=.75)
    lower=float(pairs.min())/2;upper=float(pairs.max())*2
    ax.plot([lower,upper],[lower,upper],ls='--',color='#888888',lw=1)
    ax.set(xscale='log',yscale='log',xlim=(lower,upper),ylim=(lower,upper),
           title='Nuisance-orthogonal template norm fraction',xlabel='Diagonal FIRAS metric',ylabel='Published correlated FIRAS metric')
    ax.text(.04,.96,'33 fixed source templates\nNumerical aliases retain no amplitude estimate',transform=ax.transAxes,va='top',fontsize=8)
    ax.grid(alpha=.2)
    fig.suptitle('R152: common-law information and observation geometry',fontsize=15)
    out.mkdir(parents=True)
    fig.savefig(out/'COMMON_LAW_AND_FIRAS.png',dpi=180)
    fig.savefig(out/'COMMON_LAW_AND_FIRAS.pdf')
    plt.close(fig)
    write_json(out/'FIGURE_PROVENANCE.json',{'source_files':[{'path':str(x.relative_to(DOC)),'sha256':sha(x)} for x in (ppath,fpath)],
        'script_sha256':sha(__file__),'scope':'finite apparent working law and fixed template geometry; no physical posterior or continuum claim',
        'matplotlib':matplotlib.__version__,'files':[{'name':x.name,'sha256':sha(x)} for x in sorted(out.glob('*')) if x.is_file()]})
    print('Exported PNG/PDF with actual application provenance')


if __name__=='__main__':main()
