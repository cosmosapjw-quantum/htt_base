// Included only in scratch historical owner module. Original physics unchanged.
impl Driver {
    fn r135_p(&self, s: &DriverState) -> [f64;3] {
        let [h,y,z]=s.gas.fractions;
        let fhe=self.n_he0_cm3/self.n_h0_cm3;
        let absorber=[1.-h,fhe*(1.-y-z),fhe*y];
        let nh=self.n_h0_cm3/s.a.powi(3);
        let c=HHeModel::controlled_fixture();
        let ne=self.energies.len();
        let mut g=[0.;3];
        for (i,&stock) in s.photons.iter().enumerate() {
            for k in 0..3 {g[k]+=c.c_cm_s*nh*self.signature[i%ne][k]*stock;}
        }
        std::array::from_fn(|k|absorber[k]*g[k])
    }
    fn r135_one(&self, old:&DriverState, to:f64, counter:&mut usize) -> Result<(DriverState,Vec<f64>),ForwardError> {
        let mut s=old.clone();
        let mid=(old.a*to).sqrt();
        let dt=self.background.point_at_scale(to)?.time_s-self.background.point_at_scale(old.a)?.time_s;
        let p0=self.r135_p(old);
        self.geometry_map(&mut s,mid)?;
        self.inject(&mut s,dt)?;
        let nstar=s.photons.iter().sum::<f64>();
        self.chemical_stage(&mut s,dt,counter)?;
        let pg=self.r135_p(&s);
        let nc=s.photons.iter().sum::<f64>();
        let bg=s.ledgers.boundary_n;
        let photo=std::array::from_fn::<_,3,_>(|k|s.ledgers.photo_events[k]-old.ledgers.photo_events[k]);
        self.geometry_map(&mut s,to)?;
        self.validate(&s,1e-8)?;
        let p1=self.r135_p(&s);
        let nend=s.photons.iter().sum::<f64>();
        let density=std::array::from_fn::<_,3,_>(|k|dt*pg[k]*(1.-(mid/to).powi(3)));
        let spectral=std::array::from_fn::<_,3,_>(|k|dt*(pg[k]-p1[k])-density[k]);
        let mut row=vec![old.a,to,mid,dt,nstar,nc,nend,s.ledgers.boundary_n-bg];
        for v in [p0,pg,p1,photo,density,spectral] {row.extend(v);}
        Ok((s,row))
    }
    pub fn r135_macro(&self,old:&DriverState,to:f64,check:bool)->Result<(DriverState,Vec<f64>),ForwardError>{
        let mid=(old.a*to).sqrt();let mut c=old.rhs_evaluations;
        let (m,r1)=self.r135_one(old,mid,&mut c)?;
        let (mut end,r2)=self.r135_one(&m,to,&mut c)?;
        if check {
            let mut cc=old.rhs_evaluations;
            let a=self.tentative(old,mid,&mut cc)?;
            let b=self.tentative(&a,to,&mut cc)?;
            assert_eq!(b.a,end.a);
            assert_eq!(b.photons,end.photons);
            assert_eq!(b.gas.fractions,end.gas.fractions);
            assert_eq!(b.gas.w_erg_per_h,end.gas.w_erg_per_h);
            assert_eq!(ledger_values(&b.ledgers),ledger_values(&end.ledgers));
            assert_eq!(cc,c);
        }
        end.rhs_evaluations=c;
        let mut row=r1;row.extend(r2);
        row.extend(end.gas.fractions);
        row.push(end.gas.eos(self.n_h0_cm3/to.powi(3),self.n_he0_cm3/to.powi(3))?.temperature_k);
        row.push(end.photons.iter().sum::<f64>());
        row.extend(end.ledgers.photo_events);
        Ok((end,row))
    }
    pub fn r135_refine(&self,old:&DriverState,to:f64,n:usize)->Result<Vec<f64>,ForwardError>{
        let mut s=old.clone();let mut counter=old.rhs_evaluations;
        let mut gap=[0.;3];let mut geometry=[0.;3];let mut rectangle=[0.;3];
        let u0=old.a.ln();let u1=to.ln();
        for i in 1..=n {
            let a=if i==n{to}else{(u0+(u1-u0)*(i as f64/n as f64)).exp()};
            let (next,row)=self.r135_one(&s,a,&mut counter)?;
            let dt=row[3];
            for k in 0..3 {
                gap[k]+=row[17+k]-dt*(row[8+k]+row[14+k])*0.5;
                geometry[k]+=dt*(row[11+k]-row[14+k]);
                rectangle[k]+=dt*(row[14+k]-row[8+k])*0.5;
            }
            s=next;
        }
        let mut out=vec![n as f64];out.extend(gap);out.extend(geometry);out.extend(rectangle);
        out.extend(s.gas.fractions);out.push(s.photons.iter().sum());
        for k in 0..3{out.push(s.ledgers.photo_events[k]-old.ledgers.photo_events[k]);}
        Ok(out)
    }
}
