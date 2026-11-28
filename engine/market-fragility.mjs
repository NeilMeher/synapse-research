import {seeded} from "./echo.mjs";
import {sampleReports} from "./dependence.mjs";
import {initializeMarket,inspectAccounts,quote,reconcile,submitOrder} from "./market.mjs";

const sum=xs=>xs.reduce((a,b)=>a+b,0);

function tape(random,cfg) {
  return Array.from({length:cfg.rounds},()=>{
    const truth=Number(random()<.5), selector=random(), common=random();
    const individual=Array.from({length:cfg.participants},random);
    const rotate=Math.floor(random()*cfg.participants);
    return {truth,selector,common,individual,rotate};
  });
}

function investorWeights(cfg,arm){
  if(arm.study==="signals")return cfg.weights[arm.sizing];
  const inactive=(16-arm.share)/(cfg.participants-arm.count);
  return Array.from({length:cfg.participants},(_,i)=>i<arm.count?arm.share/arm.count:inactive);
}

function holdings(cfg,arm,weights){
  let assignedCash=0,assignedAssets=0;
  const totalCash=cfg.budgetPerUnitCash*16,totalAssets=cfg.budgetPerUnitAssets*16;
  const traders=weights.map((weight,i)=>{
    const cash=i===weights.length-1?totalCash-assignedCash:Math.floor(cfg.budgetPerUnitCash*weight);
    const assets=i===weights.length-1?totalAssets-assignedAssets:Math.floor(cfg.budgetPerUnitAssets*weight);
    assignedCash+=cash;
    assignedAssets+=assets;
    return {id:"trader-"+i,cash,assets};
  });
  return [...traders,{id:"maker",cash:cfg.initialMakerCash,assets:arm.depth},
    {id:"reserve",cash:0,assets:cfg.maxDepth-arm.depth}];
}

function episode(steps,cfg,arm){
  const disburse=investorWeights(cfg,arm);
  const initial=holdings(cfg,arm,disburse);
  const market=initializeMarket(initial,{anchor:cfg.anchor,halfSpread:cfg.halfSpread,impact:arm.impact,fee:cfg.fee});
  const main=arm.study==="signals";
  const reliability=Array(cfg.participants).fill(cfg.reliability);
  const feedback=[];
  let att=0,filled=0,blockedInventory=0,blockedCash=0,brier=0,forecastCount=0,shortfall=0;
  const trace=[],endpoints=[],gap=[],flows=[];
  for(const [t,s] of steps.entries()){
    const fair=cfg.anchor+(2*s.truth-1)*cfg.shock;
    const q=arm.stress&&t>=2&&t<4?cfg.weakReliability:cfg.reliability;
    const learned=feedback[t-cfg.trustDelay];
    if(arm.trust==="adaptive"&&learned){
      for(const [i,correct] of learned.entries())reliability[i]+=cfg.trustAlpha*(correct-reliability[i]);
    }
    const good=main?sampleReports(s.individual,s.selector,s.common,q,
      arm.law==="independent"?0:cfg.correlation,arm.law==="beta"?"beta":"shared"):
      Array(cfg.participants).fill(Number(s.common<q));
    feedback.push(good);
    const bits=good.map(hit=>hit?s.truth:1-s.truth);
    const order=main?Array.from({length:cfg.participants},(_,i)=>(i+s.rotate)%cfg.participants):
      Array.from({length:arm.count},(_,i)=>i);
    let signed=0;
    const orders=[];
    for(const i of order){
      const learnedProbability=reliability[i];
      const p=arm.trust==="distorted"?learnedProbability**2/(learnedProbability**2+(1-learnedProbability)**2):learnedProbability;
      const value=cfg.anchor+(2*bits[i]-1)*(2*p-1)*cfg.shock;
      const size=main?disburse[i]:arm.share/arm.count;
      const side=bits[i]?"buy":"sell";
      // Fixed bounded alpha orders isolate committed quantity from order partitioning.
      const limit=main?(bits[i]?Math.floor(value):Math.ceil(value)):(bits[i]?500:1);
      const out=submitOrder(market,{actor:"trader-"+i,side,quantity:size,limit});
      const prices=out.fills.map(f=>f.price);
      const sign=bits[i]?1:-1;
      signed+=sign*size;
      att+=size;
      filled+=prices.length;
      shortfall+=sum(prices.map(price=>sign*(price-cfg.anchor)+cfg.fee));
      brier+=(p-good[i])**2;
      forecastCount++;
      blockedInventory+=Number(out.reason==="inventory");
      blockedCash+=Number(out.reason==="cash");
      orders.push([i,bits[i],size,limit,prices,out.reason]);
    }
    const end=quote(market);
    endpoints.push(end.midpoint);
    gap.push(Math.abs(end.midpoint-fair));
    flows.push(signed);
    trace.push({truth:s.truth,midpoint:end.midpoint,remainingAsk:end.askUnits,orders});
  }
  const final=steps.at(-1).truth;
  const mark=cfg.anchor+(2*final-1)*cfg.shock;
  const actual=inspectAccounts(market,mark);
  const ledger=Object.fromEntries(Object.entries(actual).map(([k,v])=>[k,[v.cash,v.assets]]));
  const matchedTotal=reconcile(market);
  // At a common terminal fundamental, gains and losses against the same starting mark net to zero.
  const profits=Object.fromEntries(initial.map(p=>[p.id,actual[p.id].markedWealth-p.cash-p.assets*mark]));
  profits.fees=actual.fees.cash;
  if(sum(Object.values(profits))!==0)throw new Error("Terminal marked gains failed to reconcile.");
  const initialCapital=main?null:sum(initial.slice(0,arm.count).map(a=>a.cash+a.assets*cfg.anchor));
  const change=endpoints.map((x,i)=>x-(i?endpoints[i-1]:cfg.anchor));
  return {trace,ledger,totals:matchedTotal,profits,measure:{closingError:sum(gap)/gap.length,
    tail:Number(Math.max(...gap)>=cfg.tailTicks),maxGap:Math.max(...gap),squaredChange:sum(change.map(x=>x*x))/change.length,
    intendedSquaredFlow:sum(flows.map(x=>x*x))/flows.length,unfilledShare:(att-filled)/att,filled,
    blockedInventory,blockedCash,minAsk:Math.min(...trace.map(x=>x.remainingAsk)),shortfall:filled?shortfall/filled:null,
    brier:brier/forecastCount,adopterBps:main?null:1e4*sum(initial.slice(0,arm.count).map(a=>profits[a.id]))/initialCapital}};
}

export function pairedEpisodes(cfg,{seed=cfg.seed,n=cfg.trials}={}){
  const random=seeded(seed);
  return Array.from({length:n},()=>{
    const paths=tape(random,cfg);
    return Object.fromEntries(cfg.regimes.map(arm=>[arm.id,episode(paths,cfg,arm)]));
  });
}
