"""Exact source-boundary transformations for scratch-only R141 native candidate."""
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("patch count "+str(s.count(a))+" for "+repr(a[:100]))
    return s.replace(a,b,1)
def driver_patch(s,method):
    if method=="be":
        a="        for (j, &nstar) in old.photons.iter().enumerate() {\n"
        return once(s,a,a+"            if nstar == 0.0 { stocks.push(0.0); continue; }\n")
    if method!="exp":raise ValueError(method)
    s=once(s,"    initial_energy: f64,\n","    initial_energy: f64,\n    r141_active: Option<Vec<(usize,f64,f64)>>,\n")
    s=once(s,"            initial_energy: 0.0,\n","            initial_energy: 0.0,\n            r141_active: None,\n")
    # endpoint gas is explicitly validated; chemistry uses midpoint gas
    a="""        let gas = IgmGasState::new(
            [unknown[0], unknown[1], unknown[2]],
            w_ev_per_h_to_erg(unknown[3])?,
        )?;"""
    b="""        let _endpoint = IgmGasState::new(
            [unknown[0], unknown[1], unknown[2]],
            w_ev_per_h_to_erg(unknown[3])?,
        )?;
        let gas = IgmGasState::new(
            std::array::from_fn(|i| (unknown[i]+old.gas.fractions[i])*0.5),
            w_ev_per_h_to_erg((unknown[3]+w_erg_per_h_to_ev(old.gas.w_erg_per_h)?)*0.5)?,
        )?;"""
    s=once(s,a,b)
    s=once(s,"        let mut stocks = Vec::with_capacity(old.photons.len());\n","        let mut stocks = vec![0.0; old.photons.len()];\n")
    s=once(s,"        for (j, &nstar) in old.photons.iter().enumerate() {\n","        for &(j, pre, birth) in self.r141_active.as_ref().ok_or(err(\"R141_NO_ACTIVE_BIRTHS\"))?.iter() {\n")
    a="""            let n = f(nstar / (1.0 + dt * c.c_cm_s * opacity))?;
            stocks.push(n);"""
    b="""            let z = dt * c.c_cm_s * opacity;
            let (n_end,n) = r141_affine(pre,birth,z)?;
            stocks[j] = n_end;"""
    return once(s,a,b)
def stage_patch(s,method):
    if s.count("self.r137_move(")!=2:raise ValueError("stage move count")
    s=s.replace("self.r137_move(","self.r140_move(")
    if method=="be":return s
    a="        self.inject(&mut s,dt)?;\n"
    b="""        let mut born=s.clone();
        born.photons.fill(0.0);
        self.inject(&mut born,dt)?;
        let mut active=Vec::new();
        for (j,(pre,birth)) in s.photons.iter_mut().zip(born.photons.iter()).enumerate(){
            if *pre!=0.0 || *birth!=0.0 {active.push((j,*pre,*birth));}
            *pre+=*birth;
        }
        s.ledgers=born.ledgers;
        self.r141_active=Some(active);
"""
    s=once(s,a,b)
    # re-evaluation uses same birth list, then discard
    s=once(s,"        self.r140_move(&mut s,to)?;","        self.r141_active=None;\n        self.r140_move(&mut s,to)?;")
    return s
