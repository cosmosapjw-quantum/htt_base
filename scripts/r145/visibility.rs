//! HTT finite observer application: actual REC discrete visibility and JVP.
//! Input rows: t_s n_H_rest_m3 xe dxe, all on caller-defined physical clock.
use rec_microphysics::thomson_history::{integrate_tangent,RaySample,RayTangent,C_SIGMA_T_M3_S};
use std::{fs,env};
fn main()->Result<(),String>{
    let a:Vec<String>=env::args().collect();if a.len()!=2{return Err("usage: htt_r145_visibility FILE".into());}
    let raw=fs::read_to_string(&a[1]).map_err(|e|e.to_string())?;
    let mut p=Vec::new();let mut d=Vec::new();
    for line in raw.lines(){
        let r=line.split_whitespace().map(|v|v.parse::<f64>().map_err(|_|"parse".to_string())).collect::<Result<Vec<_>,_>>()?;
        if r.len()!=4||r.iter().any(|v|!v.is_finite()){return Err("row".into());}
        p.push(RaySample::new(r[0],r[1],r[2],[0.;3],[0.,0.,1.]).map_err(|e|format!("{e:?}"))?);
        d.push(RayTangent{d_electrons_per_reference:r[3],..Default::default()});
    }
    let (b,j)=integrate_tangent(&p,&d).map_err(|e|format!("{e:?}"))?;
    eprintln!("C_SIGMA_T_M3_S={:.17e}",C_SIGMA_T_M3_S);
    println!("delta_tau\ttau_near\ttau_far\tmass\td_delta_tau\td_tau_near\td_tau_far\td_mass");
    for (v,w) in b.iter().zip(j.iter()){
        println!("{:.17e}\t{:.17e}\t{:.17e}\t{:.17e}\t{:.17e}\t{:.17e}\t{:.17e}\t{:.17e}",v.delta_tau,v.tau_near,v.tau_far,v.visibility_mass,w.d_delta_tau,w.d_tau_near,w.d_tau_far,w.d_visibility_mass);
    }Ok(())
}
