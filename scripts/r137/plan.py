import json
from scripts.r137.source_lock import TAGS
def make():
    return {"schema":"htt.r137.multistep_spectral_owner/1","windows":list(TAGS),"endpoints":[16,64,256],"fixed_variants":["native","guard1","guard4","guard8","centroid_control","centroid_reconstruct"],"moving":[{"window":"ZERO_z6.0","steps":16,"time_split":1}],"time_refinement":[{"window":w,"variant":v,"split":2} for w in TAGS for v in ("native","guard4")]+[{"window":"ZERO_z6.0","variant":"guard4","split":4}],"macro_steps":256,"scope":"historical prescribed geometry, original source and chemistry, same-clock spectral and boundary reconstruction, controlled time refinement"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
