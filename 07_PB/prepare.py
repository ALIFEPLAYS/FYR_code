"""Create a private, disposable Brightway snapshot; never import live Brightway."""
from pathlib import Path
import hashlib,json,shutil,sqlite3
ROOT=Path(__file__).resolve().parent
SOURCE=Path.home()/'Library/Application Support/Brightway3'
DEST=ROOT/'.runtime/brightway'
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
 return h.hexdigest()
def main():
 if DEST.exists():
  print('Using existing isolated snapshot:',DEST);return
 DEST.mkdir(parents=True)
 hashes={}
 for name in ['projects.db','bw_ecoinvent_3_12_cutoff.5f1f99f3','default.c21f969b']:
  src=SOURCE/name;dst=DEST/name
  if src.is_dir(): shutil.copytree(src,dst)
  else: shutil.copy2(src,dst)
 # Consistent SQLite snapshots, including any committed WAL contents.
 for src in SOURCE.rglob('*.db'):
  rel=src.relative_to(SOURCE);dst=DEST/rel
  if not dst.exists():continue
  hashes[str(rel)]=digest(src)
  with sqlite3.connect(f'file:{src}?mode=ro',uri=True) as original, sqlite3.connect(dst) as copy:
   original.backup(copy)
 (ROOT/'.runtime/source_hashes.json').write_text(json.dumps(hashes,indent=2))
 print('Isolated snapshot:',DEST)
if __name__=='__main__':main()
