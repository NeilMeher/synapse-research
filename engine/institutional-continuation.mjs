import {rational, updateFinite} from "./noesis-finite.mjs";
import {reconcileResources} from "./resources.mjs";

const bits = [0, 1];
const efforts = ["shirk", "work"];
const chance = (rate, bit) => bit ? rate : 1 - rate;
const mean = (weights, values) => weights[0] * values[0] + weights[1] * values[1];
const total = values => values.reduce((sum, value) => sum + value, 0);
const weights = prior => [1 - prior, prior];

function parse(config, scenario) {
  const {channel} = scenario;
  const rate = scenario.accuracy ?? config.accuracy[channel] ?? 0;
  return {
    ...config, ...scenario,
    accuracy: rational(rate),
    prior: rational(config.prior),
    buyer2Prior: rational(scenario.buyer2Prior ?? config.prior),
    discount: rational(scenario.discount ?? config.discount),
    opportunityCost: channel === "none" ? 0 : rational(scenario.opportunityCost ?? config.opportunityCost),
    delivery: Object.fromEntries(efforts.map(effort => [effort, config.delivery[effort].map(rational)])),
    buyer1: {...config.buyer1, value: (scenario.buyer1Value ?? config.buyer1.value).map(rational)},
    buyer2: {...config.buyer2, value: config.buyer2.value.map(rational)},
  };
}

function reports(channel) {
  return channel === "none" ? [null] : bits;
}

function signalRates(spec, effort) {
  if (spec.channel === "none") return [0, 0];
  if (spec.channel === "T") return [1 - spec.accuracy, spec.accuracy];
  const rate = effort === "work" ? spec.accuracy : 1 - spec.accuracy;
  return [rate, rate];
}

function buy(posterior, terms, tolerance) {
  return mean(posterior, terms.value) - terms.price > tolerance;
}

function histories(spec, inferenceEffort) {
  return bits.flatMap(delivery => reports(spec.channel).map(report => {
    const first = updateFinite(weights(spec.prior), spec.delivery[inferenceEffort], delivery).posterior;
    const first2 = updateFinite(weights(spec.buyer2Prior), spec.delivery[inferenceEffort], delivery).posterior;
    if (!first || !first2) throw new Error("Unsupported delivery history.");
    const likelihood = signalRates(spec, inferenceEffort);
    const posterior = report === null ? first : updateFinite(first, likelihood, report).posterior;
    const posterior2 = report === null ? first2 : updateFinite(first2, likelihood, report).posterior;
    if (!posterior || !posterior2) throw new Error("Unsupported report history.");
    const discretionary = buy(posterior, spec.buyer1, spec.tolerance);
    const order1 = spec.rule === "report" ? report === 1 :
      spec.rule === "delivery" ? delivery === 1 : discretionary;
    return {delivery, report, afterDelivery:first[1], posterior:posterior[1],
      buyer2Posterior:posterior2[1], discretionary, order1,
      order2:buy(posterior2, spec.buyer2, spec.tolerance)};
  }));
}

