use rei_microphysics::axbi_driver::{Driver,DriverConfig};
use std::{fs,path::Path};
fn print_row(tag:&str,row:&[f64]){
    print!("{tag}");for x in row{print!("\t{x:.17e}");}println!();
}
fn main(){
    let a:Vec<String>=std::env::args().collect();
    let cfg=DriverConfig::read(&fs::read_to_string(&a[1]).unwrap()).unwrap();
    let (d,_)=Driver::new(cfg).unwrap();
    let mut s=d.read_checkpoint(Path::new(&a[2])).unwrap();
    let old=s.clone();
    print_row("initial",&[s.a,s.gas.fractions[0],s.gas.fractions[1],s.gas.fractions[2],s.photons.iter().sum(),s.ledgers.photo_events[0],s.ledgers.photo_events[1],s.ledgers.photo_events[2]]);
    let v=fs::read_to_string(&a[3]).unwrap().lines().map(|x|x.parse::<f64>().unwrap()).collect::<Vec<_>>();
    for (i,&to) in v.iter().enumerate(){
        let (end,row)=d.r135_macro(&s,to,i==0).unwrap();print_row("macro",&row);s=end;
    }
    if a[4]=="1" {for n in [1,2,4,8] {print_row("refine",&d.r135_refine(&old,v[0],n).unwrap());}}
}
