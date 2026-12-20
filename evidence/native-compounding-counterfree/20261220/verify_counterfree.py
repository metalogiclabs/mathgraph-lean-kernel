#!/usr/bin/env python3
"""Independent receipt verifier for run 50567189940 (not native replication).
Usage: python verify_counterfree.py EVIDENCE.zip EVIDENCE_SHA256 STD.zip STD_SHA256 CEDAR.zip
Use authoritative GitHub artifact digest fields, not hashes computed from the downloads.
"""
import hashlib, json, re, sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

RUN=50567189940
HEAD="e3a4d65c50a6dbbd905cb04f45a843556e0a93b5"
ARMS=("cold","warm12","shared","sham","shared_i","sham_i")
CORPORA={"std":(93049,551674936,10023185,"0f7993829d6fcc8b07d177a3879024fbbc8908f7c6fd9cb2fa93370e4397e204"),
         "cedar":(139091,829313017,14581907,"3f019bea8c323ffac0f56c2de9fa53f814a6395f8c02b5fbfa2999db434bb98c")}
CEDAR_ZIP="3404b366e90ed55688785f5b07737b034e98d7caa47e90fcb7abbeadadeacc9a"
# Four prior manifests from independently qualified run; free pair reconstructed
# from pinned original source plus independently expressed diagnostics deletion.
FIXED={
"src-cold.sha256":"7998f30b7e6c621f557de883df85ddf69ff8af532985ad5dd3d9a172bcd1af31",
"src-warm12.sha256":"13306d9c946869593c9355bbe617d87ae2baae734d5ed43a441cda56b4794af9",
"src-shared_i.sha256":"1ff9db0fec5c9b320dc61833cc9a7cbd038bfdf38f30baffe5205145af198be0",
"src-sham_i.sha256":"906de65703099a27b30cf4bace2e7e03279ae32b0d34d3b445464bdab8d3f1fa",
"src-shared.sha256":"62cfdbd8f2342c593b65e384b0658ba3d08d26b4af4b321c3811ff1eaf848d45",
"src-sham.sha256":"06acfaab1f40d30c0f06d58e2548ef3a77965dc3a5404691bcd6398c1a06466f",
"lineage.sha256":"e86970676dbcb2bfdaca6db99e0c2ee27ad23c4e0e454736a39f0765a7921e9d",
"checker.json":"1bf67004aa989e4edbfaa97b07af86f2a96d2839af8862cafbce0f47cd9cea57",
"rust-version.txt":"2ad551b7fda5fec1899c433d129f9308bd143ab742271ea55c464b4e64ce59e9"}
SCRIPTS={
"apply_blind_kernel_interface_v38.py":"db09c7c3e9a43da084e7896731fc115fa03ffe2832875481b3f6d3b2890f5769",
"apply_msi_sort_interface_regenesis_v37.py":"dcb2bc4c5cb07745e75cfb346ec9e6738ef87fe78f43b696b19078cbf715802e",
"apply_recursive_second_interface_v40.py":"055eb6c8159e3d72505051e2afddd1272f76992109f014cd1177cd6194d04779",
"apply_g3_realizer_v41.py":"177e1a9382baaaf1e6bf04e8843d12eb160d547c890720f5dff8b52e4833eb7e",
"strip_k3_diagnostics_20261220.py":"6dfa12b5cf62b974863c89d04ea5e93a15d1d4393ff56c193566d4597f93040a",
"adjudicate_k3_counterfree_20261220.py":"f0efa914c41b36aede364e2c373443e0b2b4792c30b8f3bef265d9a1770f32ed"}
# Explicit design matrix, independently check position and directed adjacency counts.
MATRIX=((0,1,5,2,4,3),(1,2,0,3,5,4),(2,3,1,4,0,5),
        (3,4,2,5,1,0),(4,5,3,0,2,1),(5,0,4,1,3,2))
def need(p,msg):
    if not p: raise ValueError(msg)
def digest(b): return hashlib.sha256(b).hexdigest()
def stream(f):
    h=hashlib.sha256(); size=lines=0
    while b:=f.read(8*1024*1024):
        h.update(b);size+=len(b);lines+=b.count(b"\n")
    return h.hexdigest(),size,lines
def verified_zip(path,expected):
    expected=expected.removeprefix("sha256:")
    need(re.fullmatch(r"[a-f0-9]{64}",expected),"artifact digest syntax")
    with open(path,"rb") as f: need(stream(f)[0]==expected,"artifact byte digest mismatch: "+str(path))
    z=ZipFile(path)
    need(len(z.namelist())==len(set(z.namelist())),"duplicate ZIP members")
    return z
