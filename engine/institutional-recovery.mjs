import {filterReliability} from "./adaptive-trust.mjs";
import {seeded} from "./echo.mjs";
import {settleOffer} from "./polis2.mjs";
import {reconcileResources} from "./resources.mjs";

const binaryLabels=[0,1];
const average=(prior,low,high)=>(1-prior)*low+prior*high;

function forecast(prior,scenario){
  return average(prior,scenario.restore,1-scenario.fail);
}

function update(prior,scenario,cfg,kind,outcome){
  const diagnostic=kind==="audit";
  return filterReliability({prior,fail:scenario.fail,restore:scenario.restore,
    healthyRate:diagnostic?1:cfg.highDelivery,faultyRate:diagnostic?0:cfg.lowDelivery,
    auditAccuracy:diagnostic?scenario.accuracy:1},0,[{event:0,arrival:0,outcome}]).nextHealthy;
}

function outcomeProbability(prior,scenario,cfg,action){
  return action==="audit"?average(prior,1-scenario.accuracy,scenario.accuracy):
    average(prior,cfg.lowDelivery,cfg.highDelivery);
}

function solve(cfg,scenario,prior,t,token,slot,masked){
  if(t===cfg.horizon)return null;
  const lastSlot=t===cfg.horizon-2;
  const required=token&&(t===slot||(slot===null&&lastSlot));
  const actions=required?["audit"]:["wait","trade"];
  if(token&&slot===null&&!lastSlot)actions.push("audit");
  let best;
  for(const action of actions){
    const observed=action==="trade"||(action==="audit"&&!masked);
    const positive=observed?outcomeProbability(prior,scenario,cfg,action):0;
    const branches=(observed?binaryLabels:[null]).map(label=>{
      const likelihood=label===null?1:label?positive:1-positive;
      const belief=label===null?forecast(prior,scenario):update(prior,scenario,cfg,action,label);
      const next=solve(cfg,scenario,belief,t+1,token&&action!=="audit",slot,masked);
      const buyer=action==="trade"?(cfg.value-cfg.price)*label-cfg.setup:0;
      const supplier=action==="trade"?cfg.price*label-cfg.effort:0;
      return {label,likelihood,next,buyer,supplier};
    });
    const expect=party=>branches.reduce((sum,branch)=>sum+branch.likelihood*
      (branch[party]+cfg.discount*(branch.next?.[party]??0)),0);
    const buyer=expect("buyer"),supplier=expect("supplier");
    if(!best||buyer>best.buyer+cfg.tolerance)best={action,prior,branches,buyer,supplier};
  }
  return best;
}

export function planRecovery(cfg,scenario){
  if(cfg.lowDelivery*cfg.price<=cfg.effort)throw new Error("Contingent contract must strictly support effort in either regime.");
  const prior=scenario.prior??cfg.prior;
  const qualification=outcomeProbability(prior,scenario,cfg,"trade");
  const histories=binaryLabels.map(y=>update(prior,scenario,cfg,"trade",y));
  const plan=(slot,masked=false,token=true)=>{
    const trees=histories.map(b=>solve(cfg,scenario,b,0,token,slot,masked));
    const buyer=average(qualification,...trees.map(x=>x.buyer))-(token?cfg.auditCost:0);
    const supplier=average(qualification,...trees.map(x=>x.supplier));
    return {slot,masked,trees,buyer,supplier,welfare:buyer+supplier};
  };
  const calendar=masked=>Array.from({length:cfg.horizon-1},(_,slot)=>plan(slot,masked))
    .reduce((best,row)=>row.buyer>best.buyer+cfg.tolerance?row:best);
  const policies={trigger:plan(null),calendar:calendar(false),maskedTrigger:plan(null,true),
    maskedCalendar:calendar(true),noAudit:plan(null,false,false)};
  return {policies,qualification,histories};
}

