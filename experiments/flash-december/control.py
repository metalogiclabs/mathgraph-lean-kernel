import json, subprocess, sys
def fixture(kind, bad):
    rows=[{"meta":{"exporter":{"name":"lean4export","version":"3.1.0"},"format":{"version":"3.1.0"},"lean":{"githash":"611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9","version":"4.36.0"}}},{"in":1,"str":{"pre":0,"str":"exampleDemand"}},{"il":1,"succ":0},{"ie":0,"sort":0},{"ie":1,"sort":1},{"ie":2,"bvar":0},{"ie":3,"bvar":1}]
    def binder(t,b):return dict(name=0,type=t,body=b,binderInfo='default')
    rows += [{'ie':4,'forallE':binder(0,0)},{'ie':5,'lam':binder(0,3)},{'ie':6,'app':{'fn':5,'arg':0 if bad else 2}},{'ie':7,'letE':dict(name=0,type=0,value=0 if bad else 2,body=3,nondep=False)}]
    if kind in ('let','lambda'):
        rows += [{'ie':8,'lam':binder(0,6 if kind=='lambda' else 7)}]
        typ=4
    else:
        rows += [{'ie':8,'forallE':binder(6 if bad else 0,3 if kind=='open' else 0)},{'ie':9,'forallE':binder(0,8)}]
        typ=0 if kind=='open' else 1
    rows.append({'def':dict(all=[1],hints='abbrev',levelParams=[],name=1,safety='safe',type=typ,value=8 if kind in ('let','lambda') else 9)})
    return ''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in rows).encode()
for exe in sys.argv[1:]:
 for kind in ['lambda','let','open','closed']:
    for bad in [False, True]:
        p=subprocess.run([exe,'--stdin','--nat-extension','--string-extension','--axiom-allow-all','--threads','1'],input=fixture(kind,bad),capture_output=True)
        print(exe,kind,bad,p.returncode,(p.stderr or p.stdout)[:120])
        assert p.returncode==int(bad)
