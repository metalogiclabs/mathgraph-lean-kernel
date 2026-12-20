#!/usr/bin/env python3
"""Independent, fail-closed receipt audit for native-compounding run 50563153940.
Usage: python3 verify_native_economics.py EVIDENCE.zip CEDAR.zip [FIRST_ATTEMPT.zip]
No checker execution or soundness proof is implied by this audit.
"""
import hashlib
import json
import re
import sys
import zipfile
from decimal import Decimal
from pathlib import Path
from statistics import median

EVIDENCE = "04ab8acefc6a41765722b79480cfc24167f2ac535a283ee400911d50fe38284f"
CEDAR_ZIP = "3404b366e90ed55688785f5b07737b034e98d7caa47e90fcb7abbeadadeacc9a"
FIRST = "5a05fe04fc1298bf78e767d18b7369f6a3212d5c6503d545f3ce3a6d9ee7ac42"
STD = "0f7993829d6fcc8b07d177a3879024fbbc8908f7c6fd9cb2fa93370e4397e204"
CEDAR = "3f019bea8c323ffac0f56c2de9fa53f814a6395f8c02b5fbfa2999db434bb98c"
HEAD = "d11f4122650f69f950dc8d7267c492f4c84918ef"
ARMS = ("cold", "warm1", "warm12", "warm123", "sham123")
CORPORA = {"std": 93049, "cedar": 139091}
MATERIALIZERS = {
    "experiments/apply_blind_kernel_interface_v38.py": "db09c7c3e9a43da084e7896731fc115fa03ffe2832875481b3f6d3b2890f5769",
    "experiments/apply_recursive_second_interface_v40.py": "055eb6c8159e3d72505051e2afddd1272f76992109f014cd1177cd6194d04779",
    "experiments/apply_g3_realizer_v41.py": "177e1a9382baaaf1e6bf04e8843d12eb160d547c890720f5dff8b52e4833eb7e",
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def stream_hash(f):
    h = hashlib.sha256()
    size = lines = 0
    while chunk := f.read(8 * 1024 * 1024):
        h.update(chunk)
        size += len(chunk)
        lines += chunk.count(b"\n")
    return h.hexdigest(), size, lines

def check_zip(path, expected):
    with open(path, "rb") as f:
        require(stream_hash(f)[0] == expected, "archive SHA mismatch: " + str(path))
    z = zipfile.ZipFile(path)
    names = z.namelist()
    require(len(names) == len(set(names)), "duplicate ZIP members")
    return z

def receipt(text):
    fields = text.split()
    require(len(fields) == 5, "malformed timing receipt")
    wall, user, system = map(Decimal, fields[:3])
    require(all(v.is_finite() and v >= 0 for v in (wall,user,system)), "nonfinite/negative time")
    cpu = user + system
    rss = int(fields[3])
    require(wall > 0 and cpu > 0 and rss > 0 and int(fields[4]) == 0, "nonpositive metrics or failed exit")
    return {"wall": wall, "cpu": cpu, "rss_kib": rss}

def med(rows):
    return {k: median(r[k] for r in rows) for k in rows[0]}

def compare(a, b):
    require(abs(Decimal(str(a)) - Decimal(str(b))) < Decimal("0.000000001"), f"reported numerical mismatch {a} != {b}")

def main():
    require(len(sys.argv) in (3,4), __doc__)
    with check_zip(sys.argv[2], CEDAR_ZIP) as cedar:
        require(cedar.namelist() == ["cedar.ndjson"], "unexpected Cedar archive members")
        with cedar.open("cedar.ndjson") as f:
            h, size, lines = stream_hash(f)
        require((h,size,lines) == (CEDAR,829313017,14581907), "Cedar content mismatch")
    with check_zip(sys.argv[1], EVIDENCE) as z:
        def read(n): return z.read(n).decode()
        require(read("workflow-head.txt").strip()==HEAD, "workflow HEAD mismatch")
        require(read("corpora.sha256").splitlines()==[STD+"  _build/tests/std.ndjson",CEDAR+"  _build/tests/cedar.ndjson"], "corpus manifest mismatch")
        for phase in ("pre","post"):
            require(read(f"{phase}-run-byte-match.txt")=="_build/tests/std.ndjson: OK\n_build/tests/cedar.ndjson: OK\n", "failed corpus hash check")
        observed_materializers = {path:h for h,path in (l.split() for l in read("materializers.sha256").splitlines())}
        require(observed_materializers == MATERIALIZERS, "materializer manifest mismatch")
        first_match = None
        if len(sys.argv)==4:
            with check_zip(sys.argv[3], FIRST) as first:
                names = [f"src-{a}.sha256" for a in ARMS]+["lineage.sha256","materializers.sha256"]
                first_match = all(z.read(n)==first.read(n) for n in names)
                require(first_match, "prior materialized source mismatch")
        reported=json.loads(read("result.json"))
        categories={}
        bypasses={}
        comparisons={}
        paired_sham_delta={}
        for corpus, count in CORPORA.items():
            expected = f'Checked {count} declarations with no typechecker errors, 1 pretty printer errors: [\n    "Unable to print axioms",\n]\n'
            categories[corpus]={}
            bypasses[corpus]={}
            for arm in ARMS:
                runs=[]
                active=[]
                for i in range(1,4):
                    n=f"{corpus}-{i}-{arm}"
                    require(read(n+".stdout")==expected, "unexpected declaration summary: "+n)
                    require(read(n+".exit").strip()=="0", "failed native process: "+n)
                    row=receipt(read(n+".time"))
                    runs.append(row)
                    for key,value in row.items():
                        compare(value,reported["corpus_data"][corpus][arm]["runs"][i-1][key])
                    stderr=read(n+".stderr")
                    if arm in ("warm123","sham123"):
                        m=re.fullmatch(r"MSI_V41_K3 mode=(shared|sham) opportunities=([0-9]+) bypasses=([0-9]+)\n",stderr)
                        require(m is not None, "missing K3 counter: "+n)
                        mode,opportunities,bypassed=m.group(1),int(m.group(2)),int(m.group(3))
                        require(opportunities>0 and ((mode=="shared" and bypassed==opportunities) if arm=="warm123" else (mode=="sham" and bypassed==0)), "K3 control mismatch: "+n)
                        active.append({"opportunities":opportunities,"bypasses":bypassed})
                    else:
                        require(stderr=="", "unexpected diagnostics: "+n)
                center=med(runs)
                for key,value in center.items():
                    compare(value,reported["corpus_data"][corpus][arm]["median"][key])
                categories[corpus][arm]={"runs":runs,"median":center}
                if active: bypasses[corpus][arm]=active
            warm=categories[corpus]["warm123"]["median"]["cpu"]
            comparisons[corpus]={}
            for a in ("cold","warm12","sham123"):
                ratio=1-warm/categories[corpus][a]["median"]["cpu"]
                comparisons[corpus][a]=ratio
                compare(ratio,reported["relative_cpu_savings"][corpus][a])
            paired_sham_delta[corpus]=[categories[corpus]["warm123"]["runs"][i]["cpu"]-categories[corpus]["sham123"]["runs"][i]["cpu"] for i in range(3)]
        positive=all(v>0 for c in comparisons.values() for v in c.values())
        state="BOUNDED_NATIVE_CPU_GAIN" if positive else "REJECTED_STRICT_TWO_CORPUS_CPU_GAIN"
        require(state==reported["state"],"reported verdict disagrees")
        builds={}
        materialize={}
        for a in ARMS:
            builds[a]=receipt(read(f"build-{a}.time"))
            for k,value in builds[a].items(): compare(value,reported["builds"][a][k])
            materialize[a]=Decimal(read(f"materialize-{a}.ns").strip())/Decimal(10**9)
            compare(materialize[a],reported["materialization_wall_seconds"][a])
        compare(builds["warm123"]["cpu"]-builds["cold"]["cpu"],reported["build_cpu_delta_seconds"])
        v=json.loads(read("validation.json"))
        require(v["passed"] is True and v["failures"]==[] and v["observations_required"]==30,"runner validation disagrees")
        result={"qualification":"WARRANTED_BOUNDED_NEGATIVE_RECEIPT_AUDIT","scientific_state":state,"run":50563153940,"head":HEAD,"evidence_zip_sha256":EVIDENCE,"cedar_zip_sha256":CEDAR_ZIP,"cedar_content_sha256":CEDAR,"cedar_bytes":size,"cedar_lines":lines,"std_manifest_sha256":STD,"std_corpus_bytes_independently_rehashed":False,"observations":30,"declarations_per_run":CORPORA,"declarations_checked_with_repetitions":15*sum(CORPORA.values()),"prior_source_manifests_match":first_match,"medians":{c:{a:row["median"] for a,row in rs.items()} for c,rs in categories.items()},"relative_cpu_savings":comparisons,"paired_warm123_minus_sham_cpu_seconds":paired_sham_delta,"k3_diagnostics":bypasses,"builds":builds,"materialize_wall_seconds":materialize,"boundary":"Independent artifact/receipt audit, not a fresh native replication, proof of soundness, or statistical estimate of zero benefit."}
        print(json.dumps(result,indent=2,default=str))

if __name__=="__main__":
    main()
