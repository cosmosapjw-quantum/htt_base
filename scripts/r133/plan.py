import json
def make():
    return {"schema":"htt.r133.clock_rate_jet/1","families":["VII0","VIIh"],"m":[0,1,2],"bands":["full","high"],"sets":["uniform","epoch","rec","rei"],"TV_budget":.06,"radii":[0.,.005,.05],"finite_cases":[{"key":"VII0_m0","rho":.005},{"key":"VIIh_m2","rho":.005}],"finite_fractions":[.5,1.],"native":{"family":"VIIh","m":2,"k":.01,"a":.005,"eps":5e-5,"amplitude":.03,"radius":.05,"baseline_coeff":[0.,1.],"subspace":["shear_real","metric_real"],"shape":"epoch_rate_caps"},"base_steps":1600,"fine_steps":3200,"ell_max":8,"harmonic_lmax":8,"los_grid":[16,32],"scope":"finite relative source-clock rate constraints and second-order directional opacity jets"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
