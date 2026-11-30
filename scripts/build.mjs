import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {cpSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync} from "node:fs";
import {posix} from "node:path";
import {validateResults} from "../engine/contracts.mjs";
import {journeys,laboratories,researchStudies,registryVersion} from "../apps/web/research-registry.mjs";
import {buildKnowledge,evidenceClass,findings,keyMeasurements} from "../apps/web/knowledge.mjs";
import {archiveInventory,verifiedClaims} from "./programme-evidence.mjs";

const root = new URL("../", import.meta.url);
const from = path => new URL(path, root);
const output = path => from("dist/" + path);
const text = path => readFileSync(from(path), "utf8");
const result = validateResults(JSON.parse(text("results/confirmatory.json")));
const manifest = JSON.parse(text("results/confirmatory.manifest.json"));
if (result.config.experimentId !== manifest.experimentId || manifest.status !== "completed") {
  throw new Error("The release artifacts do not identify a completed confirmatory run.");
}

const copies = [];
for (const file of readdirSync(from("apps/web/"))) copies.push(["apps/web/" + file, file]);
for (const file of readdirSync(from("engine/"))) {
  if (["echo.mjs", "echo-public.mjs", "contracts.mjs", "dependence.mjs", "confidence.mjs", "statistics.mjs", "memory.mjs", "morpheus.mjs", "discovery.mjs", "noesis.mjs", "scientia.mjs", "market.mjs", "information.mjs", "episteme.mjs", "validation.mjs", "axiom.mjs", "game-theory.mjs", "civilizations.mjs", "resources.mjs", "polis.mjs", "polis2.mjs", "artha.mjs", "energia.mjs", "nexus.mjs", "chronos.mjs"].includes(file)) copies.push(["engine/" + file, "engine/" + file]);
}
for (const study of researchStudies) {
  for (const [offset,phase] of study.archivePhases.entries()) {
    const base=study.archiveStem+phase;
    const resultPath="results/"+base+".json";
    const manifestPath="results/"+base+".manifest.json";
    const manifest=JSON.parse(text(manifestPath));
    const recorded=manifest.output??manifest.outputs?.find(output=>output.path===resultPath);
    const bytes=readFileSync(from(resultPath));
    if (manifest.status!=="completed" || (manifest.id??manifest.experimentId)!==study.studyIds[offset] ||
      recorded?.path!==resultPath || recorded.bytes!==bytes.length ||
      createHash("sha256").update(bytes).digest("hex")!==recorded.sha256) {
      throw new Error("Unverified public archive "+base);
    }
    for (const file of [base+".json",base+".manifest.json"]) {
      copies.push(["results/"+file,"data/"+file],["results/"+file,"results/"+file]);
    }
  }
  copies.push([study.manuscript,study.manuscript],[study.learning,study.learning]);
  for(const path of [study.config,study.pilotConfig,...(study.assets??[])])if(path)copies.push([path,path]);
}
const empiricalRoot="empirical/archives/mirage-empirical-pilot-001/";
const empiricalManifest=JSON.parse(text(empiricalRoot+"manifest.json"));
if(empiricalManifest.status!=="completed"||empiricalManifest.execution.classification!=="exploratory-actual-model"||
    empiricalManifest.execution.studyId!=="mirage-empirical-pilot-001")throw new Error("Wrong empirical archive classification");
