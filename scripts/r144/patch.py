"""Exact scratch patch of R143's four-mode native owner."""
from scripts.r141.patch import once
def driver(s):
    s=once(s,"    initial_energy: f64,\n","    initial_energy: f64,\n    r144_ratios: Vec<[f64;2]>,\n    r144_diag: [f64;8],\n")
    s=once(s,"            initial_energy: 0.0,\n","            initial_energy: 0.0,\n            r144_ratios: Vec::new(),\n            r144_diag: [0.;8],\n")
    s=once(s,"            let (n_end,n) = if self.r143_mode>=2 {r143_slab(pre,self.r143_split[idx],z,self.r143_density)?} else {r141_affine(pre,birth,z)?};",
    "            let (n_end,n,u) = if self.r143_mode==4 {let a=self.r144_for_atom(idx,j,pre,z)?;(a.n,a.m,a.u)} else {let (a,b)=if self.r143_mode>=2 {r143_slab(pre,self.r143_split[idx],z,self.r143_density)?} else {r141_affine(pre,birth,z)?};(a,b,b)};")
    old="""                    photo.heat_erg_per_absorber_s[k] +=
                        rate * (self.energies[i] - c.threshold_ev[k]) * c.ev_erg;"""
    new="""                    if self.r143_mode==4 {
                        let e=self.energies[i];
                        let excess=(e-c.threshold_ev[k])*n+e*(u-n);
                        if excess<0.||!excess.is_finite(){return Err(err("R144_HEAT_DOMAIN"));}
                        photo.heat_erg_per_absorber_s[k]+=c.c_cm_s*nh*self.signature[i][k]*excess*c.ev_erg;
                    } else {
                        photo.heat_erg_per_absorber_s[k] +=
                            rate * (self.energies[i] - c.threshold_ev[k]) * c.ev_erg;
                    }"""
    return once(s,old,new)
def stage(s):
    s=once(s,"        let star=s.clone();","        if self.r143_mode==4{self.r144_prepare_geometry(old.a,s.a,to)?;}\n        let star=s.clone();")
    return once(s,"        if self.r143_mode%2==1 {self.r143_age_move(&mut s,&star,old.a,to,dt)?;} else {self.r140_move(&mut s,to)?;}","        if self.r143_mode==4 {self.r144_energy_move(&mut s,&star,to,dt)?;} else if self.r143_mode%2==1 {self.r143_age_move(&mut s,&star,old.a,to,dt)?;} else {self.r140_move(&mut s,to)?;}")
