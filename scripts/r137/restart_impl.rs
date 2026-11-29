// Scratch-only wrapper around exact historical AX08 owner.
// Physics, implicit chemical_stage, geometry_map and inject remain unchanged.
impl Driver {
    fn r137_signature(e:&[f64])->Result<Vec<[f64;3]>,ForwardError>{
        let p=AtomicProvider::reference();
        e.iter().map(|&x|Ok([p.cross_section(Absorber::HI,x)?,p.cross_section(Absorber::HeI,x)?,p.cross_section(Absorber::HeII,x)?])).collect()
    }
    fn r137_sort(e:&mut Vec<f64>){e.sort_by(f64::total_cmp);e.dedup_by(|a,b|*a==*b);}
    fn r137_set(&mut self,s:&mut DriverState,e:Vec<f64>,n:Vec<f64>)->Result<(),ForwardError>{
        if e.len()<2 || e.windows(2).any(|x|x[1]<=x[0]) || e.iter().any(|x|!x.is_finite()) ||
           e[0]!=self.energies[0] || e[e.len()-1]!=self.energies[self.energies.len()-1] ||
           n.len()!=e.len()*self.source.angular_cells.len() || n.iter().any(|v|!v.is_finite()||*v<0.){
            return Err(err("R137_GRID_DOMAIN"));
        }
        self.signature=Self::r137_signature(&e)?;self.energies=e;s.photons=n;Ok(())
    }
    fn r137_ray_moments(&self,s:&DriverState)->Vec<f64>{
        let ne=self.energies.len();let mut out=Vec::new();
        for a in s.photons.chunks_exact(ne){
            out.push(a.iter().sum::<f64>());
            out.push(a.iter().zip(&self.energies).map(|(n,e)|n*e).sum::<f64>());
        }out
    }
    pub fn r137_initialize(&mut self,s:&mut DriverState,e:Vec<f64>,n:Vec<f64>)->Result<f64,ForwardError>{
        let before=self.r137_ray_moments(s);self.r137_set(s,e,n)?;
        let after=self.r137_ray_moments(s);
        let mut maxerr:f64=0.;
        for (a,b) in before.iter().zip(&after){maxerr=maxerr.max((a-b).abs());if (a-b).abs()>1e-12*a.abs().max(1.){return Err(err("R137_INITIAL_NU"));}}
        self.validate(s,1e-8)?;Ok(maxerr)
    }
    fn r137_exact_regrid(&mut self,s:&mut DriverState,mut grid:Vec<f64>)->Result<(),ForwardError>{
        Self::r137_sort(&mut grid);
        let ne=self.energies.len();let nr=self.source.angular_cells.len();
        let mut out=vec![0.;grid.len()*nr];
        for k in 0..nr{for i in 0..ne{
            let x=s.photons[k*ne+i];if x==0.{continue;}
            let j=grid.binary_search_by(|e|e.total_cmp(&self.energies[i])).map_err(|_|err("R137_LOST_ATOM"))?;
            out[k*grid.len()+j]+=x;
        }}
        self.r137_set(s,grid,out)
    }
    fn r137_compact(&mut self,s:&mut DriverState)->Result<(),ForwardError>{
        let ne=self.energies.len();let nr=self.source.angular_cells.len();
        let mut g=vec![self.energies[0],self.energies[ne-1]];
        for i in 0..ne{if (0..nr).any(|k|s.photons[k*ne+i]!=0.){g.push(self.energies[i]);}}
        self.r137_exact_regrid(s,g)
    }
    fn r137_move(&mut self,s:&mut DriverState,to:f64)->Result<(),ForwardError>{
        let old=self.energies.clone();let ne=old.len();let nr=self.source.angular_cells.len();
        let g0=self.background.point_at_scale(s.a)?.geometry()?;
        let g1=self.background.point_at_scale(to)?.geometry()?;
        let mut grid=old.clone();let mut packets=Vec::new();
        for k in 0..nr{
            let l=self.ray(k,s.a)?;let r=l.pullback(&g0,&g1)?.energy_ev/l.energy_ev;
            if !(r>0.&&r<=1.){return Err(err("R137_RED_SHIFT"));}
            for i in 0..ne{
                let n=s.photons[k*ne+i];if n==0.{continue;}
                let z=old[i]*r;
                if z>=old[0]{grid.push(z);packets.push((k,z,n));}
            }
        }
        self.r137_exact_regrid(s,grid)?;
        let mut expect=vec![0.;s.photons.len()];
        let m=self.energies.len();
        for (k,z,n) in packets{
            let j=self.energies.binary_search_by(|e|e.total_cmp(&z)).map_err(|_|err("R137_SHIFTED_ATOM"))?;
            expect[k*m+j]+=n;
        }
        self.geometry_map(s,to)?;
        // All supported redshifted point masses have an exact node.
        if expect!=s.photons{return Err(err("R137_MOVING_PROJECTION"));}
        self.r137_compact(s)?;
        Ok(())
    }
    fn r137_tentative_moving(&mut self,old:&DriverState,to:f64,counter:&mut usize)->Result<DriverState,ForwardError>{
        let (n0,u0)=self.residuals(old)?;
        let mut s=old.clone();let mid=(old.a*to).sqrt();
        let dt=self.background.point_at_scale(to)?.time_s-self.background.point_at_scale(old.a)?.time_s;
        self.r137_move(&mut s,mid)?;
        let mut g=self.energies.clone();
        g.extend(self.source.spectral_cells.iter().map(|c|c.energy_ev));
        self.r137_exact_regrid(&mut s,g)?;
        self.inject(&mut s,dt)?;
        self.chemical_stage(&mut s,dt,counter)?;
        self.r137_move(&mut s,to)?;
        self.validate(&s,1e-8)?;
        let (n1,u1)=self.residuals(&s)?;
        if (n1-n0).abs()>1e-10*s.ledgers.source_n.max(1.) || (u1-u0).abs()>1e-10*s.ledgers.source_u.max(1.){
            return Err(err("R137_MOVING_LEDGER"));
        }
        Ok(s)
    }
    pub fn r137_macro(&mut self,old:&DriverState,to:f64,split:usize,moving:bool)->Result<DriverState,ForwardError>{
        if ![1,2,4].contains(&split) || !(to>old.a){return Err(err("R137_STEP_DOMAIN"));}
        let mut ends=vec![old.a,to];
        // Recursive geometric subdivisions ensure original midpoint at split=1.
        for _ in 0..(split.trailing_zeros()+1){
            let mut v=Vec::new();
            for x in ends.windows(2){v.push(x[0]);v.push((x[0]*x[1]).sqrt());}
            v.push(to);ends=v;
        }
        let mut s=old.clone();let mut c=old.rhs_evaluations;
        for &a in &ends[1..]{
            s=if moving{self.r137_tentative_moving(&s,a,&mut c)?}else{self.tentative(&s,a,&mut c)?};
        }
        s.rhs_evaluations=c;
        Ok(s)
    }
    pub fn r137_row(&self,s:&DriverState)->Result<Vec<f64>,ForwardError>{
        let p=self.background.point_at_scale(s.a)?;
        let t=s.gas.eos(self.n_h0_cm3/s.a.powi(3),self.n_he0_cm3/s.a.powi(3))?.temperature_k;
        let (n,u)=self.photon_inventory(s);let (rn,ru)=self.residuals(s)?;
        let mom=self.moments(s)?;let ne=self.energies.len();
        let mut cs=[0.;3];
        for (i,&stock) in s.photons.iter().enumerate(){for k in 0..3{cs[k]+=stock*self.signature[i%ne][k];}}
        let mut row=vec![s.a,p.time_s,p.h_per_s,s.gas.fractions[0],s.gas.fractions[1],s.gas.fractions[2],t,n,u,
            rn,ru,mom[0],mom[1],mom[2],s.photons.iter().copied().fold(f64::INFINITY,f64::min),s.max_newton_residual,
            s.rhs_evaluations as f64,ne as f64,w_erg_per_h_to_ev(s.gas.w_erg_per_h)?];
        row.extend(cs);row.extend(ledger_values(&s.ledgers));row.extend(self.r137_ray_moments(s));Ok(row)
    }
}
