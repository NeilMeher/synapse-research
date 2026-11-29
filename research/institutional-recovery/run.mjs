import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {institutionalFixtures} from "../../engine/institutional-contracts.mjs";
import {runRecovery} from "../../engine/institutional-recovery.mjs";
import {Moments} from "../../engine/statistics.mjs";

const root=new URL("../../",import.meta.url);
const protocolPath="research/institutional-recovery/protocol.json";
const bytes=path=>readFileSync(new URL(path,root));
const [mode,revision]=process.argv.slice(2);
const configBytes=bytes(protocolPath),cfg=JSON.parse(configBytes);
const fixtureBytes=bytes(cfg.supportingFixtures);
const hash=data=>({bytes:data.length,sha256:createHash("sha256").update(data).digest("hex")});
const json=value=>Buffer.from(JSON.stringify(value)+"\n");
const fixture=()=>institutionalFixtures(JSON.parse(fixtureBytes));
if(mode==="fixtures"){
  process.stdout.write(json(fixture()));
  process.exit(0);
}
if(!["run","verify","development"].includes(mode))throw new Error("Use fixtures, development, run <commit>, or verify.");
const target=new URL("research/evidence/"+cfg.id+"/",root);
const stored=file=>readFileSync(new URL(file,target));
const frozen=mode==="run"?revision:mode==="verify"?JSON.parse(stored("manifest.json")).protocolCommit:null;
if(mode!=="development"&&!/^[0-9a-f]{40}$/.test(frozen))throw new Error("An exact freeze commit is required.");
if(mode==="run"){
  for(const [path,data] of [[protocolPath,configBytes],[cfg.supportingFixtures,fixtureBytes]]){
    if(!execFileSync("git",["show",frozen+":"+path],{cwd:root}).equals(data))
      throw new Error("Frozen study input differs: "+path);
  }
}

const development=JSON.parse(bytes("research/institutional-recovery/development.json"));
const active=mode==="development"?{...cfg,...development}:cfg;
const mean=rows=>rows.reduce((a,b)=>a+b,0)/rows.length;
const actual=Object.fromEntries(active.scenarios.map(sc=>{
  const data=runRecovery(active,sc,sc.worlds??active.worlds,sc.seed??active.seed);
  if(sc.id==="uninformative"){
    for(const world of data.worlds)for(const [left,right] of [["trigger","maskedTrigger"],["calendar","maskedCalendar"]]){
      const {trace:unmasked,...totals}=world.arms[left];
      const {trace:masked,...blind}=world.arms[right];
      if(unmasked.replace(/[ab]/g,"m")!==masked||JSON.stringify(totals)!==JSON.stringify(blind))
        throw new Error("The chance diagnostic changed actions or outcomes.");
    }
  }
  return [sc.id,data];
}));
const summary={id:cfg.id,evidence:cfg.evidence,stage:mode==="development"?"development":cfg.stage,scenarios:{},contrasts:{}};
for(const [id,{plans,qualification,initialBeliefs,worlds}] of Object.entries(actual)){
  const averages=Object.fromEntries(cfg.arms.map(arm=>{
    const values=worlds.map(w=>w.arms[arm]);
    const metrics=Object.fromEntries(["buyer","supplier","welfare","trades","audits","exclusion","everHighTrade",
      "firstHighTrade","cashTokens","delivered","destroyed"].map(key=>[key,mean(values.map(x=>x[key]))]));
    metrics.auditDates=Array.from({length:cfg.horizon-1},(_,t)=>values.filter(x=>x.auditDate===t).length);
    metrics.buyerLosesVsCalendar=mean(worlds.map(w=>Number(w.arms[arm].buyer<w.arms.calendar.buyer-cfg.tolerance)));
    metrics.supplierLosesVsCalendar=mean(worlds.map(w=>Number(w.arms[arm].supplier<w.arms.calendar.supplier-cfg.tolerance)));
    return [arm,metrics];
  }));
  summary.scenarios[id]={worlds:worlds.length,plans,qualification,initialBeliefs,averages};
}
for(const comparison of [cfg.primary,...cfg.secondary]){
  const {id,scenario,outcome,terms}=comparison;
  const moments=new Moments();
  for(const world of actual[scenario].worlds)
    moments.add(Object.entries(terms).reduce((sum,[arm,weight])=>sum+weight*world.arms[arm][outcome],0));
  const stats=moments.summary(cfg.critical,-Infinity,Infinity);
  summary.contrasts[id]={...comparison,...stats};
}
if(mode==="development"){
  process.stdout.write(json(summary));
  process.exit(0);
}

const assets={"summary.json":json(summary),"fixtures.json":json(fixture()),
  "worlds.ndjson":Buffer.from(Object.entries(actual).flatMap(([scenario,{worlds}])=>
    worlds.map((world,index)=>JSON.stringify({scenario,index,...world}))).join("\n")+"\n")};
assets["manifest.json"]=json({id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,status:"completed",
  protocolCommit:frozen,protocol:hash(configBytes),inputs:{contracts:hash(fixtureBytes)},
  companion:[{id:"axiom-institutional-contracts-003",evidence:"A"},{id:"institutional-information-externalities-001",evidence:"A"}],
  outputs:Object.fromEntries(Object.entries(assets).map(([name,data])=>[name,hash(data)]))});
if(mode==="run")mkdirSync(target);
for(const [name,data] of Object.entries(assets)){
  if(mode==="run")writeFileSync(new URL(name,target),data,{flag:"wx"});
  else if(!stored(name).equals(data))throw new Error("Recorded study differs: "+name);
}
console.log(JSON.stringify({mode,worlds:Object.values(actual).reduce((sum,row)=>sum+row.worlds.length,0),
  primary:summary.contrasts.timing,secondary:summary.contrasts.increment}));
