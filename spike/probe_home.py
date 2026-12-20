"""S607 spike (throwaway): start a preview and leave it running to inspect the home."""
import os, sys, tempfile, json
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from regress_S345_triage_item_read import serve
tmp = Path(sys.argv[1]); tmp.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
print(json.dumps(serve(tmp, env)))
