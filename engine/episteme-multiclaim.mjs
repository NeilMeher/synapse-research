import {seeded} from "./echo.mjs";
import {finiteEpisode,rate} from "./noesis-finite.mjs";
import {rankP} from "./scientia.mjs";
import {upperTail} from "./scientia-sequential.mjs";

const count = bits => bits.reduce((total,b)=>total+b,0);

export function adequacyP(n,hits,candidates) {
  return Math.max(...candidates.map(q=>Math.min(1,2*Math.min(
    upperTail(n,hits,q),upperTail(n,n-hits,1-q)))));
}

export function eReports(bits, alpha, alternative) {
  let evidence=1;
  const threshold=1/alpha;
  for (const bit of bits) {
    evidence*=2*(bit?alternative:1-alternative);
    if(evidence>=threshold)return true;
  }
  return false;
}

export function testFamily(series, alpha, method, alternative=.75) {
  if(method==="eBonferroni")return series.map(x=>Number(eReports(x,alpha/series.length,alternative)));
  const p=series.map(bits=>upperTail(bits.length,count(bits),.5));
  if(method==="unadjusted")return p.map(x=>Number(x<=alpha));
  const chosen=new Set(rankP(p,alpha,"holm"));
  return p.map((_,i)=>Number(chosen.has(i)));
}

function generate(random, cfg, discovery, scenario) {
  const chosen=Math.floor(random()*discovery.models.length);
  const model=discovery.models[chosen];
  const linear={amplitude:"6/25",exponent:1};
  const cubic={amplitude:"1/8",exponent:3};
  const fit= scenario.world==="library" ? model : scenario.world==="cubic" ? cubic : linear;
  const worldRate=x=>scenario.world==="null"?.5:rate(fit,x);
  const claimRates=scenario.world==="mixed" ? [.5,.32,.5,.73] : cfg.claimSites.map(worldRate);
  const sentinel=scenario.world==="shift"?.10:worldRate(cfg.sentinel);
  const locations=[discovery.initial,...discovery.queries];
  const draws=Object.fromEntries(locations.map(x=>[x,Number(random()<worldRate(x))]));
  const sentinels=Array.from({length:cfg.adequacyReads},()=>Number(random()<sentinel));
  const validation=[];
  for(let round=0;round<cfg.totalPanels;round++){
    const shared=random()<cfg.sharedChance;
    const common=random();
    const signals=claimRates.map(q=>{
      const independent=random();
      return Number((scenario.law!=="independent"&&shared?common:independent)<q);
    });
    validation.push(scenario.law==="copied"&&round?validation[0]:signals);
  }
  return {model:scenario.world==="library"?chosen:null,claimRates,draws,sentinels,validation};
}

function evaluate(record,cfg,discovery,cache,scenario) {
  const key=Object.values(record.draws).join("");
  if(!cache.has(key)){
    const fit=finiteEpisode(discovery,record.draws,"hypothesisInformation");
    const candidates=cfg.claimSites.map((point,i)=>{
      const p=fit.weights.reduce((sum,w,j)=>sum+w*rate(discovery.models[j],point),0);
      return {i,sign:p>=.5?1:0,gap:Math.abs(p-.5)};
    });
    candidates.sort((a,b)=>Math.abs(a.gap-b.gap)<=cfg.tolerance?a.i-b.i:b.gap-a.gap);
    cache.set(key,{used:fit.used, claims:candidates.slice(0,cfg.claimCount)});
  }
  const {used,claims}=cache.get(key);
  const check=adequacyP(record.sentinels.length,count(record.sentinels),discovery.models.map(model=>rate(model,cfg.sentinel)));
  const withheld=check<=cfg.alpha;
  const directions=claims.map(({i,sign})=>sign===1?record.claimRates[i]>.5:record.claimRates[i]<.5);
  const allTrueDirections=record.claimRates.filter(p=>p!==.5).length;
  const measurements=claims.map(({i,sign})=>record.validation.map(x=>Number(x[i]===sign)));
  const full=Object.fromEntries([
    ["fullHolm",testFamily(measurements,cfg.alpha,"holm")],
    ["splitHolm",testFamily(measurements.map(x=>x.slice(cfg.adequacyReads)),cfg.alpha,"holm")],
    ["unadjusted",testFamily(measurements,cfg.alpha,"unadjusted")],
    ["eBonferroni",testFamily(measurements,cfg.alpha,"eBonferroni",cfg.eAlternative)],
  ]);
  full.gatedHolm=withheld?Array(cfg.claimCount).fill(0):full.splitHolm;
  return {potential:Object.values(record.draws).join(""),model:record.model,sentinel:record.sentinels.join(""),
    panels:record.validation.map(v=>v.join("")).join(""),sourcePanels:scenario.law==="copied"?1:cfg.totalPanels,
    selection:claims.map(c=>[c.i,c.sign]),discovery:used,withheld,
    outcomes:Object.fromEntries(cfg.arms.map(arm=>{
      const bits=full[arm];
      const trueReports=bits.filter((b,i)=>b&&directions[i]).length;
      const falseReports=count(bits)-trueReports;
      const confidentFalse=bits.filter((b,i)=>b&&!directions[i]&&claims[i].gap+.5>=cfg.strongForecast).length;
      const planned=arm==="gatedHolm"||arm==="splitHolm"?cfg.totalPanels-cfg.adequacyReads:cfg.totalPanels;
      const usedForTest=arm==="gatedHolm"&&withheld?0:planned;
      const distinct=usedForTest&&scenario.law==="copied"?1:usedForTest;
      const diagnostic=arm==="gatedHolm"?cfg.adequacyReads:0;
      return [arm,{bits:bits.join(""),trueReports,falseReports,anyFalse:+(falseReports>0),
        fdp:count(bits)?falseReports/count(bits):0,coverage:count(bits)/cfg.claimCount,
        power:allTrueDirections?trueReports/allTrueDirections:null,confidentFalse,
        correctWithheld:arm==="gatedHolm"&&withheld?full.splitHolm.filter((b,i)=>b&&directions[i]).length:0,
        observedCost:cfg.totalPanels+used.length,validationPanels:usedForTest,distinctValidationPanels:distinct,
        unusedPanels:cfg.totalPanels-usedForTest-diagnostic,diagnosticPanels:diagnostic,
        loss:cfg.declaredFalseCost*falseReports+allTrueDirections-trueReports}];
    }))};
}

export function planProgrammes(cfg,discovery,scenario) {
  const random=seeded(cfg.seed);
  const cache=new Map();
  return Array.from({length:cfg.programmes},()=>evaluate(generate(random,cfg,discovery,scenario),cfg,discovery,cache,scenario));
}
