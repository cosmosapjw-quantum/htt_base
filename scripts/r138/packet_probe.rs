use rei_microphysics::axbi_driver::{Driver,DriverConfig,PacketAudit};
use std::{fs,path::Path};
fn emit(tag:&str,index:usize,row:&[f64]){print!("{tag}\t{index}");for v in row{print!("\t{v:.17e}");}println!();}
fn main(){
    let a:Vec<String>=std::env::args().collect();
    let cfg=DriverConfig::read(&fs::read_to_string(&a[1]).unwrap()).unwrap();
    let (mut d,mut s)=Driver::new(cfg).unwrap();
    if a[2]!="-"{s=d.read_checkpoint(Path::new(&a[2])).unwrap();}
    let endpoints=fs::read_to_string(&a[3]).unwrap().lines().map(|x|x.parse::<f64>().unwrap()).collect::<Vec<_>>();
    let variant=&a[4];let split=a[5].parse::<usize>().unwrap();let q=a[6].parse::<usize>().unwrap();
    let steps=a[7].parse::<usize>().unwrap();let adaptive=a[8]=="adaptive";
    let original=d.energies.clone();let mut edges=original.clone();
    if a[9]!="-"{
        let raw=fs::read_to_string(&a[9]).unwrap();
        edges=raw.split_whitespace().map(|x|x.parse::<f64>().unwrap()).collect::<Vec<_>>();
    }
    let dynamic=variant.starts_with("packet")||variant=="moving";
    let order=if variant.ends_with("_one"){1}else if variant.ends_with("_two"){2}else{0};
    if !dynamic && variant!="native"{
        // Guard edges contain original grid; exact insertion of original stock.
        let nr=d.source.angular_cells.len();let mut n=vec![0.;edges.len()*nr];
        for k in 0..nr{for i in 0..original.len(){let j=edges.binary_search_by(|v|v.total_cmp(&original[i])).unwrap();n[k*edges.len()+j]=s.photons[k*original.len()+i];}}
        d.r137_initialize(&mut s,edges.clone(),n).unwrap();
    }
    d.r138_source(q).unwrap();
    emit("source",0,&d.r138_source_rows());emit("kt",0,&[d.r138_kt_ev()]);
    emit("energy",0,&d.energies);emit("stock",0,&s.photons);emit("row",0,&d.r137_row(&s).unwrap());
    let mut audit=PacketAudit::default();let mut accepted=0;let mut rejects=0;let mut attempts=0;
    if adaptive {
        assert!(!dynamic && split==1);
        while accepted<steps{
            attempts+=1;assert!(attempts<=steps*20+100);
            if d.adaptive_step(&mut s).unwrap(){accepted+=1;emit("row",accepted,&d.r137_row(&s).unwrap());}
            else{rejects+=1;}
        }
    }else{
        for (i,&to) in endpoints.iter().take(steps).enumerate(){
            s=if dynamic{d.r138_macro(&s,to,split,&edges,order,&mut audit).unwrap()}else{d.r137_macro(&s,to,split,false).unwrap()};
            accepted+=1;emit("row",i+1,&d.r137_row(&s).unwrap());
            if !dynamic && variant=="native" && q==1 && split==1 && [60,120,180,240,480,960].contains(&(i+1)){emit("stock",i+1,&s.photons);}
        }
    }
    emit("energy",accepted,&d.energies);emit("stock",accepted,&s.photons);
    emit("audit",accepted,&[audit.maps as f64,audit.cells as f64,audit.compressed as f64,audit.max_nodes as f64,audit.residual[0],audit.residual[1],audit.residual[2],rejects as f64,attempts as f64]);
}
