// Compile with the exact historical igm_rates.rs blob beside this wrapper.
// No changes to the owner module; read private data, emit binary numerical arrays.
#![allow(dead_code)]
use std::io::{self, BufRead, BufReader, BufWriter, Read, Write};
use std::fs::File;
#[derive(Debug)]
pub enum ForwardError { InvalidInput(&'static str) }
mod igm_rates;
const NAMES:[&str;27]=["photon_count","augmented_energy_eV_per_H","J1_eV_per_H","source_N_per_H","source_U_eV_per_H","absorbed_N_per_H","escape_U_eV_per_H","boundary_N_per_H","boundary_U_eV_per_H","thermal_work_eV_per_H","photon_work_eV_per_H","signed_CMB_input_eV_per_H","DR_events_per_H","CE_cap_eV_per_H","excluded_DR_eV_per_H","RR_events_0_per_H","CI_events_0_per_H","photo_events_0_per_H","CI_floor_events_0_per_H","RR_events_1_per_H","CI_events_1_per_H","photo_events_1_per_H","CI_floor_events_1_per_H","RR_events_2_per_H","CI_events_2_per_H","photo_events_2_per_H","CI_floor_events_2_per_H"];
fn put(out:&mut impl Write,v:f64){assert!(v.is_finite());out.write_all(&v.to_le_bytes()).unwrap();}
fn main(){
    let args:Vec<_>=std::env::args().collect();
    let mut out=BufWriter::new(io::stdout().lock());
    if args[1]=="rates" {
        let mut b=Vec::new();io::stdin().read_to_end(&mut b).unwrap();assert_eq!(b.len()%8,0);
        for z in b.chunks_exact(8){
            let t=f64::from_le_bytes(z.try_into().unwrap());
            let r=igm_rates::igm_rates(t).unwrap();
            for v in r.ci_cm3_s.into_iter().chain(r.rr_cm3_s).chain([r.dr_cm3_s]) {put(&mut out,v);}
        }
    } else if args[1]=="ledger" {
        let f=File::open(&args[2]).unwrap();let mut rd=BufReader::new(f);let mut line=String::new();
        rd.read_line(&mut line).unwrap();assert_eq!(line.trim_end(),"case_id,time_s,ledger_name,residual,tolerance,status");
        let mut vals=[0.;27];let mut tol=[0.;3];let mut time=0.;let mut i=0usize;
        loop{
            line.clear();if rd.read_line(&mut line).unwrap()==0{break;}
            let mut s=line.trim_end().split(',');
            assert_eq!(s.next().unwrap(),args[3]);let t=s.next().unwrap().parse::<f64>().unwrap();
            assert!(t.is_finite());assert_eq!(s.next().unwrap(),NAMES[i]);let r=s.next().unwrap().parse::<f64>().unwrap();assert!(r.is_finite());
            let ts=s.next().unwrap();let status=s.next().unwrap();assert!(s.next().is_none());
            if i==0 {time=t;} else {assert_eq!(time,t);}
            vals[i]=r;
            if i<3 {let v=ts.parse::<f64>().unwrap();assert!(v>0. && v.is_finite());assert_eq!(status,"PASS");assert!(r.abs()<=v);tol[i]=v;}
            else{assert_eq!(status,"VALUE");assert!(ts.is_empty());}
            i+=1;if i==27{put(&mut out,time);for v in vals {put(&mut out,v);}for v in tol {put(&mut out,v);}i=0;}
        }
        assert_eq!(i,0);
    } else {panic!("unknown mode")}
    out.flush().unwrap();
}
