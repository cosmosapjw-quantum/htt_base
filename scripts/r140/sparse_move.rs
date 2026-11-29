// Exact occupied-ray transport with only final union grid; historical owner physics.
impl Driver {
    pub fn r140_move(&mut self,s:&mut DriverState,to:f64)->Result<(),ForwardError>{
        let old=&self.energies;let ne=old.len();let nr=self.source.angular_cells.len();
        let lo=old[0];let hi=old[ne-1];let mut g=vec![lo,hi];
        let mut packets:Vec<(usize,f64,f64)>=Vec::new();
        let g0=self.background.point_at_scale(s.a)?.geometry()?;
        let g1=self.background.point_at_scale(to)?.geometry()?;
        for k in 0..nr{
            let local=self.ray(k,s.a)?;let ratio=local.pullback(&g0,&g1)?.energy_ev/local.energy_ev;
            if !(ratio>0.&&ratio<=1.){return Err(err("R140_RED_SHIFT"));}
            for i in 0..ne{
                let n=s.photons[k*ne+i];if n==0.{continue;}
                let e=old[i]*ratio;
                if !n.is_finite()||n<0.||!e.is_finite()||e<=0.||e>hi{return Err(err("R140_STOCK_DOMAIN"));}
                let (bn,bu)=if e<lo{(n,n*e)}else{g.push(e);packets.push((k,e,n));(0.,0.)};
                s.ledgers.boundary_n+=bn;s.ledgers.boundary_u+=bu;
                s.ledgers.photon_work+=n*(old[i]-e);
            }
        }
        Self::r137_sort(&mut g);let m=g.len();let mut stocks=vec![0.;nr*m];
        for (k,e,n) in packets{let i=g.binary_search_by(|v|v.total_cmp(&e)).map_err(|_|err("R140_ATOM"))?;stocks[k*m+i]+=n;}
        let old_w=w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;
        s.gas=s.gas.adiabatic_to(s.a,to)?;
        s.ledgers.thermal_work+=old_w-w_erg_per_h_to_ev(s.gas.w_erg_per_h)?;
        s.a=to;
        let eos=s.gas.eos(self.n_h0_cm3/to.powi(3),self.n_he0_cm3/to.powi(3))?;
        AxbiProvider.rates(eos.temperature_k)?;
        self.r137_set(s,g,stocks)?;
        Ok(())
    }
}
