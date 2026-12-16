"""Call each tool directly, without any LLM.  python tests/test_tools.py [case_id]"""
import json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from agent.config import Config
from agent.tools import Toolbox

tb = Toolbox(Config())
case = sys.argv[1] if len(sys.argv) > 1 else tb.cases.case_id.iloc[0]
show = lambda name, r: print(f"\n== {name}\n" + json.dumps(r["items"][:3], indent=1)[:1500])
show("inspect_traffic", tb.inspect_traffic(case))
det = tb.run_detector(case); show("run_detector", det)
d = det["items"][0]
show("explain_prediction", tb.explain_prediction(d["top_record_id"], d["predicted_class"]))
show("retrieve_knowledge", tb.retrieve_knowledge(f"{d['predicted_class']} attack conn_state"))
