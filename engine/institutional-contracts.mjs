import {decisionRisks} from "./adaptive-trust.mjs";
import {reconcileResources} from "./resources.mjs";

const near=(a,b)=>Math.abs(a-b)<1e-12;
const outcomes=[0,1];

function renewal(rule,delivered,bit){
  if(rule==="always")return true;
  if(rule==="delivery")return Boolean(delivered);
  if(rule==="audit")return Boolean(bit);
  return false;
}

function postCash(cash,from,to,amount){
  if(cash[from]<amount)throw new Error("Insufficient cash for settled obligation.");
  cash[from]-=amount;
  cash[to]+=amount;
}

function settledPath(spec,action,delivery,verified,delivery2){
  const {cash:starting,advance,escrow,price,effortCost,secondPrice,rule}=spec;
  const cash=[price+secondPrice,starting,0,0];
  const stock=[[cash[0],0],[starting,0],[0,0],[0,0]];
  const start=[cash[0]+starting,0],produced=[0,0],used=[0,0],lost=[0,0];
  const spent=action==="work";
  postCash(cash,0,1,advance);
  if(escrow)postCash(cash,0,2,price-advance);
  if(spent)postCash(cash,1,3,effortCost);
  if(delivery||escrow)postCash(cash,escrow?2:0,delivery?1:0,price-advance);
  if(delivery2)postCash(cash,0,1,secondPrice);
  const second=renewal(rule,delivery,verified);
  produced[1]=Number(spent)+Number(second);
  used[1]=delivery+delivery2;
  lost[1]=produced[1]-used[1];
  cash.forEach((amount,i)=>{stock[i][0]=amount;});
  reconcileResources(start,produced,used,lost,stock);
  if(cash[2]!==0||cash[3]!==Number(spent)*effortCost)throw new Error("Escrow or input account failed to clear.");
  return {cash,produced:produced[1],used:used[1],lost:lost[1]};
}

function responses(spec){
  const {cash,advance,price,value,effortCost,transit,secondPrice,secondValue,secondCost,secondTransit,
    patience,accuracy,rule,auditCost,buyerOutside,sellerOutside}=spec;
  const continuation=secondTransit*secondPrice-secondCost;
  if(continuation<=0)throw new Error("The renewal contract must strictly implement effort and participation.");
  const secondBuyer=secondTransit*(secondValue-secondPrice);
  const fee=rule==="audit"||rule==="lateAudit"?auditCost:0;
  const paths=[];
  const payoffs={decline:{buyer:buyerOutside,seller:sellerOutside}};
  for(const action of cash+advance>=effortCost?["shirk","work"]:["shirk"]){
    const effort=action==="work";
    const probDelivery=effort?transit:0;
    const probReport=effort?accuracy:1-accuracy;
    const renewRate={none:0,always:1,delivery:probDelivery,audit:probReport,lateAudit:0}[rule];
    payoffs[action]={
      buyer:probDelivery*(value-price+advance)-advance-fee+patience*renewRate*secondBuyer,
      seller:advance+probDelivery*(price-advance)-Number(effort)*effortCost+patience*renewRate*continuation,
    };
    for(const delivered of outcomes)for(const bit of outcomes){
      const renewed=renewal(rule,delivered,bit);
      for(const second of outcomes){
        const chance=(delivered?probDelivery:1-probDelivery)*(bit?probReport:1-probReport)*
          (renewed?(second?secondTransit:1-secondTransit):1-second);
        if(chance>0)paths.push({action,delivered,bit,second,chance,...settledPath(spec,action,delivered,bit,second)});
      }
    }
  }
  const best=Math.max(...Object.values(payoffs).map(row=>row.seller));
  const bestResponses=Object.keys(payoffs).filter(action=>near(best,payoffs[action].seller));
  const guaranteedBuyer=Math.min(...bestResponses.map(action=>payoffs[action].buyer));
  return {payoffs,bestResponses,guaranteedBuyer,paths};
}

function contractGrid(config){
  const cases=[];
  for(const cash of config.initialCash)for(const patience of config.patience)for(const accuracy of config.accuracy){
    const terms={...config.terms,cash,patience,accuracy};
    const rows=config.advances.flatMap(advance=>config.rules.map(rule=>({advance,rule,escrow:false,
      ...responses({...terms,advance,rule,escrow:false})})));
    rows.push({advance:0,rule:"delivery",escrow:true,...responses({...terms,advance:0,rule:"delivery",escrow:true})});
    const best=Math.max(terms.buyerOutside,...rows.map(row=>row.guaranteedBuyer));
    const winners=rows.filter(row=>near(row.guaranteedBuyer,best)).map(({advance,rule,escrow})=>({advance,rule,escrow}));
    cases.push({cash,patience,accuracy,best,canDecline:near(best,terms.buyerOutside),winners,rows});
  }
  return cases;
}

function firstPassageFixture(){
  const start=.25,threshold=.75,alpha=.5,horizon=4;
  const explore=(chance,delay)=>{
    const masses=Array(horizon+1).fill(0);
    let unresolved=0;
    function visit(t,value,queue,mass){
      const arrived=queue.find(item=>item.arrival===t);
      if(arrived)value=value*(1-alpha)+alpha*arrived.label;
      if(value>=threshold){masses[t]+=mass;return;}
      if(t===horizon){unresolved+=mass;return;}
      const rest=queue.filter(item=>item.arrival>t);
      if(chance!==1)visit(t+1,value,rest,mass*(1-chance));
      if(chance>0){
        for(const label of outcomes)visit(t+1,value,[...rest,{arrival:t+delay,label}],mass*chance*(label?.8:.2));
      }
    }
    visit(0,start,[],1);
    return {masses,unresolved,restricted:masses.reduce((a,p,t)=>a+t*p,horizon*unresolved)};
  };
  return {passive:explore(0,1),immediate:explore(.5,1),late:explore(.5,2)};
}

function eligibilityFixture(){
  const moments=(probLow,outcomeLow)=>{
    const exposure=(1+probLow)/2;
    const completeCase=(.75+probLow*outcomeLow)/(2*exposure);
    const weighted=(.75+outcomeLow)/2;
    const variance=(.75+outcomeLow/probLow)/2-weighted**2;
    return {exposure,completeCase,weighted,variance};
  };
  return {ordinary:moments(.25,.25),rare:moments(.05,.25),effortChanges:moments(.25,.75),
    noSupportBounds:[.375,.875]};
}

function collectiveFixture(){
  const accuracy=.85;
  // Loss uses regret relative to the statewise best trade/no-trade action.
  const value=decisionRisks({prior:.5,falseAccept:1,falseReject:1,cost:0,accuracy}).valueOfInformation;
  return {value,provenance:{onePositive:accuracy,oneCopied:accuracy,
    twoIndependentPositives:accuracy**2/(accuracy**2+(1-accuracy)**2)},
    games:[.2,.5,.8].map(cost=>{
      const hold=(a,b)=>(a||b?value:0)-a*cost;
      const equilibria=outcomes.flatMap(a=>outcomes.filter(b=>
        hold(a,b)>=hold(1-a,b)&&hold(b,a)>=hold(1-b,a)).map(b=>[a,b]));
      const symmetricMixed=cost<value?1-cost/value:null;
      return {cost,equilibria,symmetricMixed,
        sharedSurplus:2*value-cost,privateSurplus:value-cost,costShareSurplus:value-cost/2};
    })};
}

export function institutionalFixtures(contracts){
  return {firstPassage:firstPassageFixture(),eligibility:eligibilityFixture(),collective:collectiveFixture(),
    contracts:contractGrid(contracts)};
}