function settle(spec, effort, theta, action) {
  const {delivery, order1, order2} = action;
  const work = Number(effort === "work");
  const {buyer1, buyer2, advance, price, sellerCash, effortCost, discount} = spec;
  const cash = [buyer1.cash, buyer2.cash, sellerCash, 0, 0];
  const initialCash = total(cash);
  const input = effortCost * work;
  const due = price - advance;
  function pay(from, to, amount) {
    if (!Number.isSafeInteger(amount) || amount < 0 || cash[from] < amount) throw new Error("Infeasible posting.");
    cash[from] -= amount;
    cash[to] += amount;
  }
  pay(0, 2, advance);
  if (spec.escrow) pay(0, 3, due);
  pay(2, 4, input);
  if (spec.escrow || delivery) pay(spec.escrow ? 3 : 0, delivery ? 2 : 0, due);
  const earlyCash = cash.slice();
  if (order1) {
    pay(0, 2, buyer1.price);
    pay(2, 4, buyer1.cost);
  }
  if (order2) {
    pay(1, 2, buyer2.price);
    pay(2, 4, buyer2.cost);
  }
  const nextUnits = Number(order1) + Number(order2);
  const produced = 1 + nextUnits;
  const consumed = 1 + delivery + nextUnits;
  const destroyed = 1 - delivery;
  reconcileResources([initialCash, 1], [0, produced], [0, consumed], [0, destroyed],
    cash.map(amount => [amount, 0]));
  if (cash[3] !== 0 || cash[4] !== input + Number(order1)*buyer1.cost + Number(order2)*buyer2.cost) {
    throw new Error("Escrow or real input account does not clear.");
  }
  const realCost = input + discount*(Number(order1)*buyer1.cost + Number(order2)*buyer2.cost);
  const grossValue = spec.initialValue + spec.deliveryValue*delivery +
    discount*(Number(order1)*buyer1.value[theta] + Number(order2)*buyer2.value[theta]);
  const outcome = {
    buyer1: spec.initialValue + spec.deliveryValue*delivery - spec.opportunityCost +
      earlyCash[0] - buyer1.cash + discount*(cash[0] - earlyCash[0] + Number(order1)*buyer1.value[theta]),
    buyer2: discount*(cash[1] - buyer2.cash + Number(order2)*buyer2.value[theta]),
    seller: earlyCash[2] - sellerCash + discount*(cash[2] - earlyCash[2]),
    welfare: grossValue - realCost - spec.opportunityCost,
  };
  if (Math.abs(outcome.buyer1 + outcome.buyer2 + outcome.seller - outcome.welfare) > spec.tolerance) {
    throw new Error("Transfers failed to cancel in welfare.");
  }
  return {cash, earlyCash, produced, consumed, destroyed, outcome};
}

function evaluate(spec, effort, decisions) {
  if (effort === "work" && spec.sellerCash + spec.advance < spec.effortCost) return null;
  const rates = signalRates(spec, effort);
  const paths = [];
  for (const theta of bits) for (const action of decisions) {
    const {delivery, report, order1} = action;
    const mass = weights(spec.prior)[theta] * chance(spec.delivery[effort][theta], delivery) *
      (report === null ? 1 : chance(rates[theta], report));
    if (mass > 0) paths.push({theta, delivery, report, mass, ...settle(spec, effort, theta, action)});
    if (spec.rule === "report" && order1 !== (report === 1)) throw new Error("Published covenant did not settle.");
  }
  const average = fn => total(paths.map(path => path.mass * fn(path)));
  if (Math.abs(average(() => 1) - 1) > spec.tolerance) throw new Error("Path probability mass must be one.");
  return {
    deliveryRate: average(path => path.delivery),
    renewalRate: total(decisions.filter(action => action.order1).map(action =>
      total(paths.filter(path => path.delivery === action.delivery && path.report === action.report)
        .map(path => path.mass)))),
    payoffs: Object.fromEntries(["buyer1", "buyer2", "seller", "welfare"].map(key =>
      [key, average(path => path.outcome[key])])),
    paths,
  };
}

function solve(config, scenario) {
  const spec = parse(config, scenario);
  if (spec.rule === "report" && (spec.channel !== "E" || !spec.announced)) {
    throw new Error("The seller must know any effort-dependent covenant.");
  }
  if (spec.buyer2.price !== spec.buyer2.cost) throw new Error("Buyer 2 must have a zero-margin standing order.");
  const beliefPolicies = efforts.map(effort => histories(spec, effort));
  if (beliefPolicies[0].some(({order1}, i) => order1 !== beliefPolicies[1][i].order1)) {
    throw new Error("Additional continuation assessments required outside the registered design.");
  }
  const original = efforts.map(effort => evaluate(spec, effort, beliefPolicies[0]));
  const best = Math.max(0, ...original.map(row => row?.payoffs.seller ?? -Infinity));
  if (best <= spec.tolerance) throw new Error("Supplier participation is not strict in the registered case.");
  const bestResponses = efforts.filter((_, i) => Math.abs((original[i]?.payoffs.seller ?? -Infinity) - best) < spec.tolerance);
  const selected = bestResponses[0];
  const publicHistories = beliefPolicies[efforts.indexOf(selected)];
  const deviations = Object.fromEntries(efforts.map((effort, i) => {
    const row = evaluate(spec, effort, publicHistories);
    if (row && Math.abs(row.payoffs.seller - original[i].payoffs.seller) > spec.tolerance) {
      throw new Error("Buyer 2's orders changed the supplier's margin.");
    }
    return [effort, row];
  }));
  const chosen = deviations[selected];
  const observations = spec.channel === "none" ? [] : [{id:"public-1", kind:spec.channel}];
  if (spec.copy) observations.push({id:"public-1", kind:spec.channel});
  const uses = new Set(observations.map(({id}) => id)).size;
  if (uses > spec.budget) throw new Error("Shared verification inventory exceeded.");
  return {channel:spec.channel, announced:Boolean(spec.announced), opportunityCost:spec.opportunityCost,
    observations, uses, selected, bestResponses, workFeasible:deviations.work !== null,
    participation:{buyer1:chosen.payoffs.buyer1 >= -spec.tolerance, buyer2:true, seller:true},
    payoff:chosen.payoffs, deliveryRate:chosen.deliveryRate, renewalRate:chosen.renewalRate,
    publicHistories, deviations};
}

