import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {planProgrammes} from "../../engine/episteme-multiclaim.mjs";

const at=(s)=>new URL(s,import.meta.url);
const settings=readFileSync(at("protocol.json"));
const noesis=readFileSync(at("../noesis-finite/protocol.json"));
const cfg=JSON.parse(settings);
const discovery=JSON.parse(noesis);
const dest=at("../evidence/"+cfg.id+"/");
const [mode,revision]=process.argv.slice(2);
if(!["run","verify"].includes(mode))throw new Error("Use run or verify.");
const file=name=>new URL(name,dest);
const frozen=mode==="run"?revision:JSON.parse(readFileSync(file("manifest.json"))).protocolCommit;
if(!/^[a-f0-9]{40}$/.test(frozen))throw new Error("An exact protocol commit is required.");
const start=performance.now();
const rows=Object.fromEntries(cfg.scenarios.map(s=>[s.id,planProgrammes(cfg,discovery,s)]));
const summary={id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,populations:{},contrasts:{}};
const avg=xs=>xs.length?xs.reduce((a,b)=>a+b,0)/xs.length:null;
for(const [id,records] of Object.entries(rows)){
  const estimates={};
  for(const arm of cfg.arms){
    estimates[arm]={};
    for(const field of Object.keys(records[0].outcomes[arm]).filter(k=>k!=="bits")){
      estimates[arm][field]=avg(records.map(x=>x.outcomes[arm][field]).filter(x=>x!==null));
    }
  }
  summary.populations[id]={n:records.length,gated:records.filter(x=>x.withheld).length,uniquePanelsPerProgramme:records[0].sourcePanels,estimates};
}
for(const cmp of [{id:"primary",...cfg.primary},...cfg.secondary]){
  const values=rows[cmp.scenario].map(x=>x.outcomes[cmp.treatment][cmp.outcome]-x.outcomes[cmp.comparator][cmp.outcome]);
  const estimate=avg(values);
  const se=Math.sqrt(values.reduce((s,x)=>s+(x-estimate)**2,0)/(values.length*(values.length-1)));
  summary.contrasts[cmp.id]={...cmp,n:values.length,estimate,se,interval95:[estimate-cfg.critical*se,estimate+cfg.critical*se]};
}
const encode=value=>Buffer.from(JSON.stringify(value)+"\n");
const identity=bytes=>({bytes:bytes.length,sha256:createHash("sha256").update(bytes).digest("hex")});
const outputs={"summary.json":encode(summary),"programmes.ndjson":Buffer.from(
  Object.entries(rows).flatMap(([scenario,selected])=>selected.map((row,index)=>JSON.stringify({scenario,index,...row}))).join("\n")+"\n")};
outputs["manifest.json"]=encode({id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,status:"completed",protocolCommit:frozen,
  protocol:identity(settings),inputs:{noesis:identity(noesis)},outputs:Object.fromEntries(Object.entries(outputs).map(([name,data])=>[name,identity(data)]))});
if(mode==="run")mkdirSync(dest);
for(const [name,data] of Object.entries(outputs)){
  if(mode==="run")writeFileSync(file(name),data,{flag:"wx"});
  else if(!readFileSync(file(name)).equals(data))throw new Error("Archive mismatch "+name);
}
console.log(JSON.stringify({mode,programmes:cfg.scenarios.length*cfg.programmes,primary:summary.contrasts.primary,
  runtimeMs:Math.round(performance.now()-start)}));
