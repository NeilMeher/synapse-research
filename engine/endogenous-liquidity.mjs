import {countDistribution, posteriorFromCounts, summarizeCount} from "./dependence.mjs";
import {rational} from "./noesis-finite.mjs";

const sum = xs => xs.reduce((a, b) => a + b, 0);
const bits = [0, 1];
const empty = size => Array(size).fill(0);
const sign = x => Math.abs(x) < 1e-10 ? 0 : Math.sign(x);

function book(cfg, skew, lots) {
  return {
    cash:[...lots.map(k => cfg.traderCash*k), cfg.dealerCash, 0],
    assets:[...lots.map(k => cfg.traderAssets*k), cfg.inventoryTarget+skew, 0],
  };
}

function allocate(requests, skew, limit) {
  const buy = sum(requests.filter(q => q > 0));
  const sell = -sum(requests.filter(q => q < 0));
  const net = buy - sell;
  const dealer = Math.min(limit + skew, Math.max(skew - limit, net));
  const cross = Math.min(buy, sell);
  const filledBuy = cross + Math.max(dealer, 0);
  const filledSell = cross - Math.min(dealer, 0);
  const executed = requests.map(q => q > 0 ? q*filledBuy/buy : q < 0 ? q*filledSell/sell : 0);
  return {net, dealer, cross, executed, unfilled:Math.max(0, Math.abs(net)-Math.abs(dealer))};
}

function settle(cfg, state, executed, price, fee, upfront=empty(executed.length)) {
  const maker = executed.length;
  const cash = state.cash.slice(), assets = state.assets.slice();
  for (const [i, qty] of executed.entries()) {
    const charge = Math.abs(qty)*fee + upfront[i];
    if (qty > 0 && price > cfg.bidLimit || qty < 0 && price < cfg.askLimit) {
      throw new Error("An order price limit would bind.");
    }
    if (state.cash[i] + cfg.tolerance < Math.max(qty, 0)*price + charge ||
        state.assets[i] + cfg.tolerance < -qty) {
      throw new Error("A trader cannot fully fund the proposed trade.");
    }
    cash[i] -= qty*price + charge;
    assets[i] += qty;
    cash[maker+1] += charge;
  }
  const net = sum(executed);
  cash[maker] += net*price;
  assets[maker] -= net;
  if ([...cash, ...assets].some(x => x < -cfg.tolerance) ||
    Math.abs(sum(cash)-sum(state.cash)) > cfg.tolerance ||
    Math.abs(sum(assets)-sum(state.assets)) > cfg.tolerance) {
    throw new Error("Cash, lots or solvency failed to reconcile.");
  }
  return {cash, assets};
}

function call(cfg, state, requests, arm, posterior, fee=rational(cfg.perFillFee)) {
  const maker = requests.length;
  const skew = state.assets[maker] - cfg.inventoryTarget;
  if (Math.abs(skew) > arm.limit + cfg.tolerance) throw new Error("Opening inventory exceeds the band.");
  const allocation = allocate(requests, skew, arm.limit);
  const net = allocation.dealer;
  const mark = cfg.anchor + (2*posterior - 1)*cfg.shock;
  const penalty = cfg.inventoryPenalty*((skew-net)**2-skew**2)/2;
  const adjustment = sign(net) ? cfg.inventoryPenalty*(net/2-skew) : 0;
  const price = arm.quote === "bayes" ? mark : arm.quote === "inventory" ? mark+adjustment :
    cfg.anchor+cfg.inventoryPenalty*net/2;
  const end = settle(cfg, state, allocation.executed, price, fee);
  if (Math.abs(end.assets[maker]-cfg.inventoryTarget) > arm.limit + cfg.tolerance ||
      Math.abs(sum(allocation.executed)-net) > cfg.tolerance ||
      arm.quote === "inventory" && Math.abs(net*(price-mark)-penalty) > cfg.tolerance) {
    throw new Error("Executed dealer allocation is infeasible.");
  }
  return {...allocation, skew, nextSkew:end.assets[maker]-cfg.inventoryTarget,
    mark, price, penalty, end};
}

function sigs(cfg, ones) {
  return Array.from({length:cfg.traders}, (_, i) => Number(i < ones));
}

function firstStates(cfg, law, distribution, arm) {
  const skews = arm.skews ?? cfg.inventorySkews;
  const rows = [];
  for (const state of bits) for (const skew of skews) for (let ones=0; ones<=cfg.traders; ones++) {
    const posterior = posteriorFromCounts(distribution, ones, [1], 0);
    const signals = sigs(cfg, ones);
    const start = book(cfg, skew, Array(cfg.traders).fill(1));
    const result = call(cfg, start, signals.map(s => 2*s-1), arm, posterior);
    const mass = distribution[state ? ones : cfg.traders-ones]/(2*skews.length);
    const truth = cfg.anchor+(2*state-1)*cfg.shock;
    rows.push({state, ones, skew, posterior, report:sign(result.price-cfg.anchor), signals, result, mass, truth});
  }
  const normalization = sum(rows.map(row => row.mass));
  if (Math.abs(normalization-1) > cfg.tolerance) throw new Error("Probabilities did not normalize for "+law);
  return rows;
}

