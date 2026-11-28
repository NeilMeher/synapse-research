import {seeded} from "./echo.mjs";
import {settleOffer} from "./polis2.mjs";
import {reconcileResources} from "./resources.mjs";
import {auditCorrection} from "./morpheus-audit.mjs";

const clip=p=>Math.min(1,Math.max(0,p));

export function sellerEffort({quality,cost,price}, contract) {
  return Number((contract==="delivery"?quality*price:0)>cost);
}

function potentialWorld(random,cfg,scenario) {
  return Array.from({length:cfg.steps},(_,event)=>{
    const shock=event>=cfg.shockStart&&(scenario.regime==="permanent"||
      (scenario.regime==="temporary"&&event<cfg.restore));
    const transit=[shock?cfg.shockQuality:cfg.quality[0],cfg.quality[1]];
    return {transit,shipment:transit.map(p=>Number(random()<p)),
      probe:Number(random()<transit[0]),probeCorrect:random()<cfg.auditAccuracy};
  });
}

function evaluate(world,cfg,scenario,contract,policy) {
  const entries=[[],[]];
  const cargo=[[cfg.initialFunds,0],[0,0],[0,0]];
  const initial=[cfg.initialFunds,0],produced=[0,0],consumed=[0,0],zero=[0,0];
  const effortCosts=[0,0],sellerIncome=[0,0];
  const trace={offers:"",successes:"",effort:"",probes:""};
  const measures={trades:0,fulfilled:0,shirks:0,transportFailures:0,audits:0,
    defaultPayments:0,restoredOffers:0,recoveryLag:cfg.steps-cfg.restore,falseExclusion:0,
    correctExclusion:0,exploratoryTrades:0,buyerUtility:0,auditCost:0};
  const expected=q=>cfg.buyerValue*q-cfg.price*(contract==="prepay"?1:q);

  function estimate(source,t) {
    if(policy==="fixed")return cfg.trustPrior[source];
    const available=entries[source].filter(r=>r.arrival<=t);
    return clip(available.reduce((r,{observed})=>r+cfg.alpha*(observed-r),cfg.trustPrior[source]));
  }

  for(const [t,{transit,shipment,probe,probeCorrect}] of world.entries()){
    for(const s of [0,1]){
      cargo[s+1][1]+=cfg.dailyUnits[s];
      produced[1]+=cfg.dailyUnits[s];
    }
    const cited=[0,1].map(s=>expected(estimate(s,t)));
    const better=cited[1]>cited[0]+cfg.tolerance?1:0;
    let offer=cited[better]>cfg.reservation+cfg.tolerance?better:-1;
    const appointment=t%cfg.scheduleEvery===1;
    if(appointment&&policy==="explore"&&offer!==0){
      offer=0;
      measures.exploratoryTrades++;
    }
    const effective=transit.map((q,s)=>sellerEffort({quality:q,cost:cfg.effortCosts[s],price:cfg.price},contract));
    const levels=transit.map((q,i)=>expected(q*effective[i]));
    if(offer!==0){
      if(levels[0]>Math.max(cfg.reservation,levels[1]))measures.falseExclusion++;
      else measures.correctExclusion++;
    }
    if(offer===0&&t>=cfg.restore){
      measures.restoredOffers++;
      measures.recoveryLag=Math.min(measures.recoveryLag,t-cfg.restore);
    }

    const work=offer>=0?effective[offer]:0;
    const actual=offer>=0?work*shipment[offer]:0;
    trace.offers+=offer+1;
    trace.successes+=actual;
    trace.effort+=work;
    if(offer>=0){
      measures.trades++;
      measures.fulfilled+=actual;
      measures.shirks+=1-work;
      measures.transportFailures+=work*(1-actual);
      // Quantity is one unit. Utility accounting uses separate hundredth-unit ticks.
      settleOffer(cargo[0],cargo[offer+1],0,1,contract,Boolean(actual));
      const payment=contract==="prepay"||actual?cfg.price:0;
      sellerIncome[offer]+=payment;
      effortCosts[offer]+=work*cfg.effortCosts[offer];
      measures.buyerUtility+=actual*cfg.buyerValue-payment;
      measures.defaultPayments+=actual?0:payment;
      if(actual){
        cargo[0][1]--;
        consumed[1]++;
      }
      entries[offer].push({arrival:t+cfg.tradeDelay,observed:actual});
    }else{
      measures.buyerUtility+=cfg.reservation;
    }

    const verify=appointment&&["audited","masked","duplicate"].includes(policy);
    if(verify){
      const success=effective[0]*probe;
      const observed=probeCorrect?success:1-success;
      measures.audits++;
      measures.auditCost+=cfg.auditCost;
      measures.buyerUtility-=cfg.auditCost;
      trace.probes+=policy==="masked"?"m":String(observed);
      if(policy!=="masked"){
        const event={arrival:t+scenario.auditDelay,observed:auditCorrection(observed,cfg.auditAccuracy)};
        entries[0].push(event);
        if(policy==="duplicate")entries[0].push(event);
      }
    }else{
      trace.probes+="-";
    }
    reconcileResources(initial,produced,consumed,zero,cargo);
  }
  const supplier0=sellerIncome[0]-effortCosts[0];
  const supplier1=sellerIncome[1]-effortCosts[1];
  const welfare=measures.buyerUtility+supplier0+supplier1;
  return {trace,ledger:{cargo,produced,consumed},measures:{...measures,supplier0,supplier1,welfare,
    noReentry:Number(measures.restoredOffers===0),recoveryShare:measures.restoredOffers/(cfg.steps-cfg.restore),
    unmet:cfg.steps-measures.fulfilled}};
}

export function runInstitutional(cfg,scenario,{seed=cfg.seed,n=cfg.worlds}={}){
  const random=seeded(seed);
  return Array.from({length:n},()=>{
    const world=potentialWorld(random,cfg,scenario);
    return Object.fromEntries(cfg.contracts.flatMap(contract=>cfg.policies.map(policy=>
      [contract+"/"+policy,evaluate(world,cfg,scenario,contract,policy)])));
  });
}