function makeWorld(random,cfg,scenario){
  let high=Number(random()<(scenario.prior??cfg.prior));
  const qualification=Number(random()<average(high,cfg.lowDelivery,cfg.highDelivery));
  const steps=Array.from({length:cfg.horizon},()=>{
    high=Number(random()<forecast(high,scenario));
    const delivery=Number(random()<average(high,cfg.lowDelivery,cfg.highDelivery));
    const audit=Number(random()<average(high,1-scenario.accuracy,scenario.accuracy));
    return {high,delivery,audit};
  });
  return {qualification,steps};
}

function replay(cfg,scenario,world,name,plan){
  const passive=name==="passive";
  const purchased=!passive&&name!=="noAudit";
  let tree=plan?.trees[world.qualification];
  let reputation=average(scenario.prior??cfg.prior,cfg.lowDelivery,cfg.highDelivery);
  reputation+=cfg.alpha*(world.qualification-reputation);
  const threshold=cfg.setup/(cfg.value-cfg.price);
  const accounts=[[cfg.horizon,0],[0,0]];
  const initial=[cfg.horizon,0],produced=[0,0],used=[0,0],lost=[0,0];
  let trace="",buyer=purchased?-cfg.auditCost:0,supplier=0,trades=0,audits=0,exclusion=0;
  let firstHighTrade=cfg.horizon,auditDate=null;
  for(const [t,step] of world.steps.entries()){
    const action=passive?(reputation>threshold+cfg.tolerance?"trade":"wait"):tree.action;
    const discount=cfg.discount**t;
    let symbol="-",observation=null;
    if(action==="trade"){
      trades++;
      observation=step.delivery;
      symbol=String(observation);
      if(step.high)firstHighTrade=Math.min(firstHighTrade,t);
      produced[1]++;
      accounts[1][1]++;
      settleOffer(accounts[0],accounts[1],0,1,"delivery",Boolean(observation));
      if(observation){
        accounts[0][1]--;
        used[1]++;
      }else{
        accounts[1][1]--;
        lost[1]++;
      }
      buyer+=discount*((cfg.value-cfg.price)*observation-cfg.setup);
      supplier+=discount*(cfg.price*observation-cfg.effort);
      if(passive)reputation+=cfg.alpha*(observation-reputation);
    }else{
      if(step.high)exclusion++;
      if(action==="audit"){
        audits++;
        auditDate=t;
        observation=plan.masked?null:step.audit;
        symbol=plan.masked?"m":observation?"a":"b";
      }
    }
    reconcileResources(initial,produced,used,lost,accounts);
    trace+=symbol;
    if(!passive)tree=tree.branches.find(branch=>branch.label===observation).next;
  }
  if(audits!==Number(purchased)||produced[1]!==trades)throw new Error("The registered resource budget was not respected.");
  return {trace,auditDate,buyer,supplier,welfare:buyer+supplier,trades,audits,exclusion,
    everHighTrade:Number(firstHighTrade<cfg.horizon),firstHighTrade,cashTokens:accounts[0][0],
    delivered:used[1],destroyed:lost[1]};
}

export function runRecovery(cfg,scenario,count,seed){
  const planned=planRecovery(cfg,scenario);
  const random=seeded(seed);
  const plans=Object.fromEntries(Object.entries(planned.policies).map(([name,{trees,...row}])=>[name,row]));
  const worlds=Array.from({length:count},()=>{
    const world=makeWorld(random,cfg,scenario);
    const arms=Object.fromEntries(Object.entries(planned.policies).map(([name,policy])=>[name,replay(cfg,scenario,world,name,policy)]));
    arms.passive=replay(cfg,scenario,world,"passive");
    return {qualification:world.qualification,
      potentials:world.steps.map(({high,delivery,audit})=>4*high+2*delivery+audit).join(""),arms};
  });
  return {plans,qualification:planned.qualification,initialBeliefs:planned.histories,worlds};
}