function exactTail(rows, share) {
  const ranked = rows.map(({mass,result,truth}) => ({mass, loss:Math.abs(result.price-truth)}))
    .sort((a,b) => b.loss-a.loss);
  let remaining = share;
  let loss = 0;
  for (const entry of ranked) {
    const take = Math.min(remaining, entry.mass);
    loss += take*entry.loss;
    remaining -= take;
  }
  return loss/share;
}

function marketSummary(cfg, rows) {
  const average = fn => sum(rows.map(row => row.mass*fn(row)));
  const measures = {
    unfilled:average(({result:r}) => r.unfilled),
    binding:average(({result:r}) => Number(r.unfilled > cfg.tolerance)),
    requestedNet:average(({result:r}) => Math.abs(r.net)),
    dealerLots:average(({result:r}) => Math.abs(r.dealer)),
    grossFilled:average(({result:r}) => sum(r.executed.map(Math.abs))),
    closingInventory:average(({result:r}) => Math.abs(r.nextSkew)),
    markMSE:average(({result:r,truth}) => (r.mark-truth)**2),
    priceMSE:average(({result:r,truth}) => (r.price-truth)**2),
    quoteWedgeSquared:average(({result:r}) => (r.price-r.mark)**2),
    tailProbability:average(({result:r,truth}) => Number(Math.abs(r.price-truth) >= cfg.tailThreshold-cfg.tolerance)),
    expectedShortfall:exactTail(rows, rational(cfg.tailMass)),
    fees:average(({result:r}) => r.end.cash.at(-1)),
  };
  if (Math.abs(measures.priceMSE-measures.markMSE-measures.quoteWedgeSquared) > cfg.tolerance ||
      Math.abs(measures.grossFilled+measures.unfilled-cfg.traders) > cfg.tolerance) {
    throw new Error("Pricing decomposition or execution inventory failed.");
  }
  return {states:rows.length, ...measures,
    ledger:rows.map(({state,ones,skew,mass,result:r}) => ({
      state,ones,skew,mass,requested:r.net,executed:r.dealer,unfilled:r.unfilled,
      mark:r.mark,price:r.price,nextSkew:r.nextSkew,cash:r.end.cash,assets:r.end.assets,
    }))};
}

function feedback(cfg, rows, arm) {
  const probability = (group, signal, naive) => {
    const mass = bits.map(state => sum(group.filter(row => row.state === state).map(row =>
      row.mass*(naive ? (signal === state ? rational(cfg.accuracy) : 1-rational(cfg.accuracy)) :
        (signal ? row.ones/cfg.traders : 1-row.ones/cfg.traders)))));
    return mass[1]/sum(mass);
  };
  const policy = cfg.feedback.policies;
  const metrics = Object.fromEntries(policy.map(name => [name,{brier:0, exposure:0, unfilled:0, priceMSE:0, dealerLots:0}]));
  const histories = [];
  for (const skew of cfg.inventorySkews) for (const report of [-1,0,1]) {
    const group = rows.filter(row => row.skew === skew && row.report === report);
    if (!group.length) continue;
    const forecast = Object.fromEntries(policy.map(name => [name, bits.map(sig => {
      if (name === "ignore") return sig ? rational(cfg.accuracy) : 1-rational(cfg.accuracy);
      const p = probability(group, sig, name === "naive");
      return name === "distorted" ? p**2/(p**2+(1-p)**2) : p;
    })]));
    histories.push({skew,report,mass:sum(group.map(row => row.mass)),forecast});
    for (const row of group) for (const name of policy) {
      const p = row.signals.map(s => forecast[name][s]);
      const requests = p.map(x => 2*x-1);
      // The dealer already knows the first count. Announced policy and a coarsened
      // public mark make the second aggregate a function of that count and inventory.
      const result = call(cfg, row.result.end, requests, arm, row.posterior);
      const cell = metrics[name];
      cell.brier += row.mass*sum(p.map(x => (x-row.state)**2))/cfg.traders;
      cell.exposure += row.mass*sum(requests.map(Math.abs));
      cell.unfilled += row.mass*result.unfilled;
      cell.priceMSE += row.mass*(result.price-row.truth)**2;
      cell.dealerLots += row.mass*Math.abs(result.dealer);
    }
  }
  return {histories, metrics};
}

