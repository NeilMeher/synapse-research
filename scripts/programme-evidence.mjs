import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {existsSync,readFileSync,readdirSync} from "node:fs";
import {posix} from "node:path";
import {pathToFileURL} from "node:url";
import {laboratories,researchStudies} from "../apps/web/research-registry.mjs";

const root=new URL("../",import.meta.url);
const file=path=>new URL(path,root);
const read=path=>JSON.parse(readFileSync(file(path)));
const digest=path=>{
  const bytes=readFileSync(file(path));
  return {bytes:bytes.length,sha256:createHash("sha256").update(bytes).digest("hex")};
};

export function archiveInventory(){
  const groups={
    computational:readdirSync(file("results/")).filter(name=>name.endsWith(".manifest.json")).map(name=>"results/"+name),
    empirical:readdirSync(file("empirical/archives/"),{withFileTypes:true}).filter(entry=>entry.isDirectory())
      .map(entry=>"empirical/archives/"+entry.name+"/manifest.json"),
    research:readdirSync(file("research/evidence/"),{withFileTypes:true}).filter(entry=>entry.isDirectory())
      .map(entry=>"research/evidence/"+entry.name+"/manifest.json")
  };
  return Object.fromEntries(Object.entries(groups).map(([group,paths])=>[group,paths.sort().map(manifest=>{
    const record=read(manifest);
    const id=record.id??record.experimentId??record.execution?.studyId??manifest;
    const outputs=group==="computational"?(record.outputs??[record.output]):
      Object.entries(record.outputs).map(([name,entry])=>({...entry,path:posix.join(posix.dirname(manifest),name)}));
    if(!outputs.length)throw new Error("No outputs in "+manifest);
    for(const {path,sha256,bytes} of outputs){
      const actual=digest(path);
      if(actual.sha256!==sha256||actual.bytes!==bytes)throw new Error("Archive integrity failure: "+path);
    }
    return {id,manifest,...digest(manifest),outputs};
  })]));
}

function pointer(document,path){
  return path.slice(1).split("/").map(part=>part.replaceAll("~1","/").replaceAll("~0","~")).reduce((value,key)=>{
    if(value===null||typeof value!=="object"||!Object.hasOwn(value,key))throw new Error("Missing archive field "+path);
    return value[key];
  },document);
}

export function verifiedClaims(inventory=archiveInventory()){
  const registry=read("research/claim-ledger.json");
  const records=Object.values(inventory).flat();
  if(new Set(registry.claims.map(claim=>claim.id)).size!==registry.claims.length||
    laboratories.some(lab=>!registry.claims.some(claim=>claim.lab===lab.name)))
    throw new Error("Invalid claim coverage.");
  const claims=registry.claims.map(({metrics,archive,...claim})=>{
    const entry=records.find(record=>record.outputs.some(output=>output.path===archive));
    if(!entry||!registry.evidence[claim.class])throw new Error("Claim has no classified archive: "+claim.id);
    for(const path of [claim.protocol,claim.report])if(!existsSync(file(path)))throw new Error("Missing claim source "+path);
    const document=read(archive);
    const measures=metrics.map(([label,locator,format])=>{
      const observed=pointer(document,locator);
      const value=format==="length"&&Array.isArray(observed)?observed.length:observed;
      const values=Array.isArray(value)?value:[value];
      if(!values.length||values.some(item=>typeof item!=="string"&&!Number.isFinite(item)))
        throw new Error("Unsupported claim measure "+claim.id+" at "+locator);
      return {label,locator,format,value};
    });
    return {...claim,archive,manifest:entry.manifest,measures};
  });
  return {...registry,claims};
}

function verifyAnchoredInventory(inventory){
  const snapshot=read("research/programme-checkpoint.json");
  for(const [group,records] of Object.entries(snapshot.archiveInventory)){
    const current=new Map(inventory[group].map(item=>[item.manifest,item]));
    for(const record of records){
      const found=current.get(record.manifest);
      if(!found||found.sha256!==record.sha256||found.bytes!==record.bytes)
        throw new Error("Archive manifest differs from the evidence checkpoint: "+record.manifest);
    }
  }
}

export function evidenceCheckpoint(inventory=archiveInventory()){
  const claims=verifiedClaims(inventory);
  return {foundationalStudies:researchStudies.map(study=>({lab:study.name,id:study.id,archives:study.studyIds})),
    laboratories:laboratories.map(({name})=>name),
    claims:claims.claims.map(({id,study,class:evidence})=>({id,study,evidence})),
    archiveInventory:inventory};
}

function checkProtocolHistory(revision,inventory){
  if(!/^[0-9a-f]{40}$/.test(revision??""))throw new Error("Use an exact evidence anchor revision.");
  const readCommit=(commit,path,bytes)=>execFileSync("git",["show",commit+":"+path],{
    cwd:root,stdio:["ignore","pipe","ignore"],maxBuffer:bytes+1024
  });
  const protocols=["research/adaptive-trust/fixtures.json","research/adaptive-trust/development.json",
    "research/axiom-trust-fixture.json",...["axiom-strategic","belief-dynamics","episteme-multiclaim",
      "institutional-trust","institutional-recovery","institutional-continuation","market-fragility","financial-v3","mirage-measurement","morpheus-confirmatory","noesis-finite",
      "scientia-adaptive","infrastructure-capacity"].map(name=>"research/"+name+"/protocol.json")];
  const byHash=new Map(protocols.map(path=>[digest(path).sha256,path]));
  const checked=[];
  for(const record of Object.values(inventory).flat()){
    for(const {path,sha256,bytes} of [{path:record.manifest,...record},...record.outputs]){
      const pinned=readCommit(revision,path,bytes);
      if(pinned.length!==bytes||createHash("sha256").update(pinned).digest("hex")!==sha256)
        throw new Error("Archive is absent from evidence anchor: "+path);
    }
    const manifest=read(record.manifest);
    if(manifest.protocol?.sha256&&manifest.protocolCommit){
      const path=byHash.get(manifest.protocol.sha256);
      if(!path||!readCommit(manifest.protocolCommit,path,manifest.protocol.bytes).equals(readFileSync(file(path))))
        throw new Error("Protocol did not match its declared freeze: "+record.id);
      checked.push({id:record.id,path,commit:manifest.protocolCommit,...manifest.protocol});
    }
  }
  return checked;
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const inventory=archiveInventory();
  const {claims}=verifiedClaims(inventory);
  if(process.argv[2]==="checkpoint"){
    const evidenceRevision=process.argv[3];
    const protocolHistory=checkProtocolHistory(evidenceRevision,inventory);
    console.log(JSON.stringify({
      status:"provisional",evidenceRevision,protocolHistory,humanReview:"pending",
      openGates:["Cross-language extraction confounding and independent bilingual verification",
        "Claim-specific adequacy under an omitted generator",
        "Site-specific capacity and procurement mapping", "Compatible historical corridor panel"],
      ...evidenceCheckpoint(inventory)
    },null,2));
  }
  else if(process.argv[2]==="inventory")console.log(JSON.stringify(evidenceCheckpoint(inventory),null,2));
  else if(process.argv[2]==="verify"){
    verifyAnchoredInventory(inventory);
    for(const [group,records] of Object.entries(inventory)){
      console.log(group,records.length+" manifests",records.reduce((n,record)=>n+record.outputs.length,0)+" hashed outputs");
    }
    console.log("Verified "+claims.length+" registered claim references across "+laboratories.length+" laboratories.");
  }else throw new Error("Use verify, inventory or checkpoint <evidence revision>.");
}
