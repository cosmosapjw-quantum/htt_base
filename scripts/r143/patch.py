"""Exact scratch-only modifications of R141/R142 native paths."""
from scripts.r141.patch import once
def driver(s):
    s=once(s,"    initial_energy: f64,\n","    initial_energy: f64,\n    r143_mode: u8,\n    r143_split: Vec<[f64;2]>,\n    r143_density: [f64;2],\n")
    s=once(s,"            initial_energy: 0.0,\n","            initial_energy: 0.0,\n            r143_mode: 0,\n            r143_split: Vec::new(),\n            r143_density: [1.;2],\n")
    s=once(s,'        for &(j, pre, birth) in self.r141_active.as_ref().ok_or(err("R141_NO_ACTIVE_BIRTHS"))?.iter() {','        for (idx,&(j, pre, birth)) in self.r141_active.as_ref().ok_or(err("R141_NO_ACTIVE_BIRTHS"))?.iter().enumerate() {')
    s=once(s,"            let (n_end,n) = r141_affine(pre,birth,z)?;","            let (n_end,n) = if self.r143_mode>=2 {r143_slab(pre,self.r143_split[idx],z,self.r143_density)?} else {r141_affine(pre,birth,z)?};")
    return s
def stage(s):
    a=s.index("        let rate=self.source.at_redshift")
    b=s.index("        let star=s.clone();")
    original=s[a:b]
    s=s[:a]+"        let (sn,su)=if self.r143_mode>=2 {self.r143_prepare(&mut s,old.a,to,dt)?} else {\n"+original+"            (sn,su)\n        };\n"+s[b:]
    return once(s,"        self.r141_active=None;\n        self.r140_move(&mut s,to)?;","        if self.r143_mode%2==1 {self.r143_age_move(&mut s,&star,old.a,to,dt)?;} else {self.r140_move(&mut s,to)?;}\n        self.r141_active=None;self.r143_split.clear();")
