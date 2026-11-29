import json
from scripts.r138.source_lock import TAGS
def make():
    return {"schema":"htt.r138.conservative_packet/1","windows":list(TAGS),"variants":["native","guard4","guard8","packet4_one","packet4_two","packet8_two"],
      "moving":[{"window":"ZERO_"+ep,"variant":"moving","steps":32,"split":1,"source_split":1,"adaptive":False} for ep in ("early","late")],
      "refinements":[{"window":"ZERO_"+ep,"variant":v,"steps":n,"split":s,"source_split":q,"adaptive":False} for ep,n in (("early",1024),("late",256)) for v,s,q in (("guard4",2,1),("packet4_two",2,1),("packet4_two",1,2),("packet4_two",1,4),("guard4",1,2))],
      "adaptive":[{"window":"ZERO_"+ep,"variant":v,"steps":128,"split":1,"source_split":1,"adaptive":True} for ep in ("early","late") for v in ("native","guard4")],
      "scope":"same prescribed AX08 geometry, actual IC/history, source quadrature and compression separated"}
if __name__=="__main__":print(json.dumps(make(),indent=2,allow_nan=False))
