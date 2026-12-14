"""Route obstruction check for Living Water: anchors and route copied from the generator's nav block."""
import ast, json, re, sys, run_master, geomqa
src = sys.argv[1]
text = open(src).read()
anchors = ast.literal_eval(re.search(r'"anchors": (\{.*?\}),\n    "route"', text, re.S).group(1))
route = ast.literal_eval(re.search(r'"route": (\[.*?\]),\n', text, re.S).group(1))
b = run_master.run(src)
arch = [o for o in b.data.collections["01 | Limestone and oak pavilion"].objects]
pts = [(anchors[k][0], -anchors[k][2], anchors[k][1]) for k in route]
print(json.dumps(geomqa.route_blocks({"south-to-east": pts}, arch)))