def corpus_archive(path,zip_digest,corpus):
    with verified_zip(path,zip_digest) as z:
        need(z.namelist()==[corpus+".ndjson"],"unexpected corpus archive content")
        with z.open(corpus+".ndjson") as f: h,size,lines=stream(f)
    _,expected_size,expected_lines,expected_hash=CORPORA[corpus]
    need((h,size,lines)==(expected_hash,expected_size,expected_lines),"corpus bytes mismatch")
    return dict(sha256=h,bytes=size,lines=lines,archive_sha256=zip_digest.removeprefix("sha256:"))
def timing(t):
    fields=t.split();need(len(fields)==5,"timing shape")
    wall,user,system=map(Fraction,fields[:3]);rss=int(fields[3])
    need(wall>0 and user>=0 and system>=0 and user+system>0 and rss>0 and int(fields[4])==0,"failed timing receipt")
    return dict(wall=wall,cpu=user+system,rss_kib=rss)
def midpoint(xs):
    a=sorted(xs);need(len(a)==6,"six required replicates");return (a[2]+a[3])/2
def same(x,y,label):
    need(abs(Fraction(str(x))-Fraction(str(y)))<=Fraction(1,10**12),"reported/recomputed disagreement: "+label)
def verify(z):
    read=lambda n:z.read(n).decode("utf-8")
    need(read("workflow-head.txt").strip()==HEAD,"wrong workflow checkout")
    for n,h in FIXED.items(): need(digest(z.read(n))==h,"source/lineage mismatch: "+n)
    need(read("materializers.sha256")=="".join(f"{v}  experiments/{k}\n" for k,v in SCRIPTS.items()),"script hashes mismatch")
    need(read("corpora.sha256")=="".join(f"{v[3]}  _build/tests/{c}.ndjson\n" for c,v in CORPORA.items()),"corpus manifest mismatch")
    for phase in ("pre","post"):
        need(read(phase+"-run-byte-match.txt")=="_build/tests/std.ndjson: OK\n_build/tests/cedar.ndjson: OK\n","corpus gate "+phase)
    size_rows=[line.split() for line in read("corpus-sizes.txt").splitlines()]
    need(size_rows[:-1]==[[str(v[2]),str(v[1]),f"_build/tests/{c}.ndjson"] for c,v in CORPORA.items()],"corpus size receipts")
    need(size_rows[-1]==[str(sum(v[2] for v in CORPORA.values())),str(sum(v[1] for v in CORPORA.values())),"total"],"corpus totals")
    need(int(read("cpu.txt").strip())>=0,"invalid pinned CPU")
    need(all(sorted(row)==list(range(6)) for row in MATRIX),"invalid row")
    need(all(sorted(row[j] for row in MATRIX)==list(range(6)) for j in range(6)),"position imbalance")
    need(Counter((a,b) for row in MATRIX for a,b in zip(row,row[1:]))==Counter({(a,b):1 for a in range(6) for b in range(6) if a!=b}),"adjacency imbalance")
    order=[(c,r+1,ARMS[a]) for c in CORPORA for r,row in enumerate(MATRIX) for a in row]
    schedule="".join(f"{c}\t{r}\t{a}\n" for c,r,a in order)
    need(read("schedule.tsv")==read("executed.tsv")==schedule,"executed order mismatches protocol")
    expected_names={f"run-{c}-{r}-{a}.{ext}" for c,r,a in order for ext in ("time","exit","stdout","stderr")}
    need({n for n in z.namelist() if n.startswith("run-")}==expected_names,"receipt identity mismatch")
    reported=json.loads(read("result.json"))
    validation=json.loads(read("validation.json"))
    need(validation==dict(expected_observations=72,valid_observations=72,failures=[],passed=True),"runner validation inconsistent")
    raw={c:{a:{} for a in ARMS} for c in CORPORA};witness={c:{a:{} for a in ("shared_i","sham_i")} for c in CORPORA}
    for c,r,a in order:
        n=f"run-{c}-{r}-{a}"
        need(read(n+".exit").strip()=="0","checker exit "+n)
        need(read(n+".stdout")==f'Checked {CORPORA[c][0]} declarations with no typechecker errors, 1 pretty printer errors: [\n    "Unable to print axioms",\n]\n',"declaration output "+n)
        t=timing(read(n+".time"));raw[c][a][r]=t
        for k,v in t.items():same(v,reported["runs"][c][a][r-1][k],n+" "+k)
        stderr=read(n+".stderr")
        if a.endswith("_i"):
            m=re.fullmatch(r"MSI_V41_K3 mode=(shared|sham) opportunities=(\d+) bypasses=(\d+)\n",stderr)
            need(m is not None,"activation witness "+n)
            mode,op,bypass=m[1],int(m[2]),int(m[3])
            need(mode==a[:-2] and op>0 and bypass==(op if mode=="shared" else 0),"activation mismatch "+n)
            w=dict(opportunities=op,bypasses=bypass);witness[c][a][r]=w
            need(reported["separate_instrumented_witnesses"][c][a][r-1]==w,"reported activation mismatch")
        else:need(stderr=="","diagnostics in counter-free arm "+n)
    med={c:{a:{k:midpoint([t[k] for t in raw[c][a].values()]) for k in ("wall","cpu","rss_kib")} for a in ARMS} for c in CORPORA}
    effects={};paired={}
    for c in CORPORA:
        for a in ARMS:
            for k,v in med[c][a].items():same(v,reported["medians"][c][a][k],f"{c}/{a}/{k}")
        gain={a:(med[c][a]["cpu"]-med[c]["shared"]["cpu"])/med[c][a]["cpu"] for a in ("cold","warm12","sham")}
        for a,v in gain.items():same(v,reported["strict_comparisons"][c][a],c+"/"+a)
        effects[c]=gain
        def cp(a,r):return raw[c][a][r]["cpu"]
        f=[(cp("sham",r)-cp("shared",r))/cp("sham",r) for r in range(1,7)]
        i=[(cp("sham_i",r)-cp("shared_i",r))/cp("sham_i",r) for r in range(1,7)]
        did=[cp("shared_i",r)-cp("shared",r)-cp("sham_i",r)+cp("sham",r) for r in range(1,7)]
        pp=dict(counterfree_relative_savings=f,instrumented_relative_savings=i,extra_shared_instrumentation_cpu_seconds=did,median_counterfree_relative_savings=midpoint(f),median_extra_shared_instrumentation_cpu_seconds=midpoint(did),positive_pairs=sum(v>0 for v in f),pairs=6)
        for k,v in pp.items():
            q=reported["paired"][c][k]
            if isinstance(v,list):
                need(len(v)==len(q),"reported pair count")
                for j,x in enumerate(v):same(x,q[j],c+"/"+k)
            else:same(v,q,c+"/"+k)
        paired[c]=pp
    strict=all(v>0 for g in effects.values() for v in g.values())
    practical=all(p["median_counterfree_relative_savings"]>=Fraction(1,100) and p["positive_pairs"]>=5 for p in paired.values())
    state="BOUNDED_COUNTERFREE_STRICT_CPU_GAIN" if strict else "REJECTED_COUNTERFREE_STRICT_CPU_GAIN"
    need(reported["state"]==state and reported["strict_gate"] is strict and reported["practical_k3_gate"]==("PASSED" if practical else "FAILED"),"runner verdict mismatch")
    count=36*sum(v[0] for v in CORPORA.values())
    need(reported["observations"]==72 and reported["declarations_checked_with_repetitions"]==count,"reported totals")
    need(reported["corpora_sha256"]=={c:v[3] for c,v in CORPORA.items()},"reported corpus mismatch")
    binaries={}
    for l in read("binaries.sha256").splitlines():
        m=re.fullmatch(r"([a-f0-9]{64})  /tmp/k3-(.+)-target/release/sokonanoda",l)
        need(m is not None and m[2] in ARMS and m[2] not in binaries,"binary digest receipt")
        binaries[m[2]]=m[1]
    need(set(binaries)==set(ARMS),"binary manifest incomplete")
    builds={a:timing(read(f"build-{a}.time")) for a in ARMS}
    materialization={a:int(read(f"materialize-{a}.ns")) for a in ("cold","warm12","shared_i","sham_i")}
    strips={a:int(read(f"strip-{a}.ns")) for a in ("shared","sham")}
    need(all(v>=0 for v in (*materialization.values(),*strips.values())),"negative materialization time")
    return dict(qualification="PASS_INDEPENDENT_RECEIPT_RECOMPUTATION",scientific_state=state,primary_gate=strict,practical_gate=practical,run=RUN,head=HEAD,observations=72,declarations_checked_with_repetitions=count,medians=med,relative_savings=effects,paired=paired,witnesses=witness,binary_manifest=binaries,builds=builds,materialization_ns=materialization,strips_ns=strips,scope="Exact historical corpora, one pinned CPU, inherited axiom policy. Not checker soundness, fresh native replication, statistical zero-effect claim, or prospective acquisition; lifecycle costs unknown.")
def main():
    need(len(sys.argv)==6,__doc__)
    corpora=dict(std=corpus_archive(sys.argv[3],sys.argv[4],"std"),cedar=corpus_archive(sys.argv[5],CEDAR_ZIP,"cedar"))
    with verified_zip(sys.argv[1],sys.argv[2]) as z: result=verify(z)
    result["corpora_rehashed_independently"]=corpora
    result["evidence_zip_sha256"]=sys.argv[2].removeprefix("sha256:")
    # Exact rational arithmetic for decisions; display values as numbers.
    print(json.dumps(result,indent=2,default=lambda f:float(f)))
if __name__=="__main__":main()
