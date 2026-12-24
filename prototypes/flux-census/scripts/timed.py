import subprocess,sys,time,resource,json
start=time.monotonic()
p=subprocess.run(sys.argv[2:])
r=resource.getrusage(resource.RUSAGE_CHILDREN)
open(sys.argv[1],'w').write(json.dumps(dict(wall_seconds=time.monotonic()-start,max_rss_kib=r.ru_maxrss,user_seconds=r.ru_utime,system_seconds=r.ru_stime,exit_code=p.returncode),indent=2)+'\n')
sys.exit(p.returncode)
