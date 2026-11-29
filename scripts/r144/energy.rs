// R144 guarded coupled photon number/energy and event heat. Frozen cross sections.
#[derive(Clone, Copy, Debug)]
struct R144Event {n:f64,m:f64,u:f64,v:f64,w:f64,corrected:bool}
fn r144_event(a:f64,b:[f64;2],z:f64,d:[f64;2],e:f64,r:[f64;2],lo:f64,hi:f64)->Result<R144Event,ForwardError>{
    let z1=z*d[0]/2.;let z2=z*d[1]/2.;
    let(n1,m1)=r141_affine(a,b[0],z1)?;let(n,m2)=r141_affine(n1,b[1],z2)?;
    let m=f((d[0]*m1+d[1]*m2)/2.)?;
    let emin=e*r[1];let emax=e/r[0];
    if emin<lo||emax>hi||[13.6,24.59,54.42].iter().any(|t|emin<*t&&*t<=emax){
        return Ok(R144Event{n,m,u:m,v:n*r[1],w:n*(1.-r[1]),corrected:false});
    }
    let h1=-r[0].ln();let h2=-r[1].ln();
    let(v1,u1)=r141_affine(a/r[0],b[0],z1+h1)?;
    let(v,u2)=r141_affine(v1,b[1],z2+h2)?;
    let u=f((d[0]*u1+d[1]*u2)/2.)?;
    let w=f(h1*u1+h2*u2-a*h1.exp_m1())?;
    // Pure pre-existing photons have one age; their exact end ratio is r[1].
    // Independent subnormal rounding of n and v cannot validate that ratio.
    // Use the analytic moment relation only in this identified representation regime.
    let pure_sub=b[0]==0.&&b[1]==0.&&n<f64::MIN_POSITIVE;
    let v=if pure_sub {n*r[1]} else {v};
    if !pure_sub&&n>0.&&(v/n<r[1]-3e-13||v/n>1.+3e-13){return Err(err("R144_SURVIVOR_ENVELOPE"));}
    if n==0.&&v!=0.{return Err(err("R144_UNDERFLOW"));}
    let gap=(a+b[0]+b[1]-v-z*u-w).abs();
    if gap>3e-13*(a+b[0]+b[1]).max(f64::MIN_POSITIVE){return Err(err("R144_ENERGY_IDENTITY"));}
    Ok(R144Event{n,m,u,v,w,corrected:true})
}
impl Driver {
    fn r144_prepare_geometry(&mut self,a0:f64,mid:f64,to:f64)->Result<(),ForwardError>{
        let ga=self.background.point_at_scale(a0)?.geometry()?;
        let gm=self.background.point_at_scale(mid)?.geometry()?;
        let ge=self.background.point_at_scale(to)?.geometry()?;
        let mut ratios=Vec::new();
        for k in 0..self.source.angular_cells.len(){
            let a=self.ray(k,a0)?;let m=self.ray(k,mid)?;
            let r0=a.pullback(&ga,&gm)?.energy_ev/a.energy_ev;
            let r1=m.pullback(&gm,&ge)?.energy_ev/m.energy_ev;
            if !(r0>0.&&r0<=1.&&r1>0.&&r1<=1.){return Err(err("R144_RED_SHIFT"));}
            ratios.push([r0,r1]);
        }
        self.r144_ratios=ratios;Ok(())
    }
    fn r144_for_atom(&self,idx:usize,j:usize,pre:f64,z:f64)->Result<R144Event,ForwardError>{
        let ne=self.energies.len();
        r144_event(pre,self.r143_split[idx],z,self.r143_density,self.energies[j%ne],self.r144_ratios[j/ne],self.energies[0],self.energies[ne-1])
    }
    pub fn r144_diagnostics(&self)->[f64;8]{self.r144_diag}
    fn r144_energy_move(&mut self,s:&mut DriverState,star:&DriverState,to:f64,dt:f64)->Result<(),ForwardError>{
        let ne=self.energies.len();let nr=self.source.angular_cells.len();
        let lo=self.energies[0];let hi=self.energies[ne-1];let mut g=vec![lo,hi];let mut packets=Vec::new();
        let nh=self.n_h0_cm3/s.a.powi(3);let nhe=self.n_he0_cm3/s.a.powi(3);
        let gas:[f64;3]=std::array::from_fn(|i|(s.gas.fractions[i]+star.gas.fractions[i])*0.5);
        let [x,y,z]=gas;let ab=[nh*(1.-x),nhe*(1.-y-z),nhe*y];let c=HHeModel::controlled_fixture();
        let active=self.r141_active.as_ref().ok_or(err("R144_ACTIVE"))?;
        for(idx,&(j,pre,birth))in active.iter().enumerate(){
            let k=j/ne;let i=j%ne;let e=self.energies[i];
            let z=dt*c.c_cm_s*(0..3).map(|q|ab[q]*self.signature[i][q]).sum::<f64>();
            let a=self.r144_for_atom(idx,j,pre,z)?;
            let n=s.photons[j];
            if (n-a.n).abs()>2e-13*n.max(a.n).max(f64::MIN_POSITIVE){return Err(err("R144_STOCK_REPLAY"));}
            // Diagnostics: accepted atom visits, direct absorbed N, heat delta, work, energy residual.
            let q=if a.corrected{0}else{1};
            self.r144_diag[q]+=1.;self.r144_diag[q+2]+=z*a.m;
            self.r144_diag[4]+=e*z*(a.u-a.m);
            self.r144_diag[5]+=e*a.w;
            self.r144_diag[6]=self.r144_diag[6].max((e*(pre+birth-a.v-z*a.u-a.w)).abs());
            self.r144_diag[7]+=e*z*a.u;
            s.ledgers.photon_work+=e*a.w;
            if n==0.{continue;}
            let pure_sub=birth==0.&&n<f64::MIN_POSITIVE;
            let en=if a.corrected&&!pure_sub {e*(a.v/a.n)} else {e*self.r144_ratios[k][1]};
            if !(en.is_finite()&&en>0.&&en<=hi&&n.is_finite()&&n>0.){return Err(err("R144_COHORT_DOMAIN"));}
            for (j,t) in [13.6,24.59,54.42].into_iter().enumerate(){if e>=t&&en<t{self.r142_cross[j]+=1.;self.r142_cross[j+3]+=n;}}
            if en<lo{s.ledgers.boundary_n+=n;s.ledgers.boundary_u+=n*en;}else{g.push(en);packets.push((k,en,n));}
        }
        Self::r137_sort(&mut g);let m=g.len();let mut stocks=vec![0.;nr*m];
        for(k,e,n) in packets{let j=g.binary_search_by(|v|v.total_cmp(&e)).map_err(|_|err("R144_ATOM"))?;stocks[k*m+j]+=n;}
        let old_w=w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;s.gas=s.gas.adiabatic_to(s.a,to)?;
        s.ledgers.thermal_work+=old_w-w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;s.a=to;
        let eos=s.gas.eos(self.n_h0_cm3/to.powi(3),self.n_he0_cm3/to.powi(3))?;AxbiProvider.rates(eos.temperature_k)?;
        self.r137_set(s,g,stocks)
    }
}
