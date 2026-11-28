import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {pairedEpisodes} from "../../engine/market-fragility.mjs";

const recipe=new URL("protocol.json",import.meta.url);
const bytes=readFileSync(recipe),cfg=JSON.parse(bytes);
const output=new URL("../evidence/"+cfg.id+"/",import.meta.url);
const path=f=>new URL(f,output);
const [mode,revision]=process.argv.slice(2);
if(mode==="development"){
 const run=pairedEpisodes(cfg,{seed:cfg.development.seed,n:cfg.development.trials});
 console.log(JSON.stringify({mode,n:run.length,exampleFill:run[0]["deep/shared"].measure.filled,
  zeroImpact:run.every(row=>row["zero/shared"].trace.every(step=>step.midpoint===cfg.anchor))}));
 process.exit(0);
}
if(!["run","verify"].includes(mode))throw new Error("Use development, run or verify.");
const before=performance.now();
const frozen=mode==="run"?revision:JSON.parse(readFileSync(path("manifest.json"))).protocolCommit;
if(!/^[a-f0-9]{40}$/.test(frozen))throw new Error("An exact protocol commit is required.");
const rows=pairedEpisodes(cfg);
const avg=xs=>xs.length?xs.reduce((a,b)=>a+b,0)/xs.length:null;
const measure=arm=>Object.keys(rows[0][arm].measure);
const results={id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,n:rows.length,arms:{},contrasts:{}};
for(const {id} of cfg.regimes)results.arms[id]=Object.fromEntries(measure(id).map(key=>[key,
 avg(rows.map(row=>row[id].measure[key]).filter(x=>x!==null))]));
for(const c of cfg.contrasts){
 const values=rows.map(row=>Object.entries(c.coefficients).reduce((sum,[arm,weight])=>sum+weight*row[arm].measure[c.metric],0));
 const estimate=avg(values);
 const se=Math.sqrt(values.reduce((s,x)=>s+(x-estimate)**2,0)/(rows.length*(rows.length-1)));
 results.contrasts[c.id]={...c,n:rows.length,estimate,se,interval95:[estimate-cfg.critical*se,estimate+cfg.critical*se]};
}
const compact=Object.fromEntries(Object.keys(rows[0]).map(arm=>[arm,rows[0][arm]]));
const json=x=>Buffer.from(JSON.stringify(x)+"\n");
const hash=x=>({bytes:x.length,sha256:createHash("sha256").update(x).digest("hex")});
const assets={"summary.json":json(results),"first-replays.json":json(compact),
 "episodes.ndjson":Buffer.from(rows.map((row,index)=>JSON.stringify({index,
 arms:Object.fromEntries(Object.entries(row).map(([arm,r])=>[arm,{measure:r.measure,ledger:r.ledger,profits:r.profits}]))})).join("\n")+"\n")};
assets["manifest.json"]=json({id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,status:"completed",protocolCommit:frozen,
 protocol:hash(bytes),outputs:Object.fromEntries(Object.entries(assets).map(([name,b])=>[name,hash(b)]))});
if(mode==="run")mkdirSync(output);
for(const [name,b] of Object.entries(assets)){
 if(mode==="run")writeFileSync(path(name),b,{flag:"wx"});
 else if(!readFileSync(path(name)).equals(b))throw new Error("Archive mismatch "+name);
}
console.log(JSON.stringify({mode,n:rows.length,armCount:cfg.regimes.length,runtimeMs:Math.round(performance.now()-before),
 reflex:results.contrasts.reflex,capital:results.contrasts.capital,interaction:results.contrasts.integrated}));
