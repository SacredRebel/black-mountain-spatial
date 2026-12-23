from detailing import *
from routes import verify
from pathlib import Path
for id in ['L63-SG-01','L63-SA-01']:
 M,D=model(id);verify(M,D,Path('models')/id)
