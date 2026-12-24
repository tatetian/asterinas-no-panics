#!/usr/bin/env python3
"""Include untracked vendored source without changing the experiment's real index."""
import pathlib,tempfile,shutil,os,subprocess
O=pathlib.Path(__file__).resolve().parents[1];R=pathlib.Path('/root/no-panic-tools/aster-exp')
with tempfile.TemporaryDirectory(prefix='flux-census-index-') as td:
 t=pathlib.Path(td);shutil.copy2(R/'.git/index',t/'index');(t/'objects').mkdir()
 env=os.environ.copy();env.update(GIT_INDEX_FILE=str(t/'index'),GIT_OBJECT_DIRECTORY=str(t/'objects'),GIT_ALTERNATE_OBJECT_DIRECTORIES=str(R/'.git/objects'),GIT_OPTIONAL_LOCKS='0')
 subprocess.run(['git','add','-N','flux-vendor/bitflags'],cwd=R,env=env,check=True)
 with (O/'aster-exp.patch').open('wb') as f:subprocess.run(['git','diff','--binary'],cwd=R,env=env,stdout=f,check=True)
subprocess.run(['git','apply','--check','--reverse',str(O/'aster-exp.patch')],cwd=R,check=True)
print('Patch includes vendored new files and passes reverse apply check.')
