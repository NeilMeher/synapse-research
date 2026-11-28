import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {exactCapacityFixture,infrastructureStudy} from "../../engine/infrastructure-capacity.mjs";

const [mode,revision]=process.argv.slice(2);
if(mode==="fixtures"){
  console.log(JSON.stringify(exactCapacityFixture()));
  process.exit(0);
}
if(!["run","verify"].includes(mode))throw new Error("Use fixtures, run <protocol commit>, or verify.");
const protocolPath="research/infrastructure-capacity/protocol.json";
const root=new URL("../../",import.meta.url);
const load=path=>readFileSync(new URL(path,root));
const protocol=load(protocolPath);
const config=JSON.parse(protocol);
const target=new URL("../evidence/"+config.id+"/",import.meta.url);
const archive=new URL("manifest.json",target);
const frozen=mode==="run"?revision:JSON.parse(readFileSync(archive)).protocolCommit;
if(!/^[0-9a-f]{40}$/.test(frozen))throw new Error("An exact protocol commit is required.");
const pinned=Object.fromEntries(Object.entries(config.inputs).map(([key,path])=>[key,load(path)]));
if(mode==="run"){
  for(const [commit,path,data] of [
    [frozen,protocolPath,protocol],
    ...Object.entries(config.inputs).map(([key,path])=>[config.inputCommit,path,pinned[key]])
  ]){
    const original=execFileSync("git",["show",commit+":"+path],{cwd:root});
    if(!original.equals(data))throw new Error("Frozen input mismatch: "+path);
  }
}

const summary=infrastructureStudy(config,Object.fromEntries(Object.entries(pinned).map(([key,data])=>[key,JSON.parse(data)])));
const json=value=>Buffer.from(JSON.stringify(value)+"\n");
const hash=bytes=>({bytes:bytes.length,sha256:createHash("sha256").update(bytes).digest("hex")});
const result=json(summary);
const manifest=json({id:config.id,evidence:config.evidence,stage:config.phase,status:"completed",protocolCommit:frozen,
  protocol:hash(protocol),inputs:Object.fromEntries(Object.entries(pinned).map(([name,bytes])=>[name,hash(bytes)])),
  outputs:{"summary.json":hash(result)}});
if(mode==="run")mkdirSync(target);
for(const [name,bytes] of [["summary.json",result],["manifest.json",manifest]]){
  const path=new URL(name,target);
  if(mode==="run")writeFileSync(path,bytes,{flag:"wx"});
  else if(!readFileSync(path).equals(bytes))throw new Error("Archive mismatch: "+name);
}
console.log(JSON.stringify({mode,candidates:summary.cases.reduce((n,row)=>n+row.candidates.length,0),
  selected:Object.fromEntries(summary.cases.map(row=>[row.id,row.selectedRacks])),
  derivativeError:summary.sensitivity.error,historicalIdentification:summary.history.identification}));
