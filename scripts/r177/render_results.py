"""Render conditional physical body thresholds and actual common-sky controls."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);a=ap.parse_args();p=a.package
    obs=json.loads((p/'FIVE_VIEW_RESULTS.json').read_text());ext=json.loads((p/'EXTERNAL_CONTROLS.json').read_text())
    fig,axs=plt.subplots(1,3,figsize=(15.4,4.5),constrained_layout=True)
    u=np.geomspace(.5,45,300);ax=axs[0]
    ax.loglog(u,15/u,label=r'Jet-set separation: $Q_\Delta=15/u$',color='#224d80')
    ax.loglog(u,30/u,label=r'Chosen jet on IX: $Q_\gamma=30/u$',color='#b34c3e')
    ax.loglog(u,12.5/u,':',label=r'Chosen jet: DEC range / $2\epsilon$',color='#576259')
    ax.axhline(1,color='0.4',ls='--',lw=1);ax.scatter([11/16,14,15,16],15/np.array([11/16,14,15,16]),s=25,zorder=4,color='#224d80')
    ax.set(xlabel=r'$u=\kappa\ell_0^2\epsilon$ (Gauss-adjusted $H$)',ylabel='Dimensionless compatibility ratios',title='A. Distinct material questions')
    ax.legend(fontsize=8,loc='upper right');ax.grid(alpha=.18)
    ax=axs[1];t=np.linspace(1,5,400);r=t**(-2/3);F=1-1/np.sqrt(1+r+r*r)
    ax.plot(t,F,color='#224d80');ax.scatter([1],[0],color='#224d80',s=28)
    ax.scatter([1],[1-1/np.sqrt(3)],facecolors='white',edgecolors='#224d80',s=40,zorder=4)
    t23=np.array([2.,3.]);r23=t23**(-2/3);f23=1-1/np.sqrt(1+r23+r23*r23)
    ax.plot(t23,f23,'o--',color='#b34c3e');ax.annotate(r'$G_F(2t_e,3t_e)=-0.06189$',(2.05,.13),fontsize=9)
    ax.annotate('Strict-event jump at emission',(1.1,.035),fontsize=8)
    ax.set(xlabel=r'Normal proper time $t/t_e$',ylabel='Warm solid-angle occupancy F',title='B. Kasner test photons',ylim=(-.02,.46));ax.grid(alpha=.18)
    ax=axs[2];L=[5,8,12];labels=[f'n64_L{k}_intersection' for k in L]
    ax.plot(L,[100*obs['map_configurations'][k]['fine']['disagree'] for k in labels],'o-',label='Original five products',color='#224d80')
    for amplitude,style,color in [(-1,'s--','#92733b'),(1,'^--','#b34c3e')]:
        vals=[]
        for k in labels:
            row=next(x for x in ext['joint_common_source_perturbations'][k] if x['amplitude']==amplitude)
            vals.append(100*row['events']['disagree'])
        ax.plot(L,vals,style,color=color,label=f'Shared VIIh fixture ({amplitude:+d})')
    ax.set(xlabel='Maximum multipole in masked fit',ylabel='Five-product sign disagreement (%)',title='C. One sky, shared model perturbation',xticks=L)
    ax.legend(fontsize=8);ax.grid(alpha=.18)
    fig.savefig(p/'R177_SUMMARY_FIGURE.png',dpi=180);fig.savefig(p/'R177_SUMMARY_FIGURE.pdf');plt.close(fig)
    print(p/'R177_SUMMARY_FIGURE.png')


if __name__=='__main__':main()
