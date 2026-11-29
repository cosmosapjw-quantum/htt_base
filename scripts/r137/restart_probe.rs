use rei_microphysics::axbi_driver::{Driver,DriverConfig};
use std::{fs,path::Path};
fn emit(tag:&str,index:usize,row:&[f64]){
    print!("{tag}\t{index}");for v in row{print!("\t{v:.17e}");}println!();
}
fn main(){
    let a:Vec<String>=std::env::args().collect();
    let cfg=DriverConfig::read(&fs::read_to_string(&a[1]).unwrap()).unwrap();
    let (mut d,_)=Driver::new(cfg).unwrap();
    let mut s=d.read_checkpoint(Path::new(&a[2])).unwrap();
    let mut e=vec![];let mut n=vec![];
    if a[4]!="-" {
        let raw=fs::read_to_string(&a[4]).unwrap();
        let mut z=raw.split_whitespace();let ne=z.next().unwrap().parse::<usize>().unwrap();
        let x=z.map(|s|s.parse::<f64>().unwrap()).collect::<Vec<_>>();
        e.extend_from_slice(&x[..ne]);n.extend_from_slice(&x[ne..]);
        let r=d.r137_initialize(&mut s,e,n).unwrap();emit("init_nu",0,&[r]);
    }
    let split=a[5].parse::<usize>().unwrap();let moving=a[6]=="moving";let steps=a[7].parse::<usize>().unwrap();
    let save=a[8]=="stocks";
    let endpoints=fs::read_to_string(&a[3]).unwrap().lines().map(|x|x.parse::<f64>().unwrap()).collect::<Vec<_>>();
    emit("energy",0,&d.energies);emit("row",0,&d.r137_row(&s).unwrap());
    if save{emit("stock",0,&s.photons);}
    for (i,&to) in endpoints.iter().take(steps).enumerate(){
        s=d.r137_macro(&s,to,split,moving).unwrap();let j=i+1;
        emit("row",j,&d.r137_row(&s).unwrap());
        if save&&([60,120,180,240,steps].contains(&j)){emit("stock",j,&s.photons);}
    }
}
