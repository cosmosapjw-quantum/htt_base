import json
def make():
    return {"schema":"htt.r135.stage_clock_decomposition/1","cases":["ZERO","SHEAR_HALF_PLUS","SHEAR_HALF_MINUS","SHEAR_PLUS","SHEAR_MINUS"],"gap_z_edges":[4,5,6,8,10,12,15,20],"replay_cases":["ZERO","SHEAR_PLUS","SHEAR_MINUS"],"replay_z":[18.,12.,8.,6.,4.5],"macro_steps_per_window":16,"local_subdivisions":[1,2,4,8],"local_refinement_z":6.,"clock_samples":1001,"families":["VII0","VIIh"],"m":[0,1,2],"levels":[12,20],"owner_q":[.005,.01],"transfer_directions":["chemistry","clock","interaction","combined"],"scope":"historical owner stage and clock comparison, fixed-background conditional collision import"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