function deliveryTransitRules(config, channel) {
  const spec = parse(config, {channel});
  const n = 2 * reports(channel).length;
  return Array.from({length:2 ** n}, (_, rule) => {
    const choice = history => Boolean(rule & (1 << history));
    const probabilities = efforts.map(effort =>
      total(bits.flatMap(theta => bits.flatMap(delivery => reports(channel).map((report, i) => {
        const index = delivery * reports(channel).length + i;
        const evidence = report === null ? 1 : chance(signalRates(spec, effort)[theta], report);
        return choice(index) ? weights(spec.prior)[theta]*chance(spec.delivery[effort][theta], delivery)*evidence : 0;
      })))));
    const renewalGap = probabilities[1] - probabilities[0];
    const deliveryGap = mean(weights(spec.prior), spec.delivery.work) - mean(weights(spec.prior), spec.delivery.shirk);
    const effortGap = deliveryGap*(spec.price-spec.advance) - spec.effortCost +
      spec.discount*(spec.buyer1.price-spec.buyer1.cost)*renewalGap;
    return {rule, renewalGap, effortGap};
  });
}

function checkIdentification(config) {
  const spec = parse(config, {channel:"T"});
  const equivalents = [[.5, 0], [.25, .5]].map(([prior, effortProbability]) => ({
    prior, effortProbability,
    delivery:mean(weights(prior), spec.delivery.shirk)*(1-effortProbability) +
      mean(weights(prior), spec.delivery.work)*effortProbability,
    transitPositive:mean(weights(prior), signalRates(spec, "shirk")),
    effortPositive:mean(weights(effortProbability), [1-rational(config.accuracy.E), rational(config.accuracy.E)]),
  }));
  const mixed = parse(config, {channel:"E", discount:"1/2"});
  const mixWeights = [1/4, 1/4, 1/4, 1/4];
  const {posterior:afterDelivery} = updateFinite(mixWeights, [...mixed.delivery.shirk, ...mixed.delivery.work], 0);
  const {posterior} = updateFinite(afterDelivery, [...signalRates(mixed, "shirk"), ...signalRates(mixed, "work")], 1);
  return {equivalents, mixedTie:{workProbability:.5, afterFailure:afterDelivery[1]+afterDelivery[3],
    afterFailureAndEffortPositive:posterior[1]+posterior[3]}};
}

export function solveContinuation(config) {
  const cases = Object.fromEntries(config.cases.map(scenario => [scenario.id, solve(config, scenario)]));
  const ranking = key => config.primary.slice().sort((left, right) => cases[right].payoff[key] - cases[left].payoff[key]);
  return {id:config.id, evidence:config.evidence, stage:config.stage, cases,
    rankings:Object.fromEntries(["buyer1","buyer2","seller","welfare"].map(key => [key, ranking(key)])),
    enforceableRules:{delivery:deliveryTransitRules(config, "none"), transit:deliveryTransitRules(config, "T")},
    identification:checkIdentification(config)};
}