for(const name of ["analysis.json","responses.ndjson","scores.json"]){
  const file=empiricalRoot+name;
  const bytes=readFileSync(from(file)), recorded=empiricalManifest.outputs[name];
  if(recorded?.bytes!==bytes.length||recorded.sha256!==createHash("sha256").update(bytes).digest("hex")){
    throw new Error("Unverified empirical archive "+name);
  }
  copies.push([file,file]);
}
for(const [file,hash] of [
  ["empirical/datasets/pilot.tasks.json",empiricalManifest.execution.datasetSha256],
  ["empirical/datasets/pilot.key.json",empiricalManifest.execution.groundTruthSha256],
  ["empirical/prompt-v2.json",empiricalManifest.execution.promptSha256],
  ["empirical/mirage-pilot-v1.json",empiricalManifest.execution.configSha256],
  ["research/mirage-empirical-protocol.md",empiricalManifest.execution.protocolSha256],
]){
  if(createHash("sha256").update(readFileSync(from(file))).digest("hex")!==hash)throw new Error("Unverified empirical input "+file);
  if(!file.startsWith("research/"))copies.push([file,file]);
}
for(const file of [empiricalRoot+"manifest.json","schemas/empirical-response-v1.json"])copies.push([file,file]);
const robustnessId="mirage-empirical-robustness-002";
const robustnessRoot="empirical/archives/"+robustnessId+"/";
const robustnessManifest=JSON.parse(text(robustnessRoot+"manifest.json"));
if(robustnessManifest.status!=="completed"||robustnessManifest.classification!=="registered-actual-model"||
  robustnessManifest.execution.studyId!==robustnessId||robustnessManifest.planned!==512){
  throw new Error("The registered robustness archive is unavailable or incomplete.");
}
for(const name of ["responses.ndjson","scores.json","analysis.json"]){
  const file=robustnessRoot+name, bytes=readFileSync(from(file)), expected=robustnessManifest.outputs[name];
  if(expected?.bytes!==bytes.length||expected.sha256!==createHash("sha256").update(bytes).digest("hex")){
    throw new Error("Unverified robustness result "+name);
  }
  copies.push([file,file]);
}
const robustInputs="empirical/robustness/inputs/";
for(const file of [robustInputs+"heldout.tasks.json",robustInputs+"heldout.keys.json",robustInputs+"heldout.schedule.json",
  robustInputs+"heldout.balance.json","empirical/robustness/protocol.json","empirical/robustness/prompt.json",
  "empirical/mirage-pilot-v1.json","research/mirage-robustness-protocol.md"]){
  const sha=robustnessManifest.execution.files[posix.basename(file)];
  if(createHash("sha256").update(readFileSync(from(file))).digest("hex")!==sha){
    throw new Error("Unverified robustness input "+file);
  }
  if(!file.startsWith("research/")&&file!=="empirical/mirage-pilot-v1.json")copies.push([file,file]);
}
for(const file of [robustnessRoot+"manifest.json","schemas/empirical-robustness-v1.json","empirical/robustness/reference.py",
  "empirical/robustness/audit-pilot-001.json"])copies.push([file,file]);
const developmentRoot="empirical/archives/"+robustnessId+"-development/";
const devManifest=JSON.parse(text(developmentRoot+"manifest.json"));
if(devManifest.classification!=="development-actual-model")throw new Error("Wrong development evidence class");
for(const name of ["responses.ndjson","scores.json","manifest.json"]){
  const file=developmentRoot+name, bytes=readFileSync(from(file)), expected=devManifest.outputs[name];
  if(name!=="manifest.json"&&(expected?.bytes!==bytes.length||expected.sha256!==createHash("sha256").update(bytes).digest("hex"))){
    throw new Error("Unverified development evidence "+name);
  }
  copies.push([file,file]);
}
const decodingId="mirage-empirical-decoding-004";
for(const [id,classification,count] of [[decodingId,"registered-actual-model",192],
  [decodingId+"-development","development-actual-model",16]]){
  const dir="empirical/archives/"+id+"/", manifest=JSON.parse(text(dir+"manifest.json"));
  if(manifest.classification!==classification||manifest.execution.studyId!==decodingId||
    manifest.planned!==count||manifest.status!=="completed")throw new Error("Unverified MIRAGE decoding evidence "+id);
  const outputs=["responses.ndjson","scores.json","schedule.json"];
  if(classification==="registered-actual-model")outputs.push("analysis.json");
  for(const name of outputs){
    const source=dir+name, data=readFileSync(from(source)), expected=manifest.outputs[name];
    if(expected?.bytes!==data.length||expected.sha256!==createHash("sha256").update(data).digest("hex")){
      throw new Error("Unverified decoding artifact "+source);
    }
    copies.push([source,source]);
  }
  for(const [name,sha] of Object.entries(manifest.execution.files)){
    const sources={"protocol.json":"empirical/phase3/protocol.json","prompt.json":"empirical/robustness/prompt.json",
      "mirage-pilot-v1.json":"empirical/mirage-pilot-v1.json","mirage-decoding-protocol.md":"research/mirage-decoding-protocol.md"};
    const file=sources[name]??(name.startsWith("heldout.")?"empirical/robustness/inputs/"+name:"empirical/phase3/inputs/"+name);
    if(createHash("sha256").update(readFileSync(from(file))).digest("hex")!==sha)throw new Error("Unverified decoding input "+name);
  }
  copies.push([dir+"manifest.json",dir+"manifest.json"]);
}
for(const file of ["empirical/phase3/reference.py","empirical/phase3/protocol.json","empirical/phase3/inputs/decoding.json",
  "empirical/phase3/inputs/cross-model.json","empirical/phase3/vulkan-development.json"])copies.push([file,file]);
