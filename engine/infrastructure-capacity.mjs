import {computeDemand,prepareEconomy,solveLinear} from "./artha.mjs";
import {capacityAt,discounted,project,withSettings} from "./energia.mjs";
import {mapProcurement} from "./nexus.mjs";

const sum=values=>values.reduce((a,b)=>a+b,0);
const over=(actual,limit)=>actual>limit+1e-8;

export function bundleCapacity(output,codes,limits={}){
  const bounds=Object.entries(limits).map(([code,limit])=>{
    const index=codes.indexOf(code);
    if(index<0||!Number.isFinite(limit)||limit<0)throw new RangeError("Invalid sector capacity.");
    const required=output[index];
    return {code,required,limit,shortfall:Math.max(0,required-limit)};
  });
  const share=Math.min(1,...bounds.filter(row=>row.required>0).map(row=>row.limit/row.required));
  return {share,bounds};
}

function productionSummary(model,demand){
  const result=computeDemand(model,demand);
  const adjustment=sum(result.output.map((x,j)=>x*model.data.adjustments[j]/model.data.output[j]));
  const {totals}=result;
  const closure=totals.direct-(totals.valueAdded+totals.importedInputs+adjustment);
  if(Math.abs(closure)>5e-8)throw new Error("Economic use identity did not reconcile.");
  return {...totals,adjustment,closure,sectorOutput:result.output,sectorVA:result.valueAdded,
    sectorIntermediateImports:result.importedInputs};
}

function annualService(input,utilization){
  const possibilities=[[input,input.operations.yearOneRamp],[input,1],
    [withSettings(input,{operations:{reserveShare:0}}),1]];
  return possibilities.map(([settings,ramp])=>{
    const measured=capacityAt(settings,ramp);
    const usedReserved=measured.reservedGPUHours*utilization*ramp;
    if(over(usedReserved+measured.spotGPUHours,measured.activeGPUHours))
      throw new Error("Delivered reservations and sold spot service exceed active workload.");
    return {active:measured.activeGPUHours,paidReservation:measured.reservedGPUHours,
      usedReservation:usedReserved,soldSpot:measured.spotGPUHours};
  });
}

function runCase(cfg,base,model,mapping,spec){
  const limits={...cfg.limits,...spec.limits};
  const codes=model.data.industries.map(row=>row.code);
  const devicesPerRack=base.capacity.gpusPerServer*base.capacity.serversPerRack;
  const cases=[];
  for(let racks=1;racks<=limits.spaceRacks;racks++){
    const gpus=racks*devicesPerRack;
    const costs=Object.fromEntries(cfg.equipment.scaledFixedCosts.map(key=>[
      key,base.costs[key]*gpus/cfg.equipment.referenceDevices]));
    const settings={capacity:{...cfg.designs[spec.design],gpus,contractKVA:limits.gridKVA,
      workFraction:cfg.equipment.workFraction},costs,finance:spec.finance,tariff:spec.tariff,operations:spec.operations};
    const input=withSettings(base,settings);
    const service=annualService(input,cfg.equipment.reservedUseFraction);
    const calculation=project(input,{returns:false});
    const {physical:p,capital,metrics,timeline}=calculation;
    const bill=mapProcurement(capital,model,mapping,spec.profile);
    const economy=productionSummary(model,bill.demand);
    const delivery=bundleCapacity(economy.sectorOutput,codes,spec.sector);
    const resources=[
      ["hardware",gpus,limits.availableDevices],["network",gpus,limits.networkDevices],
      ["rack",p.maxRackKW,input.capacity.rackLimitKW],["grid",p.peakKVA,limits.gridKVA],
      ["overhead-cooling",p.peakFacilityKW-p.peakITKW,limits.coolingKWEquivalent],
      ["water",p.siteWaterM3,limits.waterM3Year],["capital",capital.total,limits.capitalUSD]
    ].map(([name,actual,limit])=>({name,actual,limit}));
    const blockers=resources.filter(row=>over(row.actual,row.limit)).map(row=>row.name);
    for(const row of delivery.bounds)if(over(row.required,row.limit))blockers.push("domestic:"+row.code);
    cases.push({racks,gpus,resources,blockers,service,physical:{
      installedGPUHours:p.installedGPUHours,availableGPUHours:p.availableGPUHours,itKWh:p.itKWh,
      facilityKWh:p.facilityKWh,peakKVA:p.peakKVA,waterM3:p.siteWaterM3,billingKVA:p.billingKVA},
      capital,bill,economy,delivery,timeline,finance:{projectNPV:metrics.projectNPV,equityNPV:metrics.equityNPV,
        firstPaymentGapYear:metrics.firstPaymentGapYear,minDSCR:metrics.minDSCR,unmetPayments:metrics.unmetPayments,
        minimumScheduledEquityCash:Math.min(...timeline.filter(row=>row.operatingYear>0).map(row=>row.equityCash))}});
  }
  const selected=cases.findLast(row=>row.blockers.length===0);
  return {id:spec.id,selectedRacks:selected?.racks??0,candidates:cases};
}