function adoption(cfg, lots, limit, revealed) {
  const n = lots.length;
  const fee = cfg.adoption.fee;
  const q = rational(cfg.accuracy);
  const profiles = Array.from({length:2**n}, (_, mask) => {
    const requests = lots.map((k,i) => mask & (1<<i) ? k : 0);
    const intended = sum(requests);
    const paid = requests.map(x => x ? fee : 0);
    const flows = bits.map(signal => {
      const start = book(cfg, 0, lots);
      const result = call(cfg, start, requests.map(k => (2*signal-1)*k), {limit, quote:"inventory"},
        revealed && intended ? (signal ? q : 1-q) : .5, 0);
      const end = settle(cfg, start, result.executed, result.price, 0, paid);
      return {signal, price:result.price, executed:result.executed, cash:end.cash, assets:end.assets};
    });
    const goals = empty(n);
    let priceMSE=0;
    for (const {signal,price,executed} of flows) for (const state of bits) {
      const mass = (state===signal ? q : 1-q)/2;
      const truth = cfg.anchor+(2*state-1)*cfg.shock;
      for (const [i, qty] of executed.entries()) goals[i] += mass*(qty*(truth-price)-paid[i]);
      priceMSE += mass*(price-truth)**2;
    }
    return {mask,intended,executed:sum(flows[1].executed),payoff:goals,
      aggregate:sum(goals),priceMSE,flows};
  });
  const equilibria=profiles.filter(({mask,payoff}) => payoff.every((value,i) =>
    value >= profiles[mask^(1<<i)].payoff[i]-cfg.tolerance)).map(profile => profile.mask);
  const max = Math.max(...profiles.map(profile => profile.aggregate));
  return {lots, limit, revealed, equilibria, maxProfit:profiles.filter(p => Math.abs(p.aggregate-max) <= cfg.tolerance).map(p => p.mask), profiles};
}

export function financialDevelopment(cfg) {
  const mass = countDistribution(cfg.traders, rational(cfg.accuracy), rational(cfg.correlation), "shared");
  return [-2,2].flatMap(skew => [0,4,8].map(ones => ({
    skew, ones,
    quotes:Object.fromEntries(["deepInventory","bandInventory"].map(id => {
      const arm = cfg.arms.find(a => a.id === id);
      const result = call(cfg, book(cfg, skew, Array(cfg.traders).fill(1)),
        sigs(cfg, ones).map(s => 2*s-1), arm, posteriorFromCounts(mass, ones, [1], 0));
      const {net, dealer, unfilled, price, nextSkew} = result;
      return [id,{net,dealer,unfilled,price,nextSkew}];
    })),
  })));
}

export function financialStudy(cfg) {
  const markets={}, moments={}, cognition={};
  for (const law of cfg.laws) {
    const rho = law==="independent" ? 0 : rational(cfg.correlation);
    const mass=countDistribution(cfg.traders,rational(cfg.accuracy),rho,law==="beta"?"beta":"shared");
    const q=rational(cfg.accuracy);
    const stats=summarizeCount(mass);
    const mean=sum(mass.map((p,k) => p*k));
    moments[law]={mass,...stats,variance:sum(mass.map((p,k) => p*(k-mean)**2)),
      third:sum(mass.map((p,k) => p*k*(k-1)*(k-2)))/(cfg.traders*(cfg.traders-1)*(cfg.traders-2)),
      exposure:cfg.exposure.map(w => 4*q*(1-q)*((1-rho)*sum(w.map(x=>x*x))+rho*sum(w)**2))};
    markets[law]={};
    for (const arm of cfg.arms) {
      const rows=firstStates(cfg,law,mass,arm);
      markets[law][arm.id]=marketSummary(cfg,rows);
      if (arm.id===cfg.feedback.arm) cognition[law]=feedback(cfg,rows,arm);
    }
  }
  const {laws,arms,metric}=cfg.primary;
  const cell=(l,a)=>markets[l][a][metric];
  const contrast=cell(laws[0],arms[0])-cell(laws[0],arms[1])-cell(laws[1],arms[0])+cell(laws[1],arms[1]);
  if (!laws.every(law => cell(law,arms[0])>cfg.tolerance && cell(law,arms[1])===0)) {
    throw new Error("Principal liquidity intervention is inactive.");
  }
  return {id:cfg.id,evidence:cfg.evidence,stage:cfg.stage,moments, markets, contrast, cognition,
    adoption:{id:cfg.adoption.id,
      deep:adoption(cfg,cfg.adoption.lots,cfg.adoption.deep,false),
      band:adoption(cfg,cfg.adoption.lots,cfg.adoption.band,false),
      concentrated:adoption(cfg,cfg.adoption.concentrated,cfg.adoption.deep,false),
      revealed:adoption(cfg,cfg.adoption.lots,cfg.adoption.deep,true),
      partition:adoption(cfg,[4,4],cfg.adoption.deep,false)}};
}
