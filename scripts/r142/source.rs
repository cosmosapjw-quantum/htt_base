// R142 scratch-only diagnostics and positive source table admission.
impl Driver {
    pub fn r142_source(&mut self,text:&str)->Result<(),ForwardError>{
        let p=self.source.spectral_cells.clone();
        let mut rows=Vec::new();
        for l in text.lines(){
            let x=l.split_whitespace().map(|v|v.parse::<f64>().map_err(|_|err("R142_SOURCE_PARSE"))).collect::<Result<Vec<_>,_>>()?;
            if x.len()!=4||x.iter().any(|v|!v.is_finite()){return Err(err("R142_SOURCE_PARSE"));}
            rows.push(x);
        }
        if rows.len()%p.len()!=0 || ![2,4].contains(&(rows.len()/p.len())){return Err(err("R142_SOURCE_COUNT"));}
        let q=rows.len()/p.len();let mut out=Vec::new();
        for (parent,r) in p.iter().zip(rows.chunks_exact(q)){
            let mut n=0.;let mut u=0.;
            for x in r{
                if !(parent.lower_ev<=x[0]&&x[0]<x[1]&&x[1]<=parent.upper_ev&&x[0]<=x[2]&&x[2]<=x[1]&&x[3]>0.){
                    return Err(err("R142_SOURCE_SUPPORT"));
                }
                let mut c=*parent;c.lower_ev=x[0];c.upper_ev=x[1];c.energy_ev=x[2];c.photon_fraction=x[3];out.push(c);
                n+=x[3];u+=x[2]*x[3];
            }
            if (n-parent.photon_fraction).abs()>5e-14*parent.photon_fraction||(u-parent.photon_fraction*parent.energy_ev).abs()>5e-14*parent.photon_fraction*parent.energy_ev{
                return Err(err("R142_SOURCE_NU"));
            }
        }
        self.source.spectral_cells=out;Ok(())
    }
    pub fn r142_crossings(&self)->[f64;6]{self.r142_cross}
    pub fn r142_scores(&self,s:&DriverState,other:&Driver,t:&DriverState,sc:&[f64])->Result<Vec<f64>,ForwardError>{
        if sc.len()!=13||sc.iter().any(|x|!x.is_finite()||*x<=0.)||s.a!=t.a{return Err(err("R142_SCORE_DOMAIN"));}
        let a=self.r139_mom(s);let b=other.r139_mom(t);if a.len()!=b.len(){return Err(err("R142_RAYS"));}
        let mut o=vec![0.;13];
        for j in 0..9 {for k in (j..a.len()).step_by(9){o[j]+=(a[k]-b[k]).abs();}o[j]/=sc[j];}
        for j in 0..3{o[9+j]=(s.gas.fractions[j]-t.gas.fractions[j]).abs()/sc[9+j];}
        o[12]=(w_erg_per_h_to_ev(s.gas.w_erg_per_h)?-w_erg_per_h_to_ev(t.gas.w_erg_per_h)?).abs()/sc[12];
        if o.iter().any(|v|!v.is_finite()){return Err(err("R142_SCORE_NONFINITE"));}Ok(o)
    }
}
