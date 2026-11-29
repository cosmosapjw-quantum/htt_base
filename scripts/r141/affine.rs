// Affine absorption: terminal stock and time-average over frozen physical coefficients.
fn r141_affine(a:f64,b:f64,z:f64)->Result<(f64,f64),ForwardError>{
    if !a.is_finite()||!b.is_finite()||!z.is_finite()||a<0.||b<0.||z<0.{
        return Err(err("R141_AFFINE_DOMAIN"));
    }
    let (p,q)=if z==0.{(1.,0.5)}else{
        let p=-(-z).exp_m1()/z;
        let q=if z<1e-3 {0.5+z*(-1./6.+z*(1./24.+z*(-1./120.+z*(1./720.-z/5040.))))}else{(1.-p)/z};
        (p,q)
    };
    let n=a*(-z).exp()+b*p;let m=a*p+b*q;
    if n<0.||m<0.{return Err(err("R141_AFFINE_POSITIVITY"));}
    Ok((f(n)?,f(m)?))
}
