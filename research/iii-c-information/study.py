"""Registered finite investment decision instances, constructed from frozen inputs."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent/"iii-c-integrated"


def binary(flags,p):
    positive = [p if flag else 1-p for flag in flags]
    return {"positive":list(map(str,positive)),"negative":[str(1-value) for value in positive]}


def reveal(states):
    return {state:["1" if column==state else "0" for column in states] for state in states}


def source_inputs(config):
    summary = (SOURCE/"archive"/"results.json").read_bytes()
    if sha256(summary).hexdigest()!=config["sourceResultsSha256"]:
        raise ValueError("Integrated input archive differs from its frozen identity")
    recorded = json.loads(summary)
    source = json.loads((SOURCE/"protocol.json").read_bytes())
    states = list(recorded["state_caps"])
    payoffs = {"hold":["0"]*len(states)}
    for name, supplier in source["sources"].items():
        for racks in range(1,source["fixed"]["site"]+1):
            values = []
            for state in states:
                day = source["workload"][state.rsplit("/",1)[1]]
                cap = recorded["state_caps"][state][name]["cap"]
                values.append(str(racks*(day["revenue"]-supplier["cost"] if racks<=cap else -source["deposit"])))
            payoffs[f"{name}:{racks}"] = values
    return recorded,states,payoffs


def instances(config, states, payoffs):
    prior = [str(F(1,len(states)))]*len(states)
    target = [state==config["target"] for state in states]
    for menu, available in (
        ("local_only",{a:u for a,u in payoffs.items() if a=="hold" or a.startswith("local:")}),
        ("both_sources",payoffs),
    ):
        for p in config["accuracies"]:
            yield menu,p,{"prior":prior,"payoffs":available,"likelihoods":binary(target,F(p))}
        yield menu,"concurrency",{"prior":prior,"payoffs":available,
                                  "likelihoods":binary([s.endswith("/high") for s in states],F(1))}
        yield menu,"full_revelation",{"prior":prior,"payoffs":available,"likelihoods":reveal(states)}
    counter = config["counterexample"]
    for menu, available in (("outside_before",counter["payoffs"]),
                            ("outside_after",{**counter["payoffs"],**counter["added"]}),
                            ("negative_investment",counter["negative_investment_payoffs"])):
        likelihoods = reveal(["low","high"])
        yield menu,"full_revelation",{"prior":counter["prior"],"payoffs":available,"likelihoods":likelihoods}
        if menu!="negative_investment":
            yield menu,counter["accuracy"],{"prior":counter["prior"],"payoffs":available,
                                           "likelihoods":binary([False,True],F(counter["accuracy"]))}


def spending_gate(value, fee):
    net = F(value)-F(fee)
    return {"surplus":str(net),"decision":"buy-signal" if net>0 else "blind" if net<0 else "tie"}
