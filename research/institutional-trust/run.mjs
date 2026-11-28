import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {runInstitutional} from "../../engine/institutional-trust.mjs";

const recipe=new URL("protocol.json",import.meta.url);
const input=readFileSync(recipe);
const cfg=JSON.parse(input);
const root=new URL("../evidence/"+cfg.id+"/",import.meta.url);
const path=name=>new URL(name,root);
const [mode,revision]=process.argv.slice(2);
const mean=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
if(mode==="development"){
 const {seed,worlds:n}=cfg.development;
 const worlds=runInstitutional(cfg,cfg.scenarios[0],{seed,n});
 console.log(JSON.stringify({mode,n,paidAuditCount:mean(worlds.map(w=>w["delivery/audited"].measures.audits)),
  passiveReentry:mean(worlds.map(w=>w["delivery/passive"].measures.recoveryShare)),
  auditedReentry:mean(worlds.map(w=>w["delivery/audited"].measures.recoveryShare))}));
 process.exit(0);
}
if(!["run","verify"].includes(mode))throw new Error("Use development, run or verify.");
const commit=mode==="run"?revision:JSON.parse(readFileSync(path("manifest.json"))).protocolCommit;
if(!/^[a-f0-9]{40}$/.test(commit))throw new Error("An exact freeze commit is required.");
const byScenario=Object.fromEntries(cfg.scenarios.map(s=>[s.id,runInstitutional(cfg,s)]));
const summary={id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,worldsPerScenario:cfg.worlds,stats:{},contrasts:{}};
for(const [id,worlds] of Object.entries(byScenario)){
 const result={};
 for(const [arm,first] of Object.entries(worlds[0])){
  const passive=arm.split("/")[0]+"/passive";
  result[arm]=Object.fromEntries(Object.keys(first.measures).map(key=>[key,mean(worlds.map(w=>w[arm].measures[key]))]));
  result[arm].individualLoss=Object.fromEntries(["buyerUtility","supplier0","supplier1"].map(key=>
    [key,mean(worlds.map(w=>Number(w[arm].measures[key]<w[passive].measures[key])))]));
 }
 summary.stats[id]=result;
}
for(const c of [cfg.primary,...cfg.secondary]){
 const rows=byScenario[c.scenario];
 const values=rows.map(m=>m[c.treatment].measures[c.outcome]-m[c.comparator].measures[c.outcome]);
 const est=mean(values);
 const se=Math.sqrt(values.reduce((s,x)=>s+(x-est)**2,0)/(values.length*(values.length-1)));
 summary.contrasts[c.id]={...c,n:values.length,estimate:est,se,interval95:[est-cfg.critical*se,est+cfg.critical*se]};
}
const encode=value=>Buffer.from(JSON.stringify(value)+"\n");
const identity=bytes=>({bytes:bytes.length,sha256:createHash("sha256").update(bytes).digest("hex")});
const output={"summary.json":encode(summary),"worlds.ndjson":Buffer.from(Object.entries(byScenario).flatMap(([scenario,worlds])=>
 worlds.map((arms,index)=>JSON.stringify({scenario,index,arms}))).join("\n")+"\n")};
output["manifest.json"]=encode({id:cfg.id,evidence:cfg.evidence,status:"completed",protocolCommit:commit,
 protocol:identity(input),outputs:Object.fromEntries(Object.entries(output).map(([key,data])=>[key,identity(data)]))});
if(mode==="run")mkdirSync(root);
for(const [file,bytes] of Object.entries(output)){
 if(mode==="run")writeFileSync(path(file),bytes,{flag:"wx"});
 else if(!readFileSync(path(file)).equals(bytes))throw new Error("Archive mismatch "+file);
}
console.log(JSON.stringify({mode,worlds:cfg.scenarios.length*cfg.worlds,primary:summary.contrasts.reentry}));
