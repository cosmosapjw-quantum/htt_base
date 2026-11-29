// Research-only survival-weighted redshift centroid and two-slab optical ablations.
fn r143_phi(z:f64)->f64{if z==0.{1.}else{-(-z).exp_m1()/z}}
fn r143_ratio(z:f64,eta:f64)->Result<f64,ForwardError>{
    if z<0.||eta<0.||!z.is_finite()||!eta.is_finite(){return Err(err("R143_RATIO_DOMAIN"));}
    let r=r143_phi(z+eta)/r143_phi(z);
    if !r.is_finite()||r<(-eta).exp()-2e-15||r>1.+2e-15{return Err(err("R143_RATIO_RANGE"));}
    Ok(r.min(1.))
}
fn r143_slab(a:f64,b:[f64;2],z:f64,d:[f64;2])->Result<(f64,f64),ForwardError>{
    let(n,m)=r141_affine(a,b[0],z*d[0]/2.)?;
    let(e,m2)=r141_affine(n,b[1],z*d[1]/2.)?;
    Ok((e,f((d[0]*m+d[1]*m2)/2.)?))
}
impl Driver {
    pub fn r143_set_mode(&mut self,mode:u8){assert!(mode<=3);self.r143_mode=mode;}
    fn r143_prepare(&mut self,s:&mut DriverState,a0:f64,to:f64,dt:f64)->Result<(f64,f64),ForwardError>{
        let m=s.a;let aq=[(a0*m).sqrt(),(m*to).sqrt()];
        self.r143_density=aq.map(|a|(m/a).powi(3));
        let mut b0=s.clone();let mut b1=s.clone();
        b0.a=aq[0];b1.a=aq[1];
        b0.photons.fill(0.);b1.photons.fill(0.);
        b0.ledgers=Ledgers::default();b1.ledgers=Ledgers::default();
        self.inject(&mut b0,dt/2.)?;self.inject(&mut b1,dt/2.)?;
        if b0.ledgers.boundary_n!=0.||b1.ledgers.boundary_n!=0.{return Err(err("R143_SOURCE_BOUNDARY"));}
        let sn=b0.ledgers.source_n+b1.ledgers.source_n;let su=b0.ledgers.source_u+b1.ledgers.source_u;
        s.ledgers.source_n+=sn;s.ledgers.source_u+=su;
        let mut active=Vec::new();let mut split=Vec::new();
        for (j,pre) in s.photons.iter_mut().enumerate(){
            let b=[b0.photons[j],b1.photons[j]];let sum=b[0]+b[1];
            if *pre!=0.||sum!=0.{active.push((j,*pre,sum));split.push(b);}
            *pre+=sum;
        }
        self.r141_active=Some(active);self.r143_split=split;
        Ok((sn,su))
    }
    fn r143_age_move(&mut self,s:&mut DriverState,star:&DriverState,a0:f64,to:f64,dt:f64)->Result<(),ForwardError>{
        let old=&self.energies;let ne=old.len();let nr=self.source.angular_cells.len();
        let lo=old[0];let hi=old[ne-1];let mut g=vec![lo,hi];let mut packets=Vec::new();
        let ga=self.background.point_at_scale(a0)?.geometry()?;
        let gm=self.background.point_at_scale(s.a)?.geometry()?;
        let ge=self.background.point_at_scale(to)?.geometry()?;
        let nh=self.n_h0_cm3/s.a.powi(3);let nhe=self.n_he0_cm3/s.a.powi(3);
        let gas:[f64;3]=std::array::from_fn(|i|(s.gas.fractions[i]+star.gas.fractions[i])*0.5);
        let [x,y,z]=gas;let ab=[nh*(1.-x),nhe*(1.-y-z),nhe*y];
        let c=HHeModel::controlled_fixture();
        let mut ratios=Vec::new();
        for k in 0..nr{
            let a=self.ray(k,a0)?;let m=self.ray(k,s.a)?;
            let r0=a.pullback(&ga,&gm)?.energy_ev/a.energy_ev;
            let r1=m.pullback(&gm,&ge)?.energy_ev/m.energy_ev;
            if !(r0>0.&&r0<=1.&&r1>0.&&r1<=1.){return Err(err("R143_RED_SHIFT"));}
            ratios.push((r0,r1));
        }
        let active=self.r141_active.as_ref().ok_or(err("R143_ACTIVE"))?;
        for (idx,&(j,pre,birth)) in active.iter().enumerate(){
            let k=j/ne;let i=j%ne;let e=old[i];let(r0,r1)=ratios[k];
            let z=dt*c.c_cm_s*(0..3).map(|q|ab[q]*self.signature[i][q]).sum::<f64>();
            let(mut mass,ratio)=if self.r143_mode==3{
                let b=self.r143_split[idx];let z1=z*self.r143_density[0]/2.;let z2=z*self.r143_density[1]/2.;
                ([pre*(-z1).exp()*(-z2).exp(),b[0]*r143_phi(z1)*(-z2).exp(),b[1]*r143_phi(z2)],
                 [r1,r1*r143_ratio(z1,-r0.ln())?,r143_ratio(z2,-r1.ln())?])
            }else{
                ([pre*(-z).exp(),birth*r143_phi(z),0.],[r1,r143_ratio(z,-r0.ln()-r1.ln())?,1.])
            };
            let n=s.photons[j];let sum=mass.iter().sum::<f64>();
            if (sum-n).abs()>2e-13*n.max(sum).max(f64::MIN_POSITIVE){return Err(err("R143_COHORT_BALANCE"));}
            // Recover represented stock exactly to roundoff, without changing its physical total.
            let im=(0..3).max_by(|&a,&b|mass[a].total_cmp(&mass[b])).unwrap();mass[im]+=n-sum;
            for q in 0..3{
                let n=mass[q];if n==0.{continue;}
                let en=e*ratio[q];
                if !(n.is_finite()&&n>0.&&en.is_finite()&&en>0.&&en<=hi){return Err(err("R143_COHORT_DOMAIN"));}
                for (j,t) in [13.6,24.59,54.42].into_iter().enumerate(){if e>=t&&en<t{self.r142_cross[j]+=1.;self.r142_cross[j+3]+=n;}}
                if en<lo{s.ledgers.boundary_n+=n;s.ledgers.boundary_u+=n*en;}else{g.push(en);packets.push((k,en,n));}
                s.ledgers.photon_work+=n*(e-en);
            }
        }
        Self::r137_sort(&mut g);let m=g.len();let mut stocks=vec![0.;nr*m];
        for(k,e,n) in packets{let j=g.binary_search_by(|v|v.total_cmp(&e)).map_err(|_|err("R143_ATOM"))?;stocks[k*m+j]+=n;}
        let old_w=w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;s.gas=s.gas.adiabatic_to(s.a,to)?;
        s.ledgers.thermal_work+=old_w-w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;s.a=to;
        let eos=s.gas.eos(self.n_h0_cm3/to.powi(3),self.n_he0_cm3/to.powi(3))?;AxbiProvider.rates(eos.temperature_k)?;
        self.r137_set(s,g,stocks)
    }
}
