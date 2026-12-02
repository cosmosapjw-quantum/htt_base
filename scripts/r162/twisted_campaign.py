"""Print or run the R156 J2 settings using complete per-case receipts as checkpoints."""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def configurations(component, highres_tag):
    full = []
    for threshold in (.8, .9, .95):
        for beam in (440, 600):
            full.append((threshold, beam, 16, 'theory.txt', None))
    for scale in (.8, 1.2):
        full.append((.9,440,16,f'theory_l2to5_x{scale}.txt',None))
    full.append((.9,220,32,'theory.txt',highres_tag))
    for threshold, beam, nside, theory, only in full:
        name = f'{component}_t{threshold}_f{beam}'
        if theory != 'theory.txt':
            name += '_clx' + theory.split('_x')[-1].removesuffix('.txt')
        if only is not None:
            name += '_nside32'
        yield name, threshold, beam, nside, theory, only


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--templates',required=True,type=Path)
    p.add_argument('--twist',required=True,type=Path)
    p.add_argument('--data-root',required=True,type=Path)
    p.add_argument('--output-dir',required=True,type=Path)
    p.add_argument('--component',choices=('commander','smica'),default='commander')
    p.add_argument('--prior-rows',type=Path,help='restore archived complete rows on --run, then validate input hashes')
    p.add_argument('--cached-geometry',action='store_true')
    p.add_argument('--run',action='store_true',help='run sequentially; default prints the grid')
    args=p.parse_args()
    cases={}
    for c in json.loads(args.twist.read_text())['cases']:
        if 'error' in c:
            continue
        key=c['h'],c['n_today']
        if key not in cases or c['delta'] < cases[key]['delta']:
            cases[key]=c
    high=cases[0,3]['tag']
    prior = {}
    if args.prior_rows:
        bundle = json.loads(args.prior_rows.read_text())
        if bundle['schema'] != 'htt.r162.j2-commander/1':
            raise ValueError('unrecognized archived receipt schema')
        for row in bundle['rows']:
            prior[row['campaign_setting'], row['case']['tag']] = row
    for name,threshold,beam,nside,theory,only in configurations(args.component,high):
        wanted=[only] if only else [c['tag'] for c in cases.values()]
        out=args.output_dir/name
        archived=[tag for tag in wanted if (name,tag) in prior]
        if args.run and archived:
            from scripts.r162.twisted_resume import publish_new
            out.mkdir(exist_ok=True, parents=True)
            for tag in archived:
                dest = out/f'{tag}.json'
                if not dest.exists():
                    publish_new(dest,prior[name,tag])
        present=[tag for tag in wanted if (out/f'{tag}.json').is_file()]
        print(json.dumps({'setting':name,'requested':len(wanted),'existing_files':present,'archived':archived,
                          'unwritten':[tag for tag in wanted if tag not in present and tag not in archived]}),flush=True)
        if args.run:
            cmd=[sys.executable,'-B','-m','scripts.r162.twisted_resume',
                 '--templates',str(args.templates),'--twist',str(args.twist),
                 '--map',str(args.data_root/f'COM_CMB_IQU-{args.component}_2048_R3.00_full.fits'),
                 '--mask',str(args.data_root/'COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits'),
                 '--theory',str(args.data_root/theory),'--nside',str(nside),
                 '--fwhm-arcmin',str(beam),'--mask-threshold',str(threshold),
                 '--cases',','.join(wanted),'--output-dir',str(out),
                 '--rng-origin','selected-only' if only else 'full-grid']
            if args.cached_geometry:
                cmd.append('--cached-geometry')
            subprocess.run(cmd,check=True)


if __name__=='__main__':
    main()