const qwenDevId="mirage-empirical-cross-model-003-development";
const qwenDir="empirical/archives/"+qwenDevId+"/";
const qwenManifest=JSON.parse(text(qwenDir+"manifest.json"));
if(qwenManifest.classification!=="development-actual-model"||qwenManifest.execution.stage!=="qwen-development"||
  qwenManifest.actualResponses!==12||qwenManifest.status!=="completed"||qwenManifest.capabilityGate.passed!==false){
  throw new Error("The Qwen development evidence envelope differs");
}
for(const name of ["responses.ndjson","scores.json","schedule.json"]){
  const file=qwenDir+name, data=readFileSync(from(file)), entry=qwenManifest.outputs[name];
  if(entry?.bytes!==data.length||entry.sha256!==createHash("sha256").update(data).digest("hex")){
    throw new Error("Unverified Qwen development output "+file);
  }
  copies.push([file,file]);
}
for(const [name,sha] of Object.entries(qwenManifest.execution.files)){
  const aliases={"protocol.json":"empirical/phase3/protocol.json","prompt.json":"empirical/robustness/prompt.json",
    "mirage-pilot-v1.json":"empirical/mirage-pilot-v1.json","qwen-development.json":"empirical/phase3/inputs/qwen-development.json"};
  const file=aliases[name]??(name.endsWith(".md")?"research/"+name:"empirical/qwen/"+name);
  if(createHash("sha256").update(readFileSync(from(file))).digest("hex")!==sha)throw new Error("Unverified Qwen protocol input "+file);
}
for(const file of [qwenDir+"manifest.json","empirical/qwen/vulkan.json","empirical/qwen/vulkan-streamed.json",
  "empirical/qwen/mmap-startup-stop.json","empirical/qwen/capability-review.json","empirical/qwen/reference.py"]){
  copies.push([file,file]);
}
const echoPublicId="echo-public-empirical-001";
const echoPublicDir="empirical/archives/"+echoPublicId+"/";
const echoPublicManifest=JSON.parse(text(echoPublicDir+"manifest.json"));
if(echoPublicManifest.id!==echoPublicId||echoPublicManifest.companionStudy!=="echo-public-empirical-002"||
  echoPublicManifest.originalModelInferenceRequests!==0){
  throw new Error("Unexpected ECHO public empirical archive");
}
for(const [dir,entries] of [[echoPublicDir,echoPublicManifest.outputs],["empirical/echo-public/",echoPublicManifest.inputs]]){
  for(const [name,entry] of Object.entries(entries)){
    const file=posix.normalize(dir+name), data=readFileSync(from(file));
    if(entry.bytes!==data.length||entry.sha256!==createHash("sha256").update(data).digest("hex")){
      throw new Error("Unverified ECHO public empirical file "+file);
    }
    if(!name.startsWith("../"))copies.push([file,file]);
  }
}
for(const file of [echoPublicDir+"manifest.json","empirical/echo-public/reference.py",
  "empirical/echo-public/split.py","papers/echo-public.md","schemas/echo-public-predictions-v1.json"]){
  copies.push([file,file]);
}
const hindiId="echo-hindi-economics-001";
const trustId="morpheus-dynamic-trust-001";
const momentsId="echo-heterogeneous-moments-001";
const measurementId="mirage-measurement-synthesis-001";
const adaptiveId="morpheus-adaptive-mathematics-001";
const auditId="morpheus-adaptive-reliability-confirmatory-002";
const developmentId="morpheus-adaptive-development-001";
const tradeId="axiom-delayed-trade-fixture-001";
const strategicId="axiom-strategic-settlement-001";
const dynamicsId="belief-dynamics-001";
const finiteId="noesis-corrected-discovery-002";
const sequentialId="scientia-adaptive-verification-002";
const multiId="episteme-dependent-multiclaim-002";
const institutionId="institutional-trust-dynamics-001";
const recoveryId="institutional-selective-learning-003";
const continuationId="institutional-continuation-game-001";
const marketId="market-information-fragility-001";
const financialId="reflex-endogenous-liquidity-003";
const infrastructureId="nexus-ai-transition-002";
for(const [id,evidence,directory] of [
  [hindiId,"F","empirical/archives/"+hindiId+"/"],
  [momentsId,"A","research/evidence/"+momentsId+"/"],
  [trustId,"B","research/evidence/"+trustId+"/"],
  [measurementId,"F","research/evidence/"+measurementId+"/"],
  [adaptiveId,"A","research/evidence/"+adaptiveId+"/"],
  [auditId,"B","research/evidence/"+auditId+"/"],
  [developmentId,"B","research/evidence/"+developmentId+"/"],
  [tradeId,"A","research/evidence/"+tradeId+"/"],
  [strategicId,"A","research/evidence/"+strategicId+"/"],
  [dynamicsId,"A","research/evidence/"+dynamicsId+"/"],
  [finiteId,"A","research/evidence/"+finiteId+"/"],
  [sequentialId,"A","research/evidence/"+sequentialId+"/"],
  [multiId,"B","research/evidence/"+multiId+"/"],
  [institutionId,"B","research/evidence/"+institutionId+"/"],
  [recoveryId,"B","research/evidence/"+recoveryId+"/"],
  [continuationId,"A","research/evidence/"+continuationId+"/"],
  [marketId,"B","research/evidence/"+marketId+"/"],
  [financialId,"A","research/evidence/"+financialId+"/"],
  [infrastructureId,"C","research/evidence/"+infrastructureId+"/"],
]){
  const manifest=JSON.parse(text(directory+"manifest.json"));
  if(manifest.id!==id||manifest.evidence!==evidence||manifest.status!=="completed"){
    throw new Error("Unexpected second-generation evidence "+id);
  }
  for(const [name,entry] of Object.entries(manifest.outputs)){
    const file=directory+name, data=readFileSync(from(file));
    if(entry.bytes!==data.length||entry.sha256!==createHash("sha256").update(data).digest("hex")){
      throw new Error("Unverified second-generation output "+file);
    }
    copies.push([file,file]);
  }
  if(id===hindiId){
    for(const [name,entry] of Object.entries(manifest.inputs)){
      const file="empirical/echo-hindi/"+name, data=readFileSync(from(file));
      if(entry.bytes!==data.length||entry.sha256!==createHash("sha256").update(data).digest("hex")){
        throw new Error("Unverified cross-language input "+file);
      }
    }
  }
  const protocolPath={
    [measurementId]:"research/mirage-measurement/protocol.json",
    [adaptiveId]:"research/adaptive-trust/fixtures.json",
    [auditId]:"research/morpheus-confirmatory/protocol.json",
    [developmentId]:"research/adaptive-trust/development.json",
    [tradeId]:"research/axiom-trust-fixture.json",
    [strategicId]:"research/axiom-strategic/protocol.json",
    [dynamicsId]:"research/belief-dynamics/protocol.json",
    [finiteId]:"research/noesis-finite/protocol.json",
    [sequentialId]:"research/scientia-adaptive/protocol.json",
    [multiId]:"research/episteme-multiclaim/protocol.json",
    [institutionId]:"research/institutional-trust/protocol.json",
    [recoveryId]:"research/institutional-recovery/protocol.json",
    [continuationId]:"research/institutional-continuation/protocol.json",
    [marketId]:"research/market-fragility/protocol.json",
    [financialId]:"research/financial-v3/protocol.json",
    [infrastructureId]:"research/infrastructure-capacity/protocol.json",
  }[id];
  if(protocolPath){
    const data=readFileSync(from(protocolPath));
    if(!/^[a-f0-9]{40}$/.test(manifest.protocolCommit)||manifest.protocol.bytes!==data.length||
       manifest.protocol.sha256!==createHash("sha256").update(data).digest("hex")){
      throw new Error("Unverified research protocol "+id);
    }
  }
  const extraInputs={
    [finiteId]:{"fixtures.json":"research/noesis-finite/fixtures.json"},
    [sequentialId]:{noesisProtocol:"research/noesis-finite/protocol.json"},
    [multiId]:{noesis:"research/noesis-finite/protocol.json"},
    [recoveryId]:{contracts:"research/institutional-recovery/contracts.json"},
    [infrastructureId]:JSON.parse(text("research/infrastructure-capacity/protocol.json")).inputs,
  }[id]??{};
  for(const [name,path] of Object.entries(extraInputs)){
    const data=readFileSync(from(path));
    const entry=manifest.inputs[name];
    if(entry.bytes!==data.length||entry.sha256!==createHash("sha256").update(data).digest("hex")){
      throw new Error("Unverified cross-study input "+path);
    }
  }
  copies.push([directory+"manifest.json",directory+"manifest.json"]);
}
for(const file of ["sources.json","cohort.json","alignment.json","protocol.json","align.py","reference.py","run.mjs"]){
  const path="empirical/echo-hindi/"+file;
  copies.push([path,path]);
}
for(const [dir,files] of [["echo-moments",["protocol.json","compute.py","reference.py"]],
  ["morpheus-trust",["protocol.json","run.mjs","reference.py"]],
  ["mirage-measurement",["protocol.json","replay.py"]],
  ["adaptive-trust",["fixtures.json","evaluate.mjs","reference.py","development.json","development.mjs","development-reference.py"]],
  ["morpheus-confirmatory",["protocol.json","run.mjs","reference.py"]],
  ["axiom-strategic",["protocol.json","run.py","ledger.mjs"]],
  ["belief-dynamics",["protocol.json","reference.py","engine-check.mjs"]],
  ["noesis-finite",["protocol.json","fixtures.json","reference.py","study.py","engine-check.mjs"]],
  ["scientia-adaptive",["protocol.json","run.py","engine-check.mjs"]],
  ["episteme-multiclaim",["protocol.json","run.mjs","reference.py"]],
  ["institutional-trust",["protocol.json","run.mjs","reference.py"]],
  ["institutional-recovery",["protocol.json","development.json","development-summary.json","contracts.json","run.mjs","reference.py"]],
  ["institutional-continuation",["protocol.json","run.mjs","reference.py"]],
  ["market-fragility",["protocol.json","run.mjs","reference.py"]],
  ["financial-v3",["protocol.json","development.json","run.mjs","reference.py"]],
  ["infrastructure-capacity",["protocol.json","run.mjs","reference.py"]],
  ["iii-c-integrated",["protocol.md","protocol.json","domestic-worker-contract.md","review.md",
    "capacity.py","study.py","reference.py","verify.py","verify_domestic.py","archive/results.json","archive/manifest.json"]],
  ["iii-c-information",["protocol.md","protocol.json","worker-contract.md","kernel.py","reference.py","study.py","verify.py"]],
  ["iii-c-supplier",["protocol.md","protocol.json","run.py"]],
  ["iii-c-ledger",["protocol.md","protocol.json","run.py","solver.py"]],
  ["iii-c-temporal",["protocol.md","protocol.json","worker-contract.md","cuts.py","schedule.py","invest.py","reference.py","run.py"]],
  ["iii-b2-strategic-call",["protocol.md","protocol.json","worker-contract.md","market.py","reference.py","run.py","symmetric.py"]],
  ["iii-b2-hard-collateral",["protocol.md","protocol.json","worker-contract.md","run.py"]],
  ["iii-b2-transferable-rights",["protocol.md","protocol.json","worker-contract.md","run.py"]],
  ["iii-b2-dealer-quote",["protocol.md","protocol.json","worker-contract.md","run.py"]],
  ["iii-b2-technology-adoption",["protocol.md","protocol.json","worker-contract.md","run.py"]],
  ["iii-b2-price-inference",["protocol.md","protocol.json","run.py"]],
  ["iii-b2-endogenous-wealth",["protocol.md","protocol.json","worker-contract.md","market.py","run.py","audit.py","access-protocol.md","access-protocol.json","access.py"]],
  ["iii-e-cognition",["protocol.md","protocol.json","model-feasibility.json","model_pilot.py","worker-contract.md","run.py","reference.py","pilot_audit.py"]],
  ["iii-f-sentinel",["protocol.md","protocol.json","run.py","reference.py"]],
  ["iii-f-adaptive",["protocol.md","protocol.json","worker-contract.md","run.py","reference.py"]],
  ["iii-g-information",["protocol.md","protocol.json","worker-contract.md","run.py","reference.py"]]]){
  for(const name of files){
    const path="research/"+dir+"/"+name;
    copies.push([path,path]);
  }
}
copies.push(["engine/morpheus-trust.mjs","engine/morpheus-trust.mjs"]);
copies.push(["engine/adaptive-trust.mjs","engine/adaptive-trust.mjs"]);
copies.push(["engine/morpheus-audit.mjs","engine/morpheus-audit.mjs"]);
copies.push(["engine/belief-dynamics.mjs","engine/belief-dynamics.mjs"]);
copies.push(["engine/noesis-finite.mjs","engine/noesis-finite.mjs"]);
copies.push(["engine/scientia-sequential.mjs","engine/scientia-sequential.mjs"]);
copies.push(["engine/episteme-multiclaim.mjs","engine/episteme-multiclaim.mjs"]);
copies.push(["engine/institutional-trust.mjs","engine/institutional-trust.mjs"]);
copies.push(["engine/institutional-recovery.mjs","engine/institutional-recovery.mjs"]);
copies.push(["engine/institutional-contracts.mjs","engine/institutional-contracts.mjs"]);
copies.push(["engine/institutional-continuation.mjs","engine/institutional-continuation.mjs"]);
copies.push(["engine/market-fragility.mjs","engine/market-fragility.mjs"]);
copies.push(["engine/endogenous-liquidity.mjs","engine/endogenous-liquidity.mjs"]);
copies.push(["engine/infrastructure-capacity.mjs","engine/infrastructure-capacity.mjs"]);
for(const name of ["reference_artha.py","reference_energia.py"])copies.push(["scripts/"+name,"scripts/"+name]);
copies.push(["schemas/episteme-multiclaim-summary-v1.json","schemas/episteme-multiclaim-summary-v1.json"]);
copies.push(["schemas/matched-synthetic-summary-v1.json","schemas/matched-synthetic-summary-v1.json"]);
copies.push(["schemas/institutional-recovery-v1.json","schemas/institutional-recovery-v1.json"]);
copies.push(["schemas/institutional-continuation-v1.json","schemas/institutional-continuation-v1.json"]);
for(const name of ["reflex-endogenous-liquidity-v1","alpha-decay-adoption-v1"]){
  copies.push(["schemas/"+name+".json","schemas/"+name+".json"]);
}
copies.push(["schemas/infrastructure-capacity-v1.json","schemas/infrastructure-capacity-v1.json"]);
copies.push(["schemas/morpheus-audit-summary-v1.json","schemas/morpheus-audit-summary-v1.json"]);
copies.push(["schemas/echo-hindi-paired-v1.json","schemas/echo-hindi-paired-v1.json"]);
for (const file of readdirSync(from("research/"),{withFileTypes:true})){
  if(file.isFile())copies.push(["research/"+file.name,"research/"+file.name]);
}
for (const file of ["REPRODUCIBILITY.md", "PORTFOLIO_AUDIT.md", "CONTRIBUTION_REGISTER.md", "PHASE2_VERIFICATION.md", "THREAT_MODEL.md", "SECURITY.md", "LIMITATIONS.md", "CONTRIBUTING.md"]) {
  copies.push([file, "docs/" + file], [file, file]);
}
copies.push(["LICENSE","LICENSE"]);
const iiiCStudies = ["iii-c-imperfect-information-001","iii-c-supplier-dependence-001","iii-c-import-accounts-001","iii-c-temporal-investment-001"];
const inventory = archiveInventory();
for(const id of [...iiiCStudies,"iii-b2-strategic-call-001","iii-b2-hard-collateral-001","iii-b2-transferable-rights-001","iii-b2-dealer-quote-001","iii-b2-technology-adoption-001","iii-b2-price-inference-001","iii-b2-endogenous-wealth-001","iii-b2-wealth-boundary-001","iii-e-cognitive-decisions-001","iii-f-sentinel-adequacy-001","iii-f-adaptive-verification-001","iii-g-feasible-information-001"]){
  const entry=inventory.research.find(item=>item.id===id);
  if(!entry)throw new Error("Missing verified advanced programme evidence "+id);
  for(const path of [entry.manifest,...entry.outputs.map(output=>output.path)])copies.push([path,path]);
}
for (const [source, target] of copies) {
  const directory = posix.dirname(target);
  mkdirSync(output(directory === "." ? "" : directory + "/"), {recursive:true});
  cpSync(from(source), output(target));
}
const escape=value=>value.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const link=(label,path)=>'<a href="./'+escape(path)+'">'+escape(label)+'</a>';
const ledger=verifiedClaims(inventory);
const formatValue=(value,format)=>{
  if(typeof value==="string")return value;
  const options=format==="usd"?{style:"currency",currency:"USD",maximumFractionDigits:0}:
    format==="fraction"?{style:"percent",maximumFractionDigits:2}:
    {maximumFractionDigits:format==="count"?0:4};
  const number=new Intl.NumberFormat("en",options);
  if(Array.isArray(value))return value.map(item=>formatValue(item,format)).join(" to ");
  return format==="pp"?number.format(100*value)+" pp":number.format(value);
};
const claimCards=ledger.claims.map(claim=>'<article class="result-panel study-block" id="'+escape(claim.id)+
  '" data-lab="'+escape(claim.lab)+'" data-evidence="'+escape(claim.class)+'"><h2>'+escape(claim.lab)+'</h2><p>'+
  escape(ledger.evidence[claim.class]+" · "+claim.status)+'</p><p>'+escape(claim.claim)+'</p><dl>'+
  claim.measures.map(measure=>"<dt>"+escape(measure.label)+"</dt><dd>"+escape(formatValue(measure.value,measure.format))+"</dd>").join("")+
  '</dl><details><summary>Assumptions and limits</summary><p>'+escape(claim.assumption)+'</p><p>'+escape(claim.objection)+'</p><p>'+
  escape(claim.boundary)+'</p><p><code>'+escape(claim.verification)+'</code></p></details><p>'+
  [["Report",claim.report],["Protocol",claim.protocol],["Archive",claim.archive],["Manifest",claim.manifest],
    ["Reproduction guide","REPRODUCIBILITY.md"]].map(([label,path])=>link(label,path)).join(" · ")+"</p></article>").join("\n");
