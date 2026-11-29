// Research-only instrumentation of the exact historical AX08 owner.
// Original functions are called unchanged in an isolated scratch crate.
impl Driver {
    fn r136_sigma(&self, energy:f64)->[f64;3] {
        let p=AtomicProvider::reference();
        [Absorber::HI,Absorber::HeI,Absorber::HeII].map(|s|p.cross_section(s,energy).unwrap())
    }
    pub fn r136_header(&self)->Vec<f64> {
        let c=HHeModel::controlled_fixture();
        let mut v=vec![self.energies.len() as f64,self.source.angular_cells.len() as f64,c.c_cm_s];
        v.extend(c.threshold_ev);v.extend(self.energies.iter().copied());
        for x in &self.signature{v.extend(x);}
        v
    }
    pub fn r136_half(&self,old:&DriverState,to:f64,counter:&mut usize)->Result<(DriverState,Vec<f64>),ForwardError>{
        let mut s=old.clone();
        let mid=(old.a*to).sqrt();
        let dt=self.background.point_at_scale(to)?.time_s-self.background.point_at_scale(old.a)?.time_s;
        self.geometry_map(&mut s,mid)?;
        self.inject(&mut s,dt)?;
        self.chemical_stage(&mut s,dt,counter)?;
        let g0=self.background.point_at_scale(s.a)?.geometry()?;
        let g1=self.background.point_at_scale(to)?.geometry()?;
        let ratios:Vec<f64>=(0..self.source.angular_cells.len()).map(|k|{
            let local=self.ray(k,s.a).unwrap();let moved=local.pullback(&g0,&g1).unwrap();moved.energy_ev/local.energy_ev
        }).collect();
        let before=s.photons.clone();
        let old_boundary_n=s.ledgers.boundary_n;
        let old_boundary_u=s.ledgers.boundary_u;
        let old_work=s.ledgers.photon_work;
        let [h,y,z]=s.gas.fractions;
        let fhe=self.n_he0_cm3/self.n_h0_cm3;
        let mut row=vec![old.a,mid,to,dt,self.n_h0_cm3/mid.powi(3),self.n_h0_cm3/to.powi(3),1.-h,fhe*(1.-y-z),fhe*y];
        row.extend(ratios.iter().copied());row.extend(before);
        for r in &ratios {for e in &self.energies {row.extend(self.r136_sigma(r*e));}}
        self.geometry_map(&mut s,to)?;
        self.validate(&s,1e-8)?;
        row.extend(s.photons.iter().copied());
        row.extend([s.ledgers.boundary_n-old_boundary_n,s.ledgers.boundary_u-old_boundary_u,s.ledgers.photon_work-old_work]);
        // Compare every instrumented half-step to the original tentative method.
        let mut cc=old.rhs_evaluations;
        let ref_s=self.tentative(old,to,&mut cc)?;
        assert_eq!(s.gas.fractions,ref_s.gas.fractions);
        assert_eq!(s.gas.w_erg_per_h,ref_s.gas.w_erg_per_h);
        assert_eq!(s.photons,ref_s.photons);
        assert_eq!(ledger_values(&s.ledgers),ledger_values(&ref_s.ledgers));
        Ok((s,row))
    }
    pub fn r136_macro(&self,old:&DriverState,to:f64)->Result<(DriverState,Vec<f64>,Vec<f64>,Vec<f64>),ForwardError>{
        let mid=(old.a*to).sqrt();let mut c=old.rhs_evaluations;
        let (m,r1)=self.r136_half(old,mid,&mut c)?;
        let (mut end,r2)=self.r136_half(&m,to,&mut c)?;
        end.rhs_evaluations=c;
        let mut out=end.gas.fractions.to_vec();
        out.push(end.gas.eos(self.n_h0_cm3/to.powi(3),self.n_he0_cm3/to.powi(3))?.temperature_k);
        out.push(end.photons.iter().sum());
        out.extend(end.ledgers.photo_events);
        Ok((end,r1,r2,out))
    }
    // Controlled chemistry at the actual endpoint: replace only represented
    // spectral quadrature; hold endpoint gas, volume, and duration fixed.
    pub fn r136_chem(&self,s:&DriverState,dt:f64,energies:&[f64],stocks:&[f64])->Result<Vec<f64>,ForwardError>{
        let mut d=self.clone();
        d.energies=energies.to_vec();
        d.signature=energies.iter().map(|&e|self.r136_sigma(e)).collect();
        let mut z=s.clone();
        assert_eq!(stocks.len(),energies.len()*d.source.angular_cells.len());
        z.photons=stocks.to_vec();
        let n0=z.photons.iter().sum::<f64>();
        let u0=d.photon_inventory(&z).1;
        let res0=d.residuals(&z)?;
        let before=z.ledgers.clone();
        let mut counter=0;
        d.chemical_stage(&mut z,dt,&mut counter)?;
        let res1=d.residuals(&z)?;
        let mut out=vec![n0,u0,res0.0,res0.1,res1.0-res0.0,res1.1-res0.1,counter as f64];
        out.extend(z.gas.fractions);
        out.push(z.gas.eos(d.n_h0_cm3/z.a.powi(3),d.n_he0_cm3/z.a.powi(3))?.temperature_k);
        out.push(z.photons.iter().sum::<f64>());
        out.push(d.photon_inventory(&z).1);
        for k in 0..3{out.push(z.ledgers.photo_events[k]-before.photo_events[k]);}
        out.push(z.ledgers.absorbed_n-before.absorbed_n);
        out.push(z.gas.w_erg_per_h);
        Ok(out)
    }
}
