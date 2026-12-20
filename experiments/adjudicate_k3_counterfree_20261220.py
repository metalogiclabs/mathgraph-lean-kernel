#!/usr/bin/env python3
"""Counter-free K3 economics: frozen schedule and strict receipt adjudication."""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path
from statistics import median

ARMS = ("cold", "warm12", "shared", "sham", "shared_i", "sham_i")
CORPORA = {"std": 93049, "cedar": 139091}
BASE_ORDER = (0, 1, 5, 2, 4, 3)
N = len(ARMS)

def schedule():
    return [(c, r + 1, ARMS[(i + r) % N])
            for c in CORPORA for r in range(N) for i in BASE_ORDER]

def schedule_text():
    return "".join(f"{c}\t{r}\t{a}\n" for c, r, a in schedule())

def read_time(path):
    wall,user,system,rss,code = path.read_text().split()
    wall,user,system = map(Decimal,(wall,user,system))
    if int(code) != 0 or int(rss) <= 0 or not all(v.is_finite() and v >= 0 for v in (wall,user,system)) or user+system <= 0 or wall <= 0:
        raise ValueError("bad timing receipt")
    return dict(wall=wall,cpu=user+system,rss_kib=int(rss))

def adjudicate(p):
    expected_schedule = schedule_text()
    if (p/"schedule.tsv").read_text() != expected_schedule:
        raise ValueError("schedule does not match frozen Latin design")
    if (p/"executed.tsv").read_text() != expected_schedule:
        raise ValueError("executed order or count mismatch")
    if sorted(t.name for t in p.glob("run-*.time")) != sorted(f"run-{c}-{r}-{a}.time" for c,r,a in schedule()):
        raise ValueError("timing receipt identity set mismatch")
    expected_hashes = {"std":"0f7993829d6fcc8b07d177a3879024fbbc8908f7c6fd9cb2fa93370e4397e204","cedar":"3f019bea8c323ffac0f56c2de9fa53f814a6395f8c02b5fbfa2999db434bb98c"}
    manifest = {n.rsplit("/",1)[-1].removesuffix(".ndjson"):h for h,n in (l.split() for l in (p/"corpora.sha256").read_text().splitlines())}
    if manifest != expected_hashes:
        raise ValueError("corpus pin mismatch")
    for phase in ("pre","post"):
        s=(p/f"{phase}-run-byte-match.txt").read_text()
        if any(s.count(f"_build/tests/{c}.ndjson: OK\n")!=1 for c in CORPORA):
            raise ValueError("failed corpus hash gate")
    rows={c:{a:[] for a in ARMS} for c in CORPORA}
    counters={c:{a:[] for a in ("shared_i","sham_i")} for c in CORPORA}
    failures=[]
    for c,r,a in schedule():
        label=f"run-{c}-{r}-{a}"
        try:
            if (p/f"{label}.exit").read_text().strip()!="0":
                raise ValueError("checker process exit nonzero")
            expected=f'Checked {CORPORA[c]} declarations with no typechecker errors, 1 pretty printer errors: [\n    "Unable to print axioms",\n]\n'
            if (p/f"{label}.stdout").read_bytes()!=expected.encode():
                raise ValueError("exact historical declaration summary mismatch")
            stderr=(p/f"{label}.stderr").read_text()
            timing=read_time(p/f"{label}.time")
            if a in ("shared_i","sham_i"):
                m=re.fullmatch(r"MSI_V41_K3 mode=(shared|sham) opportunities=([0-9]+) bypasses=([0-9]+)\n",stderr)
                if m is None:
                    raise ValueError("missing instrumented activation witness")
                mode,opp,bypass=m.group(1),int(m.group(2)),int(m.group(3))
                if mode!=a.removesuffix("_i") or opp<=0 or bypass!=(opp if mode=="shared" else 0):
                    raise ValueError("incorrect activation witness")
                counters[c][a].append(dict(opportunities=opp,bypasses=bypass))
            elif stderr!="":
                raise ValueError("unexpected counter-free diagnostics")
            rows[c][a].append(timing)
        except (OSError,ValueError,ArithmeticError) as e:
            failures.append(dict(observation=label,error=str(e)))
    validation=dict(expected_observations=len(schedule()),valid_observations=sum(len(v) for arms in rows.values() for v in arms.values()),failures=failures,passed=not failures)
    (p/"validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    if failures:
        raise ValueError("failed native receipt qualification; see validation.json")
    centers={c:{a:{k:median(x[k] for x in rs) for k in rs[0]} for a,rs in arms.items()} for c,arms in rows.items()}
    comparisons={}
    paired={}
    for c in CORPORA:
        center=centers[c]
        comparisons[c]={a:1-center["shared"]["cpu"]/center[a]["cpu"] for a in ("cold","warm12","sham")}
        cpu={a:[x["cpu"] for x in rows[c][a]] for a in ARMS}
        free=[(cpu["sham"][i]-cpu["shared"][i])/cpu["sham"][i] for i in range(N)]
        instr=[(cpu["sham_i"][i]-cpu["shared_i"][i])/cpu["sham_i"][i] for i in range(N)]
        did=[(cpu["shared_i"][i]-cpu["shared"][i])-(cpu["sham_i"][i]-cpu["sham"][i]) for i in range(N)]
        paired[c]={"counterfree_relative_savings":free,"instrumented_relative_savings":instr,"extra_shared_instrumentation_cpu_seconds":did,"median_counterfree_relative_savings":median(free),"median_extra_shared_instrumentation_cpu_seconds":median(did),"positive_pairs":sum(v>0 for v in free),"pairs":N}
    strict=all(v>0 for c in comparisons.values() for v in c.values())
    practical=all(v["median_counterfree_relative_savings"]>=Decimal("0.01") and v["positive_pairs"]>=5 for v in paired.values())
    out={"state":"BOUNDED_COUNTERFREE_STRICT_CPU_GAIN" if strict else "REJECTED_COUNTERFREE_STRICT_CPU_GAIN","practical_k3_gate":"PASSED" if practical else "FAILED","strict_gate":strict,"practical_k3_rule":"At least 1% median paired savings and 5/6 strictly positive pairs on both corpora; descriptive, not significance","observations":len(schedule()),"declarations_checked_with_repetitions":sum(CORPORA[c] for c,_,_ in schedule()),"corpora_sha256":manifest,"runs":rows,"medians":centers,"strict_comparisons":comparisons,"paired":paired,"separate_instrumented_witnesses":counters,"boundary":"Historical workload, one pinned CPU, six blocks, inherited historical axiom policy. Matched execution and exact summary agreement, not an independent kernel soundness proof or prospective acquisition. Instrumented arms are not used in the primary CPU gate. Discovery and maintenance costs UNKNOWN."}
    (p/"result.json").write_text(json.dumps(out,indent=2,default=str)+"\n")
    print((p/"result.json").read_text(),end="")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--schedule",action="store_true")
    parser.add_argument("--evidence",type=Path)
    args=parser.parse_args()
    if args.schedule:
        print(schedule_text(),end="")
    elif args.evidence is not None:
        adjudicate(args.evidence)
    else:
        parser.error("--schedule or --evidence required")

if __name__ == "__main__":
    main()
