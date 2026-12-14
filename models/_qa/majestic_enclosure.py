import json, sys, run_master, enclosure
b = run_master.run(sys.argv[1])
names = ["01 | Architectural shell", "03 | Production wing", "04 | Soundstage and LED volume"]
objs = [o for n in names for o in b.data.collections[n].objects if o.type == "MESH" and not o.name.startswith("Lobby glazing") is False or o.type == "MESH"]
probes = {"forecourt": (14.5, -17.6), "lobby": (14.5, -11.2), "soundstage": (3, -8), "volume": (-3, -3.2),
          "staff corridor": (14.5, 0), "control room": (18.2, 0.0), "control room rear": (20.8, 6.5), "production studio": (9.5, 4.8),
          "north suite (x7-12, y9-15)": (9.6, 12.0), "support room (x17-22, y8-15)": (19.5, 11.5)}
res, src = enclosure.check(objs, (14.5, -11.2), probes, extent=((-24, -20), (24, 18)))
print(json.dumps(res, indent=1))
