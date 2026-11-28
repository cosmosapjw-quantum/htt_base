import json
def make():
    return {"schema":"htt.r134.owner_kinetic_bridge/1","families":["VII0","VIIh"],"m":[0,1,2],"levels":[12,20],"owner_q":[0.,.005,-.005,.01,-.01],"radii":[0.,.001,.005],"fixed_depth_taper_fraction":.1,"native":{"family":"VIIh","m":2,"k":.01,"a":.005,"eps":5e-5,"subspace":["metric_real"],"history_cases":["baseline","native_minus","native_plus","conditional_even"]},"base_steps":1600,"fine_steps":3200,"ell_max":8,"harmonic_lmax":8,"los_grid":[16,32],"scope":"actual historical source chemistry/stock and fixed-clock opacity response, not coupled autonomous owner"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
