"""Log a synthetic trace and show the top supporting passage."""
import json
import sys
from demo import DATA, run

case = next(q for q in DATA["questions"] if q["id"] == sys.argv[1])
trace = run(case["query"])
print(json.dumps(trace, indent=2))
if trace["ranked"]:
    print(DATA["docs"][trace["ranked"][0]])