function networkSensitivity(cfg,panel2023,model,bundle){
  const former=prepareEconomy(panel2023);
  const codes=model.data.industries.map(row=>row.code);
  if(codes.join(",")!==former.data.industries.map(row=>row.code).join(",")||panel2023.units!==model.data.units)
    throw new Error("Incompatible coefficient crosswalk.");
  const {supplier,customer,replacedShare,localDerivativeStep:h}=cfg.procurementSensitivity;
  const i=codes.indexOf(supplier),j=codes.indexOf(customer);
  const axis=(n,index,value)=>Array.from({length:n},(_,k)=>k===index?value:0);
  if(i<0||j<0||model.A[i][j]<=0)throw new Error("The registered input link is unavailable.");
  const original=productionSummary(model,bundle);
  const coefficient=model.A[i][j];
  const allocations=fraction=>{
    const change=fraction*model.data.transactions[i][j];
    const data=structuredClone(model.data);
    data.transactions[i][j]-=change;
    data.imports[j]+=change;
    data.finalDemand[i]+=change;
    return productionSummary(prepareEconomy(data),bundle);
  };
  const tangent=solveLinear(model.IminusA,axis(codes.length,i,-coefficient*original.sectorOutput[j]));
  const plus=allocations(h).sectorOutput,minus=allocations(-h).sectorOutput;
  const error=Math.max(...tangent.map((x,k)=>Math.abs(x-(plus[k]-minus[k])/(2*h))));
  if(error>cfg.tolerance)throw new Error("Economic network tangent exceeds tolerance.");
  return {supplier,customer,coefficient,tangent,error,original,earlier:productionSummary(former,bundle),
    substituted:allocations(replacedShare),substitutedShare:replacedShare,
    diagnostics:{spectralUpper:model.diagnostics.spectralUpper,conditionInfinity:model.diagnostics.conditionInfinity}};
}