const evidenceOptions=Object.entries(ledger.evidence).map(([code,name])=>'<option value="'+code+'">'+escape(name)+'</option>').join("");
writeFileSync(output("claims.html"),text("apps/web/claims.html").replace("<!-- evidence-options -->",evidenceOptions)
  .replace("<!-- initial-claim-count -->",ledger.claims.length+" claims")
  .replace("<!-- verified-claims -->",claimCards));

const archiveDate=study=>{
  const source=JSON.parse(text(study.manifest.replace(/^data\//,"results/")));
  const date=source.endUtc??source.completedAt??source.endTime??"";
  return /^\d{4}-\d\d-\d\d/.test(date)?date.slice(0,10):"";
};
const cards=researchStudies.map(study=>{
  const [direction,finding,limitation]=findings[study.id];
  const date=archiveDate(study);
  const evidence=[["Study data",study.result],["Manifest",study.manifest],["Manuscript",study.manuscript],
    ["Read manuscript","reader.html?study="+study.id],["Protocol",study.protocol],["Learning guide",study.learning],
    ["Review evidence",study.audit??study.manuscript],["Reproduction commands","REPRODUCIBILITY.md"]];
  const [value,comparison,interpretation]=keyMeasurements[study.id];
  return '<article class="result-panel" data-study="'+escape(study.id)+'" data-date="'+date+'"><h2>'+link(study.name,study.route)+
    '</h2><p>'+escape(study.description)+'</p><p><strong>'+escape(evidenceClass(study))+'</strong> · '+escape(study.studyIds.at(-1))+
    (date?' · run completed '+date:'')+'</p><p class="study-finding"><strong>'+escape(direction)+'</strong> · '+escape(finding)+
    '</p><p class="measurement"><strong>'+escape(value)+'</strong> · '+escape(comparison)+'<br><small>'+escape(interpretation)+
    '</small></p><p>'+escape(limitation)+'</p><details><summary>Evidence and reproduction</summary><ul>'+evidence
    .map(([label,path])=>"<li>"+link(label,path)+"</li>").join("")+"</ul><p>"+escape(study.humanReview)+"</p></details></article>";
}).join("\n");
const graph=buildKnowledge();
const docsByStudy=new Map(researchStudies.map(study=>[study.id,study]));
const plain=content=>content.replace(/https?:\/\/[^)\s]+/g,"").replace(/[#*|`]/g," ").replace(/\s+/g," ").trim();
for(const entry of graph.nodes){
  const doc=docsByStudy.get(entry.id.split("/")[1]);
  const path=entry.type==="Manuscript"?doc?.manuscript:entry.type==="Protocol"?entry.route:entry.type==="Data source"?entry.route:null;
  if(path)entry.searchText=plain(text(path)).slice(0,6500);
}
writeFileSync(output("data/research-index.json"),JSON.stringify(graph)+"\n");
writeFileSync(output("library.html"),text("apps/web/library.html").replace("<!-- research-studies -->",cards));
writeFileSync(output(".nojekyll"), "");

writeFileSync(output("release.json"), JSON.stringify({
  commit:execFileSync("git",["rev-parse","HEAD"],{cwd:root,encoding:"utf8"}).trim(),
  version:JSON.parse(text("package.json")).version,
  registryVersion,
  studies:researchStudies.map(study=>study.id),
  empiricalStudies:[empiricalManifest.execution.studyId,robustnessId,decodingId,echoPublicId,echoPublicManifest.companionStudy,hindiId],
  empiricalDevelopment:[qwenDevId],
  secondGenerationStudies:[{id:hindiId,evidence:"F"},{id:momentsId,evidence:"A"},{id:trustId,evidence:"B"}],
  beliefArchitectureStudies:[{id:measurementId,evidence:"F"},{id:adaptiveId,evidence:"A"},
    {id:developmentId,evidence:"B",stage:"development"},{id:tradeId,evidence:"A"},{id:auditId,evidence:"B",stage:"confirmatory"},
    {id:strategicId,evidence:"A"},{id:dynamicsId,evidence:"A"}],
  discoveryStudies:[{id:finiteId,evidence:"A"},{id:sequentialId,evidence:"A",companion:"episteme-split-discovery-001"},
    {id:multiId,evidence:"B",stage:"confirmatory"}],
  institutionalStudies:[{id:institutionId,evidence:"B",stage:"confirmatory"},
    {id:recoveryId,evidence:"B",stage:"confirmatory",
      companions:[{id:"axiom-institutional-contracts-003",evidence:"A"},{id:"institutional-information-externalities-001",evidence:"A"}]},
    {id:continuationId,evidence:"A",stage:"exact"}],
  marketStudies:[{id:marketId,evidence:"B",stage:"confirmatory"},
    {id:financialId,evidence:"A",stage:"exact",companions:[{id:"alpha-decay-strategic-adoption-003",evidence:"A"}]}],
  infrastructureStudies:[{id:infrastructureId,evidence:"C",stage:"deterministic-scenario"},
    ...iiiCStudies.map(id=>({id,evidence:"C",stage:"exact-scenario"}))],
  claimLedger:{version:ledger.version,claims:ledger.claims.length,humanReview:ledger.humanReview},
})+"\n");
const anchors = new Map();
for (const [, file] of copies.filter(([, path]) => path.endsWith(".html"))) {
  const markup=readFileSync(output(file),"utf8");
  anchors.set(file,{markup, ids:new Set(Array.from(markup.matchAll(/\bid="([^"]+)"/g),m=>m[1]))});
}
const packaged=new Set(copies.map(([,target])=>target));
packaged.add("data/research-index.json");
function checkLink(file,url) {
  if (!url.startsWith("./")&&!url.startsWith("#")) return;
  const [address,anchor]=url.split("#");
  const target=address.split("?")[0];
  const path=target||file;
  const clean=path.startsWith("./")?path.slice(2):path;
  if (!packaged.has(clean)||!existsSync(output(clean))) throw new Error("Missing static resource from "+file+": "+url);
  const labHash=clean==="index.html"&&laboratories.some(lab=>anchor==="lab-"+lab.id);
  if (anchor&&!labHash&&!anchors.get(clean)?.ids.has(anchor)) throw new Error("Broken anchor from "+file+": "+url);
}
for (const [file,{markup}] of anchors) {
  for (const [,url] of markup.matchAll(/(?:href|src)="([^"]+)"/g)) checkLink(file,url);
}
for(const file of packaged){
  if(!file.endsWith(".mjs"))continue;
  const module=readFileSync(output(file),"utf8");
  for(const [,specifier] of module.matchAll(/\b(?:from|import)\s*["'](\.{1,2}\/[^"']+)["']/g)){
    const resolved=posix.normalize(posix.join(posix.dirname(file),specifier));
    if(!packaged.has(resolved))throw new Error("Unpackaged module "+specifier+" from "+file);
  }
}
for (const study of researchStudies){
  for(const entry of [study.route,study.result,study.manifest,study.protocol,study.math,study.learning,study.manuscript,study.config,study.pilotConfig,study.engine,study.audit]){
    if(entry)checkLink("Research registry","./"+entry);
  }
  for(const [,path] of study.concepts)checkLink("Study concepts","./"+path);
}
for(const entry of graph.nodes)checkLink("Knowledge graph","./"+entry.route);
for(const journey of journeys)for(const [,path] of journey.steps)checkLink("Research journeys","./"+path);
console.log("Built " + copies.length + " public files with checked local links.");
