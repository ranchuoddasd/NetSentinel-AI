"""NetSentinel AI: offline, evidence-updating network incident triage."""
from __future__ import annotations
import argparse, collections, json, math, random
from pathlib import Path

BASE = Path(__file__).resolve().parent
FAULTS = {
    "wan_outage": {"root":"wan-01","signals":["circuit_down","carrier_loss","peer_down","probe_loss"],"steps":["Check ISP circuit status and provider ticket.","Compare primary and backup path reachability; inspect edge interfaces."]},
    "bgp_instability": {"root":"edge-01","signals":["bgp_flap","route_withdraw","session_reset","probe_loss"],"steps":["Inspect BGP session state and recent policy changes.","Compare RIB and FIB; verify alternate routes before any change."]},
    "optical_failure": {"root":"spine-01","signals":["rx_power_low","crc_errors","interface_down","peer_down"],"steps":["Inspect optical DOM levels and interface counters.","Check patching and fiber path; arrange approved hardware inspection."]},
    "congestion": {"root":"leaf-01","signals":["queue_drops","high_utilization","latency_high","packet_loss"],"steps":["Compare interface utilization, queue drops and traffic baselines.","Identify traffic contributors and validate capacity or QoS changes in a dry run."]},
    "policy_block": {"root":"fw-01","signals":["policy_deny","tcp_timeout","policy_change","probe_loss"],"steps":["Inspect deny logs and policy change history for the affected flow.","Validate intended policy and obtain approval before modifying rules."]},
    "dns_failure": {"root":"dns-01","signals":["dns_timeout","servfail","resolver_health","latency_high"],"steps":["Test resolution against the configured and alternate resolvers.","Check resolver health, upstream reachability and recent DNS changes."]},
}
COMMON = ["probe_loss","packet_loss","latency_high","tcp_timeout"]
SIGNALS = {k for f in FAULTS.values() for k in f["signals"]} | set(COMMON)
SOURCES = ["Fabric","ISP","SolarWinds"]
# Canonical graph: edges point from a dependency to its consumer.
TOPOLOGY = {
 "nodes":{"wan-01":"WAN circuit","edge-01":"Edge router","spine-01":"Fabric spine",
 "leaf-01":"Fabric leaf A","leaf-02":"Fabric leaf B","fw-01":"Firewall","dns-01":"DNS resolver",
 "app-pay":"Payments","app-trade":"Trading","app-web":"Customer portal","app-ops":"Operations"},
 "edges":[["wan-01","edge-01"],["edge-01","spine-01"],["spine-01","leaf-01"],["spine-01","leaf-02"],
 ["leaf-01","fw-01"],["leaf-02","dns-01"],["fw-01","app-pay"],["fw-01","app-trade"],
 ["fw-01","app-web"],["dns-01","app-web"],["dns-01","app-ops"]]
}

def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2)+"\n", encoding="utf-8")

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def raw_event(kind, device, source, timestamp):
    # Illustrative adapters, not actual proprietary vendor schemas.
    fields={"Fabric":("event_type","node"),"ISP":("alarm","circuit_or_device"),"SolarWinds":("alert_code","object")}
    k,d=fields[source]
    return {"source":source,k:kind,d:device,"timestamp":timestamp}

def normalize(events):
    result=[]
    seen=set()
    for e in events:
        source=e.get("source")
        fields={"Fabric":("event_type","node"),"ISP":("alarm","circuit_or_device"),"SolarWinds":("alert_code","object")}
        if source not in fields: raise ValueError(f"Unsupported source: {source}")
        k,d=fields[source]
        kind,device=e.get(k),e.get(d)
        if not isinstance(kind,str) or not kind or not isinstance(device,str) or not device:
            raise ValueError("Missing event type or device")
        # Deduplicate within this incident snapshot, avoiding repeated evidence inflation.
        key=(kind,device)
        if key not in seen:
            seen.add(key)
            result.append({"kind":kind,"device":device,"source":source,"timestamp":e.get("timestamp","")})
    return result