function replacementOptions(cfg,base,racks){
  const start=cfg.replacement.decisionOperatingYear;
  const gpus=racks*base.capacity.gpusPerServer*base.capacity.serversPerRack;
  const costs=Object.fromEntries(cfg.equipment.scaledFixedCosts.map(key=>[key,base.costs[key]*gpus/cfg.equipment.referenceDevices]));
  return cfg.replacement.annualPriceFactor.flatMap(annualPriceFactor=>cfg.replacement.retainedWorkAndSpotShare.map(retention=>{
    const input=withSettings(base,{capacity:{...cfg.designs.efficient,gpus,
      workFraction:cfg.equipment.workFraction,contractKVA:cfg.limits.gridKVA},costs,
      operations:{annualPriceFactor,replacementYear:start}});
    if(start<=input.operations.contractYears)throw new Error("Replacement option requires expired reservation.");
    const baseline=project(input,{returns:false});
    const aged=capacityAt(withSettings(input,{capacity:{
      workFraction:input.capacity.workFraction*retention,billFraction:input.capacity.billFraction*retention
    },operations:{reserveShare:0}}));
    const data=baseline.timeline.filter(row=>row.operatingYear>=start).map(row=>{
      const keepRevenue=aged.spotGPUHours*input.operations.spotPerHour*annualPriceFactor**(row.operatingYear-1);
      const keepCosts=aged.electricity.total+aged.waterCost+aged.activeCost+input.costs.annualFixed;
      return {year:row.operatingYear,renew:row.projectCash,keep:keepRevenue-keepCosts+row.workingCapital+row.terminal};
    });
    const streams=Object.fromEntries(["renew","keep"].map(action=>[action,discounted([0,...data.map(row=>row[action])],input.finance.projectRate)]));
    return {annualPriceFactor,retention,streams,advantage:streams.renew-streams.keep,
      decision:streams.renew>streams.keep?"renew":"keep"};
  }));
}

function historicalGate(cfg,data){
  const national=cfg.chronosPeriods.map(year=>{
    const {period,cells}=data.national.find(row=>row.period.endYear===year);
    if(!period.complete||Object.values(cells).some(cell=>cell.status!=="as published"))throw new Error("Historical scope mismatch.");
    const {route,electric,tonnes,ntkm}=cells;
    if(route.coverage!==electric.coverage||tonnes.coverage!==ntkm.coverage)throw new Error("Incompatible historical denominator.");
    return {period:period.label,routeKm:route.value,electrifiedKm:electric.value,tonnesMillion:tonnes.value,
      tonneKmBillion:ntkm.value,electrification:electric.value/route.value,meanHaulKm:1000*ntkm.value/tonnes.value,
      locators:[route,electric,tonnes,ntkm].map(cell=>cell.id)};
  });
  return {national,observationalEvidence:"D",matchedTreatmentOutcomeRows:0,identification:"unavailable",
    missing:["verified recurring commercial service dates","same-geography outcomes before and after opening",
      "verified comparison eligibility"],exactAggregateCounterexample:[
      {treated:[50,65],control:[50,45],aggregate:[100,110],differenceInDifferences:20},
      {treated:[50,45],control:[50,65],aggregate:[100,110],differenceInDifferences:-20}
    ]};
}

export function exactCapacityFixture(){
  const matrix=[[.8,-.1],[-.25,.9]];
  const output=solveLinear(matrix,[1,0]);
  const derivative=solveLinear(matrix,[0,-.25*output[0]]);
  const bounded=bundleCapacity(output,["a","b"],{b:25/139});
  const zero=bundleCapacity(output,["a","b"],{b:0});
  const exact=[180/139,50/139,-900/19321,-7200/19321,.5,0];
  if([...output,...derivative,bounded.share,zero.share].some((x,i)=>Math.abs(x-exact[i])>1e-12))
    throw new Error("Exact two-sector fixture failed.");
  return {output,derivative,share:bounded.share,zero:zero.share};
}

export function infrastructureStudy(cfg,{energia,artha,nexus,chronos}){
  const base=energia.base;
  const model=prepareEconomy(artha.panels["2024"]);
  const cases=cfg.cases.map(spec=>runCase(cfg,base,model,nexus,spec));
  const comparison=cases.find(row=>row.id==="efficient-high");
  const selected=comparison.candidates.find(row=>row.racks===comparison.selectedRacks);
  if(!selected)throw new Error("Reference bundle cannot support registered structural comparisons.");
  return {id:cfg.id,evidence:cfg.evidence,phase:cfg.phase,industryCodes:model.data.industries.map(row=>row.code),
    cases,fixture:exactCapacityFixture(),sensitivity:networkSensitivity(cfg,artha.panels["2023"],model,selected.bill.demand),
    replacement:replacementOptions(cfg,base,selected.racks),history:historicalGate(cfg,chronos)};
}
