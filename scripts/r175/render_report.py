"""Render R175 figures from retained results, without observation access."""
from pathlib import Path
import argparse,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--results',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();p=args.results;out=args.output;out.mkdir(parents=True,exist_ok=True)
    load=lambda n:json.loads((p/n).read_text())
    maps=load('MAP_RESULTS.json');d=load('OPERATOR_DIAGNOSIS.json');r=load('JOINT_REFINEMENT.json')
    L=[5,8,12]
    native64=[maps[f'n64_L{k}_intersection']['all_references']['SMICA']['hidden_fraction'] for k in L]
    matched=[d['matched_footprint_results'][f'n128_L{k}_fixed_n64_footprint']['all_references']['SMICA']['hidden_fraction'] for k in L]
    native128=[(maps[f'n128_L{k}_intersection'] if k!=12 else d['additional_native_results']['n128_L12_intersection'])['all_references']['SMICA']['hidden_fraction'] for k in L]
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
    fig,axs=plt.subplots(1,2,figsize=(11.5,4.3),layout='constrained')
    ax=axs[0]
    for vals,label,sty in [(native64,'N64, native footprint (55.17%)','o-'),(matched,'N128, fixed N64 footprint (55.17%)','s--'),(native128,'N128, native footprint (62.61%)','^-')]:
        ax.plot(L,vals,sty,label=label,lw=1.7,ms=6)
    ax.set(xlabel='Maximum fitted multipole L',ylabel='Hidden fraction',xticks=L,ylim=(0,1),title='A. Separate pixel grid from mask support')
    ax.legend(loc='upper right',fontsize=8,frameon=False);ax.grid(alpha=.2)
    ax=axs[1];grid=np.array(d['masked_cross_grid']['hidden_fraction'])
    im=ax.imshow(grid,vmin=0,vmax=1,cmap='viridis',origin='upper')
    for i in range(3):
        for j in range(3):ax.text(j,i,f'{grid[i,j]:.3f}',ha='center',va='center',color='white' if grid[i,j]<.45 else 'black')
    ax.set(xticks=range(3),yticks=range(3),xticklabels=L,yticklabels=L,xlabel='Octupole ensemble fitted L',ylabel='Common SMICA quadrupole fitted L',title='B. Change reference and carriers separately')
    fig.colorbar(im,ax=ax,label='Hidden fraction',shrink=.85)
    for ext in ('png','pdf'):fig.savefig(out/f'operator_controls.{ext}',bbox_inches='tight')
    plt.close(fig)

    primary=r['variants']['n64_L5_intersection'];b=r['summary_only_scatter_bounds']['n64_L5_intersection']
    a=primary['five_product_ANOVA'];visible=[a['visible']['within_Planck_contribution'],a['visible']['between_missions_contribution']];hidden=[a['hidden']['within_Planck_contribution'],a['hidden']['between_missions_contribution']]
    fig,axs=plt.subplots(1,2,figsize=(11.5,4.0),layout='constrained');ax=axs[0]
    ax.bar([0,1],visible,label='Visible',color='#337ab7');ax.bar([0,1],hidden,bottom=visible,label='Hidden',color='#b55b88')
    ax.set(xticks=[0,1],xticklabels=['Within Planck\ncontribution','Between mission\ncontribution'],ylabel=r'Weighted squared scatter ($\mu$K$^2$)',title='A. Common-sky descriptive decomposition')
    ax.legend(frameon=False);ax.set_ylim(0,4.2)
    ax=axs[1];h=np.array(b['hidden_scatter_bounds']);f=h/(h+b['visible_scatter'])
    ax.plot(f,[1,1],lw=8,alpha=.55,color='#337ab7',solid_capstyle='butt',label='Attainable set from individual summaries')
    actual=b['actual_hidden']/b['actual_total'];ax.plot([actual],[1],'o',ms=9,color='#92295c',label='With observed cross information')
    ax.text(f[0],1.08,f'{f[0]:.4f}',ha='center',fontsize=9);ax.text(f[1],1.08,f'{f[1]:.4f}',ha='center',fontsize=9);ax.text(actual,.90,f'{actual:.4f}',ha='center',fontsize=9)
    ax.set(xlim=(0,1.03),ylim=(.65,1.24),yticks=[],xlabel='Hidden fraction',title='B. What joint information identifies')
    ax.legend(loc='lower center',frameon=False,fontsize=8)
    ax.text(.5,1.19,'Deterministic bounds, not confidence intervals',ha='center',fontsize=9)
    for ext in ('png','pdf'):fig.savefig(out/f'joint_information.{ext}',bbox_inches='tight')
    plt.close(fig)
    print('Rendered 2 figures in PNG and PDF from retained JSON only.')


if __name__=='__main__':main()