def make_dataset(seed, n_per_class):
    rand=random.Random(seed); records=[]
    for fault, info in FAULTS.items():
        for i in range(n_per_class):
            # Begin with one noisy shared symptom; then observe a varied subset of signatures.
            first=rand.choice(COMMON)
            device=rand.choice(["app-pay","app-trade","app-web","app-ops"])
            events=[raw_event(first,device,rand.choice(SOURCES),0)]
            sig=rand.sample(info["signals"],rand.randint(1,4))
            noise=rand.sample(sorted(SIGNALS-set(info["signals"])),rand.choices([0,1,2],[.48,.37,.15])[0])
            follow=[(s,info["root"]) for s in sig]
            follow += [(s,rand.choice(list(TOPOLOGY["nodes"]))) for s in noise]
            rand.shuffle(follow)
            for t,(s,d) in enumerate(follow,1):
                events.append(raw_event(s,d,rand.choice(SOURCES),t))
            if rand.random()<.3: events.append(dict(events[-1]))
            records.append({"incident_id":f"{seed}-{fault}-{i:04}","label":fault,"events":events})
    rand.shuffle(records)
    return records

def features(events):
    return {e["kind"] for e in normalize(events)} & SIGNALS

def train(records):
    # Learn per-class Bernoulli signal likelihoods with Laplace smoothing.
    counts=collections.Counter(); present={f:collections.Counter() for f in FAULTS}
    for r in records:
        label=r["label"]; counts[label]+=1; present[label].update(features(r["events"]))
    total=sum(counts.values())
    return {"version":1,"algorithm":"Positive-evidence Bernoulli likelihood classifier","vocabulary":sorted(SIGNALS),
       "priors":{f:(counts[f]+1)/(total+len(FAULTS)) for f in FAULTS},
       "probabilities":{f:{s:(present[f][s]+1)/(counts[f]+2) for s in sorted(SIGNALS)} for f in FAULTS},
       "training_records":total}

def predict(events, model):
    observed=features(events)
    if not observed: return sorted(model["priors"].items(),key=lambda x:(-x[1],x[0]))
    # Missing signals are unknown until later evidence arrives.
    logs={f:math.log(model["priors"][f])+sum(math.log(model["probabilities"][f][s]) for s in observed)
          for f in model["priors"]}
    m=max(logs.values()); exp={f:math.exp(v-m) for f,v in logs.items()}; z=sum(exp.values())
    return sorted(((f,v/z) for f,v in exp.items()),key=lambda x:(-x[1],x[0]))

def downstream(root):
    visited={root}; queue=[root]
    while queue:
        node=queue.pop(0)
        for a,b in TOPOLOGY["edges"]:
            if a==node and b not in visited:
                visited.add(b); queue.append(b)
    return sorted(visited-{root})

def triage(events, model):
    normalized=normalize(events)
    ranking=predict(events,model); fault,p=ranking[0]; spec=FAULTS[fault]
    # Localize only when signature evidence exists at the candidate node.
    supporters=[e for e in normalized if e["kind"] in spec["signals"] and e["device"]==spec["root"]]
    known=features(events)
    status="provisional" if (p<.72 or len(supporters)<1 or len(known)<2 or p-ranking[1][1]<.18) else "investigate"
    root=spec["root"] if supporters else None
    reach=downstream(root) if root else []
    return {"hypothesis":fault,"model_score":round(p,4),"status":status,"root_candidate":root,
            "ranked_hypotheses":[{"fault":f,"score":round(v,4)} for f,v in ranking],
            "supporting_evidence":supporters,"unique_alerts":len(normalized),
            "duplicate_alerts":len(events)-len(normalized),"normalized_alerts":normalized,
            "unrecognized_signals":sorted({e["kind"] for e in normalized}-SIGNALS),
            "potential_dependents":reach,"potential_services":[n for n in reach if n.startswith("app-")],
            "recommended_checks":spec["steps"] if status=="investigate" else ["Collect device-level telemetry and verify competing hypotheses before proposing changes."],
            "automation":"Read-only recommendations; human approval required for changes."}

