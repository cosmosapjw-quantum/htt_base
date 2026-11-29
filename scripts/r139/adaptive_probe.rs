use rei_microphysics::axbi_driver::{Driver,DriverConfig,DriverState};
use std::{io::{self,BufRead,Write},fs,path::Path};
fn emit(tag:&str,row:&[f64]){print!("{tag}");for v in row{print!("\t{v:.17e}");}println!();io::stdout().flush().unwrap();}
fn main(){
 let a:Vec<String>=std::env::args().collect();
 let cfg=DriverConfig::read(&fs::read_to_string(&a[1]).unwrap()).unwrap();
 let(mut d,mut s)=Driver::new(cfg).unwrap();if a[2]!="-" {s=d.read_checkpoint(Path::new(&a[2])).unwrap();}
 let order=a[3].parse::<usize>().unwrap();assert!(order==0||order==2);
 let mut edges=vec![];for w in d.energies.windows(2){for j in 0..4{edges.push(w[0]+(w[1]-w[0])*(j as f64)/4.);}}edges.push(*d.energies.last().unwrap());for t in [13.6,24.59,54.42]{if t>edges[0]&&t<*edges.last().unwrap(){edges.push(t);}}edges.sort_by(f64::total_cmp);edges.dedup();
 let mut ctr=s.rhs_evaluations;let mut pending:Option<(Driver,DriverState,Vec<f64>,Vec<f64>)>=None;
 emit("READY",&d.r137_row(&s).unwrap());
 for line in io::stdin().lock().lines(){let line=line.unwrap();let v:Vec<_>=line.split_whitespace().collect();match v[0]{
 "T"=>{assert!(pending.is_none());let to=v[1].parse::<f64>().unwrap();let mid=(s.a*to).sqrt();let start=ctr;
 let mut df=d.clone();let(f,_)=df.r139_stage(&s,to,&edges,order,&mut ctr).unwrap();
 let mut dh=d.clone();let(h1,e1)=dh.r139_stage(&s,mid,&edges,order,&mut ctr).unwrap();let(h2,e2)=dh.r139_stage(&h1,to,&edges,order,&mut ctr).unwrap();
 let mut score=df.r139_scores(&f,&dh,&h2).unwrap();score.extend([(ctr-start) as f64,df.energies.len() as f64,dh.energies.len() as f64]);emit("TRIAL",&score);pending=Some((dh,h2,e1,e2));}
 "A"=>{let(nd,ns,e1,e2)=pending.take().unwrap();d=nd;s=ns;emit("ACCEPT",&d.r137_row(&s).unwrap());emit("STAGE",&e1);emit("STAGE",&e2);}
 "R"=>{pending.take().unwrap();emit("REJECT",&d.r137_row(&s).unwrap());}
 "S"=>{assert!(pending.is_none());let to=v[1].parse::<f64>().unwrap();let(ns,e)=d.r139_stage(&s,to,&edges,order,&mut ctr).unwrap();s=ns;emit("ACCEPT",&d.r137_row(&s).unwrap());emit("STAGE",&e);}
 "F"=>{assert!(pending.is_none());emit("FINAL",&d.r137_row(&s).unwrap());emit("MOM",&d.r139_mom(&s));emit("ENERGY",&d.energies);emit("STOCK",&s.photons);emit("RHS",&[ctr as f64]);break;}
 _=>panic!("R139 protocol")
 }}
}
