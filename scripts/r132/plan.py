import json
def make():
    return {"schema":"htt.r132.tv_regularity/1","families":["VII0","VIIh"],"m":[0,1,2],"bands":["full","high"],"levels":[8,16],"sets":["tv03","tv06","hat_box"],"amplitude":.03,"radii":[0.,.001,.005,.05],"finite_cases":[{"key":"VII0_m0","rho":.001},{"key":"VIIh_m2","rho":.005}],"finite_fractions":[.5,1.],
            "native":{"family":"VIIh","m":2,"k":.01,"a":.005,"eps":5e-5,"amplitude":.03,"radius":.05,"baseline_coeff":[0.,1.],"subspace":["shear_real","metric_real"],"shape":"TV06_anchored_hat16"},"base_steps":1600,"fine_steps":3200,"ell_max":8,"harmonic_lmax":8,"los_grid":[16,32],"scope":"endpoint-locked continuous relative nodal profiles, TV and box, finite-map global extrema"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