def evaluation(records, model):
    counts=collections.Counter(); confusion={f:{g:0 for g in FAULTS} for f in FAULTS}
    for r in records:
        label=r["label"]; early=predict(r["events"][:1],model)[0][0]; final=predict(r["events"],model)[0][0]
        counts["early_correct"]+=early==label; counts["final_correct"]+=final==label
        counts["localized_correct"]+=triage(r["events"],model)["root_candidate"]==FAULTS[label]["root"]
        counts["provisional"]+=triage(r["events"],model)["status"]=="provisional"
        confusion[label][final]+=1
    n=len(records); majority=max(collections.Counter(r["label"] for r in records).values())/n
    return {"test_records":n,"majority_baseline_accuracy":round(majority,4),
       "first_alert_accuracy":round(counts["early_correct"]/n,4),
       "complete_evidence_accuracy":round(counts["final_correct"]/n,4),
       "root_candidate_accuracy":round(counts["localized_correct"]/n,4),
       "provisional_rate":round(counts["provisional"]/n,4),"confusion_matrix":confusion,
       "limitations":"Synthetic cases from same generator family; not production validation or calibrated confidence."}

def demo_cases():
    return [
        {"name":"WAN circuit outage","label":"wan_outage","events":[raw_event("probe_loss","app-pay","SolarWinds",0),raw_event("peer_down","edge-01","Fabric",1),raw_event("circuit_down","wan-01","ISP",2),raw_event("carrier_loss","wan-01","ISP",3),raw_event("circuit_down","wan-01","ISP",4)]},
        {"name":"Firewall policy regression","label":"policy_block","events":[raw_event("tcp_timeout","app-trade","SolarWinds",0),raw_event("policy_change","fw-01","Fabric",1),raw_event("policy_deny","fw-01","Fabric",2)]},
        {"name":"Congestion vs optical fault","label":"congestion","events":[raw_event("packet_loss","app-pay","SolarWinds",0),raw_event("crc_errors","spine-01","Fabric",1),raw_event("high_utilization","leaf-01","Fabric",2),raw_event("queue_drops","leaf-01","Fabric",3)]}
    ]

def build():
    for d in ("data","models"): (BASE/d).mkdir(exist_ok=True)
    train_data=make_dataset(20261219,160); test_data=make_dataset(20261220,60)
    model=train(train_data)
    write_json(BASE/"data/train.json",train_data); write_json(BASE/"data/test.json",test_data)
    write_json(BASE/"data/demo.json",demo_cases()); write_json(BASE/"data/topology.json",TOPOLOGY)
    write_json(BASE/"models/weights.json",model)
    result=evaluation(test_data,model); write_json(BASE/"metrics.json",result); print(json.dumps(result,indent=2))

def main():
    p=argparse.ArgumentParser(); p.add_argument("command",choices=["build","evaluate","demo","serve"])
    p.add_argument("--port",type=int,default=8765); args=p.parse_args()
    if args.command=="build": build(); return
    model=read_json(BASE/"models/weights.json")
    if args.command=="evaluate": print(json.dumps(evaluation(read_json(BASE/"data/test.json"),model),indent=2))
    elif args.command=="demo":
        for case in demo_cases():
            print("\n",case["name"])
            for n in range(1,len(case["events"])+1):
                r=triage(case["events"][:n],model)
                print(f"  Alert {n}: {r['hypothesis']} {r['model_score']:.1%} | {r['status']} | root: {r['root_candidate']}")
            print("  Potential services:",", ".join(r["potential_services"]))
    else:
        from server import serve
        serve(args.port)

if __name__=="__main__": main()
