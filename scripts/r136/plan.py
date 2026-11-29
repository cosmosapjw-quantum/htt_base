import json
def make():
    return {"schema":"htt.r136.threshold_remap/1","replay_cases":["ZERO","SHEAR_PLUS","SHEAR_MINUS"],"replay_z":[18.,12.,8.,6.,4.5],"macro_steps_per_window":16,"thresholds_ev":[13.6,24.59,54.42],"grid_subdivisions":[1,2,4,8],"guard_grid_subdivisions":4,"geometry_submaps":[1,2,4,8],"chemistry_variants":["native","refined4","guard4","moving"],"selected_stage":"first half-stage per each window","scope":"historical fixed-energy maps and controlled local chemistry, not new owner trajectory"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
