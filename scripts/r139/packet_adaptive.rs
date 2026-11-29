// Bounded historical owner wrapper. All physical kernels inherited from R138/R137.
impl Driver {
    pub fn r139_mom(&self,s:&DriverState)->Vec<f64>{
        let ne=self.energies.len();let nr=self.source.angular_cells.len();let mut out=vec![0.;nr*4*9];
        let threshold=[13.6,24.59,54.42];let binding=[13.598434599702,24.587389011,54.41776];
        for r in 0..nr {for i in 0..ne{
            let n=s.photons[r*ne+i];if n==0.{continue;}
            let e=self.energies[i];let b=threshold.partition_point(|v|*v<=e);let z=e/100.;let k=(r*4+b)*9;
            out[k]+=n;out[k+1]+=n*z;out[k+2]+=n*z*z;
            for j in 0..3{let sig=self.signature[i][j]/1e-18;out[k+3+j]+=n*sig;out[k+6+j]+=n*sig*((e-binding[j])/100.);}
        }}out
    }
    pub fn r139_scores(&self,s:&DriverState,other:&Driver,t:&DriverState)->Result<Vec<f64>,ForwardError>{
        if s.a!=t.a{return Err(err("R139_ENDPOINT"));}
        let a=self.r139_mom(s);let b=other.r139_mom(t);if a.len()!=b.len(){return Err(err("R139_RAYS"));}
        let mut o=vec![0.;13];
        for j in 0..9 {let(mut d,mut x,mut y)=(0.,0.,0.);
            for k in (j..a.len()).step_by(9){d+=(a[k]-b[k]).abs();x+=a[k].abs();y+=b[k].abs();}
            o[j]=d/x.max(y).max(1e-8);
        }
        for j in 0..3{let x=s.gas.fractions[j];let y=t.gas.fractions[j];o[9+j]=(x-y).abs()/x.abs().max(y.abs()).max(1e-5);}
        let x=w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;let y=w_erg_per_h_to_ev(t.gas.w_erg_per_h)?;
        o[12]=(x-y).abs()/x.abs().max(y.abs()).max(1e-6);
        if o.iter().any(|v|!v.is_finite()){return Err(err("R139_METRIC_NONFINITE"));}Ok(o)
    }
    pub fn r139_stage(&mut self,old:&DriverState,to:f64,edges:&[f64],order:usize,ctr:&mut usize)->Result<(DriverState,Vec<f64>),ForwardError>{
        if !(to>old.a){return Err(err("R139_STEP_DOMAIN"));}
        let (n0,u0)=self.residuals(old)?;let mut s=old.clone();let mid=(old.a*to).sqrt();
        if !(mid>old.a&&mid<to){return Err(err("R139_MIDPOINT_STAGNATION"));}
        let dt=self.background.point_at_scale(to)?.time_s-self.background.point_at_scale(old.a)?.time_s;
        self.r137_move(&mut s,mid)?;let mut audit=PacketAudit::default();
        if order>0{self.r138_compress(&mut s,edges,order,&mut audit)?;}
        let mut g=self.energies.clone();g.extend(self.source.spectral_cells.iter().map(|c|c.energy_ev));self.r137_exact_regrid(&mut s,g)?;
        let rate=self.source.at_redshift(1./s.a-1.)?.per_h_s;
        let sn=rate*dt*self.source.spectral_cells.iter().map(|c|c.photon_fraction).sum::<f64>();
        let su=rate*dt*self.source.spectral_cells.iter().map(|c|c.photon_fraction*c.energy_ev).sum::<f64>();
        self.inject(&mut s,dt)?;
        let star=s.clone();self.chemical_stage(&mut s,dt,ctr)?;
        let x=[s.gas.fractions[0],s.gas.fractions[1],s.gas.fractions[2],w_erg_per_h_to_ev(s.gas.w_erg_per_h)?];
        // Reevaluate converged implicit RHS directly; no subtraction of cumulative ledgers.
        let (res,stocks,rhs)=self.evaluate(&star,x,dt,ctr)?;
        let nh=self.n_h0_cm3/star.a.powi(3);let events=rhs.photo_events_cm3_s.map(|e|e*dt/nh);
        let mut record=vec![old.a,mid,to,dt,sn,su];record.extend(events);record.extend(rhs.rr_events_cm3_s.map(|e|e*dt/nh));record.extend(rhs.ci_events_cm3_s.map(|e|e*dt/nh));record.push(rhs.dr_events_cm3_s*dt/nh);record.extend(res);
        let lost=star.photons.iter().zip(&stocks).map(|(a,b)|a-b).sum::<f64>();
        record.push(lost-events.iter().sum::<f64>());
        let gap=stocks.iter().zip(&s.photons).map(|(a,b)|(a-b).abs()).sum::<f64>();
        if gap>1e-12*stocks.iter().sum::<f64>().max(1e-8){return Err(err("R139_REEVALUATION_STOCK"));}
        record.push(gap);
        self.r137_move(&mut s,to)?;if order>0{self.r138_compress(&mut s,edges,order,&mut audit)?;}
        self.validate(&s,1e-8)?;let (n1,u1)=self.residuals(&s)?;
        if (n1-n0).abs()>1e-10*s.ledgers.source_n.max(1.)||(u1-u0).abs()>1e-10*s.ledgers.source_u.max(1.){return Err(err("R139_LEDGER"));}
        s.rhs_evaluations=*ctr;Ok((s,record))
    }
}
