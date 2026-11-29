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
    let endpoints=fs::read_to_string(&a[3]).unwrap().lines().map(|x|x.parse::<f64>().unwrap()).collect::<Vec<_>>();
    print_row("header",&d.r136_header());
    if a.len()==4{
        for to in endpoints {
            let (end,r1,r2,post)=d.r136_macro(&s,to).unwrap();
            print_row("stage",&r1);print_row("stage",&r2);print_row("post",&post);s=end;
        }
    }else{
        let mid=(s.a*endpoints[0]).sqrt();let mut ctr=s.rhs_evaluations;
        let (end,row)=d.r136_half(&s,mid,&mut ctr).unwrap();
        let dt=row[3];
        for l in fs::read_to_string(&a[4]).unwrap().lines(){
            let mut items=l.split_whitespace();let name=items.next().unwrap();
            let n:usize=items.next().unwrap().parse().unwrap();
            let data=items.map(|x|x.parse::<f64>().unwrap()).collect::<Vec<_>>();
            match d.r136_chem(&end,dt,&data[..n],&data[n..]){
                Ok(v)=>print_row(name,&v),
                Err(e)=>println!("failure\t{name}\t{e:?}"),
            }
        }
    }
}
