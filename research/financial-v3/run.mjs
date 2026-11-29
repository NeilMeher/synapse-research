import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {financialStudy} from "../../engine/endogenous-liquidity.mjs";

const root=new URL("../../",import.meta.url);
const protocolPath="research/financial-v3/protocol.json";
const read=path=>readFileSync(new URL(path,root));
const bytes=read(protocolPath);
const config=JSON.parse(bytes);
const [mode,revision]=process.argv.slice(2);
if (!["run","verify"].includes(mode)) throw new Error("Use run <freeze revision> or verify.");
const directory="research/evidence/"+config.id+"/";
const manifestPath=directory+"manifest.json";
const frozen=mode==="run"?revision:JSON.parse(read(manifestPath)).protocolCommit;
if (!/^[a-f0-9]{40}$/.test(frozen)) throw new Error("An exact protocol revision is required.");
const shallow=execFileSync("git",["rev-parse","--is-shallow-repository"],{cwd:root,encoding:"utf8"}).trim()==="true";
if ((mode==="run"||!shallow)&&!execFileSync("git",["show",frozen+":"+protocolPath],{cwd:root}).equals(bytes)) {
  throw new Error("Protocol differs from frozen input.");
}
const output=financialStudy(config);
const {adoption,...study}=output;
const encode=value=>Buffer.from(JSON.stringify(value)+"\n");
const hash=value=>({bytes:value.length,sha256:createHash("sha256").update(value).digest("hex")});
const assets={"study.json":encode(study),"adoption.json":encode(adoption)};
assets["manifest.json"]=encode({id:config.id,evidence:config.evidence,stage:config.stage,status:"completed",
  protocolCommit:frozen,protocol:hash(bytes),companion:[{id:config.adoption.id,evidence:"A"}],
  outputs:Object.fromEntries(Object.entries(assets).map(([name,data])=>[name,hash(data)]))});
if (mode==="run") mkdirSync(new URL(directory,root));
for (const [name,data] of Object.entries(assets)) {
  const path=directory+name;
  if (mode==="run") writeFileSync(new URL(path,root),data,{flag:"wx"});
  else if (!read(path).equals(data)) throw new Error("Archive differs: "+path);
}
console.log(JSON.stringify({mode,contrast:study.contrast,
  equilibria:Object.fromEntries(Object.entries(adoption).filter(([name])=>name!=="id")
    .map(([name,cell])=>[name,cell.equilibria]))}));
