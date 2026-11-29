// Scratch-only extension of R137 exact moving-atom wrapper.
#[derive(Clone,Debug,Default)]
pub struct PacketAudit { pub maps:usize,pub cells:usize,pub compressed:usize,pub max_nodes:usize,pub residual:[f64;3],pub max_support_violation:f64 }
fn r138_reduce(x:&[(f64,f64)],order:usize)->Vec<(f64,f64)> {
    if x.len()<=order{return x.to_vec();}
    let n=x.iter().map(|v|v.1).sum::<f64>();
    let a=x.iter().map(|v|v.0).fold(f64::INFINITY,f64::min);
    let b=x.iter().map(|v|v.0).fold(f64::NEG_INFINITY,f64::max);
    let m=(a+x.iter().map(|v|v.1*(v.0-a)).sum::<f64>()/n).clamp(a,b);
    let var=x.iter().map(|v|v.1*(v.0-m).powi(2)).sum::<f64>()/n;
    if order==1 || m==b || var==0.{return vec![(m,n)];}
    let l=(m-var/(b-m)).clamp(a,m);
    if l==b{return vec![(m,n)];}
    let w=((b-m)/(b-l)).clamp(0.,1.);
    vec![(l,n*w),(b,n*(1.-w))].into_iter().filter(|v|v.1>0.).collect()
}
impl Driver {
    pub fn r138_source(&mut self,q:usize)->Result<(),ForwardError>{
        if q==1{return Ok(());}
        if ![2,4].contains(&q){return Err(err("R138_SOURCE_SPLIT"));}
        let parent=self.source.spectral_cells.clone();
        let mut fine=AxbiSource::new(self.n_h0_cm3,self.config.escape_fraction,self.config.energy_subdivisions*q,self.config.n_mu)?.spectral_cells;
        assert_eq!(fine.len(),parent.len()*q);
        for (p,x) in parent.iter().zip(fine.chunks_exact_mut(q)){
            let n=x.iter().map(|c|c.photon_fraction).sum::<f64>();
            for c in x.iter_mut(){c.photon_fraction*=p.photon_fraction/n;}
            let n1=x.iter().map(|c|c.photon_fraction).sum::<f64>();
            let u=x.iter().map(|c|c.photon_fraction*c.energy_ev).sum::<f64>();
            let shift=p.energy_ev-u/n1;
            for c in x.iter_mut(){
                c.energy_ev+=shift;
                if !(c.energy_ev>=c.lower_ev&&c.energy_ev<=c.upper_ev&&c.photon_fraction>0.){return Err(err("R138_SOURCE_SUPPORT"));}
            }
            let u1=x.iter().map(|c|c.photon_fraction*c.energy_ev).sum::<f64>();
            if (n1-p.photon_fraction).abs()>2e-14*p.photon_fraction || (u1-p.energy_ev*p.photon_fraction).abs()>2e-14*p.energy_ev*p.photon_fraction{return Err(err("R138_SOURCE_NU"));}
        }
        self.source.spectral_cells=fine;
        Ok(())
    }
    pub fn r138_source_rows(&self)->Vec<f64>{
        let mut a=vec![];
        for c in &self.source.spectral_cells{a.extend([c.lower_ev,c.upper_ev,c.energy_ev,c.photon_fraction]);}
        a
    }
    pub fn r138_kt_ev(&self)->f64{let c=HHeModel::controlled_fixture();c.kb_erg_k/c.ev_erg*50000.}
    pub fn r138_compress(&mut self,s:&mut DriverState,edges:&[f64],order:usize,audit:&mut PacketAudit)->Result<(),ForwardError>{
        let nr=self.source.angular_cells.len();let ne=self.energies.len();let nb=edges.len()-1;
        let mut grid=vec![self.energies[0],self.energies[ne-1]];
        let mut packets=vec![];audit.maps+=1;
        for k in 0..nr{
            let mut bins=vec![Vec::new();nb];
            for i in 0..ne{
                let n=s.photons[k*ne+i];if n==0.{continue;}
                let e=self.energies[i];
                let j=(edges.partition_point(|v|*v<=e)-1).min(nb-1);
                bins[j].push((e,n));
            }
            for (j,x) in bins.iter().enumerate(){
                if x.is_empty(){continue;}
                audit.cells+=1;
                let y=r138_reduce(x,order);
                if x.len()>order{audit.compressed+=1;}
                let min=x.first().unwrap().0;let max=x.last().unwrap().0;
                for (e,n) in &y{
                    if !e.is_finite() || !n.is_finite() || *n<0. || *e<min || *e>max || *e<edges[j] || (*e>=edges[j+1]&&j!=nb-1){return Err(err("R138_COMPRESSION_SUPPORT"));}
                    grid.push(*e);packets.push((k,*e,*n));
                }
                for p in 0..=order{
                    let m0=x.iter().map(|v|v.1*v.0.powi(p as i32)).sum::<f64>();
                    let m1=y.iter().map(|v|v.1*v.0.powi(p as i32)).sum::<f64>();
                    let gap=(m1-m0).abs()/m0.max(f64::MIN_POSITIVE);
                    audit.residual[p]=audit.residual[p].max(gap);
                    if gap>1e-12{return Err(err("R138_COMPRESSION_MOMENT"));}
                }
            }
        }
        Self::r137_sort(&mut grid);let m=grid.len();let mut n=vec![0.;nr*m];
        for (k,e,w) in packets{let i=grid.binary_search_by(|x|x.total_cmp(&e)).unwrap();n[k*m+i]+=w;}
        audit.max_nodes=audit.max_nodes.max(m);
        self.r137_set(s,grid,n)?;
        Ok(())
    }
    fn r138_tentative(&mut self,old:&DriverState,to:f64,edges:&[f64],order:usize,ctr:&mut usize,audit:&mut PacketAudit)->Result<DriverState,ForwardError>{
        let (n0,u0)=self.residuals(old)?;
        let mut s=old.clone();let mid=(old.a*to).sqrt();
        let dt=self.background.point_at_scale(to)?.time_s-self.background.point_at_scale(old.a)?.time_s;
        self.r137_move(&mut s,mid)?;
        if order>0{self.r138_compress(&mut s,edges,order,audit)?;}
        let mut g=self.energies.clone();g.extend(self.source.spectral_cells.iter().map(|c|c.energy_ev));
        self.r137_exact_regrid(&mut s,g)?;
        self.inject(&mut s,dt)?;
        self.chemical_stage(&mut s,dt,ctr)?;
        self.r137_move(&mut s,to)?;
        if order>0{self.r138_compress(&mut s,edges,order,audit)?;}
        self.validate(&s,1e-8)?;
        let (n1,u1)=self.residuals(&s)?;
        if (n1-n0).abs()>1e-10*s.ledgers.source_n.max(1.)||(u1-u0).abs()>1e-10*s.ledgers.source_u.max(1.){return Err(err("R138_STEP_LEDGER"));}
        Ok(s)
    }
    pub fn r138_macro(&mut self,old:&DriverState,to:f64,split:usize,edges:&[f64],order:usize,audit:&mut PacketAudit)->Result<DriverState,ForwardError>{
        if ![1,2].contains(&split)||!(to>old.a){return Err(err("R138_MACRO"));}
        let mut ends=vec![old.a,to];
        for _ in 0..(split.trailing_zeros()+1){let mut v=vec![];for x in ends.windows(2){v.push(x[0]);v.push((x[0]*x[1]).sqrt());}v.push(to);ends=v;}
        let mut s=old.clone();let mut ctr=old.rhs_evaluations;
        for &a in &ends[1..]{s=self.r138_tentative(&s,a,edges,order,&mut ctr,audit)?;}
        s.rhs_evaluations=ctr;Ok(s)
    }
}
