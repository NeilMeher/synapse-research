import {byId,node} from "./view.mjs";

const root="./research/evidence/institutional-selective-learning-003/";
const format=(value,decimals=4)=>value.toFixed(decimals);
const titles={trigger:"History-dependent inspection",calendar:"Best fixed calendar",
  maskedTrigger:"History-dependent, masked",maskedCalendar:"Best fixed calendar, masked",
  noAudit:"Zero-inspection planner",passive:"Passive reputation"};

async function readArchive(name,directory=root){
  const response=await fetch(directory+name);
  if(!response.ok)throw new Error("Evidence archive unavailable.");
  return response.json();
}

function row(label,values){
  const line=node("tr");
  const heading=node("th",label);
  heading.scope="row";
  line.append(heading,...values.map(value=>node("td",String(value))));
  return line;
}

async function showTiming(select){
  const status=byId("inspection-timing-status");
  try{
    const summary=await readArchive("summary.json");
    const render=()=>{
      const {worlds,averages,plans}=summary.scenarios[select.value];
      status.textContent=worlds.toLocaleString("en")+" paired worlds. Best fixed slot: decision "+(plans.calendar.slot+1)+".";
      byId("inspection-timing-rows").replaceChildren(...Object.entries(averages).map(([key,r])=>
        row(titles[key],[r.audits,format(r.buyer),format(r.supplier),format(r.welfare),format(r.exclusion,3)])));
    };
    render();
    select.disabled=false;
    select.addEventListener("change",render);
  }catch{
    status.textContent="The archived table is unavailable. The findings remain linked below.";
  }
}

const timing=byId("inspection-regime");
if(timing)showTiming(timing);

const loadContracts=byId("load-contract-choices");
if(loadContracts)loadContracts.addEventListener("click",async()=>{
  const cash=byId("contract-cash"),patience=byId("contract-patience"),rule=byId("contract-renewal");
  const status=byId("contract-capital-status");
  loadContracts.disabled=true;
  status.textContent="Loading the verified contract menu…";
  try{
    const result=await readArchive("fixtures.json");
    const render=()=>{
      const comparison=result.contracts.find(c=>c.cash===Number(cash.value)&&c.patience===Number(patience.value)&&c.accuracy===.85);
      status.textContent="Seller cash "+cash.value+". Discount factor "+patience.value+
        ". Best guaranteed buyer utility across the complete menu: "+format(comparison.best)+".";
      const options=comparison.rows.filter(item=>item.rule===rule.value);
      byId("contract-capital-rows").replaceChildren(...options.map(item=>row(item.escrow?"Escrow, 0":String(item.advance),[
        item.payoffs.work?"Yes":"No",item.bestResponses.join(", "),format(item.guaranteedBuyer)])));
    };
    render();
    for(const control of [cash,patience,rule]){
      control.disabled=false;
      control.addEventListener("change",render);
    }
  }catch{
    status.textContent="The contract archive is unavailable. The exact derivation remains linked below.";
    loadContracts.disabled=false;
  }
});

async function showContinuation(select){
  const status=byId("continuation-status");
  try{
    const result=await readArchive("game.json","./research/evidence/institutional-continuation-game-001/");
    const names={buyer1:"Buyer 1",buyer2:"Buyer 2",seller:"Supplier",welfare:"Total modeled welfare"};
    const order=value=>value?"Order":"Decline";
    const render=()=>{
      const selected=result.cases[select.value];
      const baseline=result.cases.none.payoff;
      const channel={none:"No verification",T:"Transit measurement",E:"Effort verification"}[selected.channel];
      const timing=selected.uses?(selected.announced?" announced before effort":" allocated after effort"):"";
      status.textContent=`${channel}${timing}. Seller selects ${selected.selected}${selected.bestResponses.length>1?" under the registered tie rule":""}. Delivery ${format(100*selected.deliveryRate,1)}%. Slot cost ${format(selected.opportunityCost,2)}.`;
      byId("continuation-payoff").replaceChildren(...Object.entries(names).map(([key,name])=>
        row(name,[format(selected.payoff[key]),format(baseline[key])])));
      byId("continuation-histories").replaceChildren(...selected.publicHistories.map(history=>{
        const delivery=history.delivery?"Delivery":"Failed delivery";
        const label=history.report===null?"":history.report?" · positive report":" · negative report";
        return row(delivery+label,[format(100*history.buyer2Posterior,2)+"%",order(history.order1),order(history.order2)]);
      }));
    };
    render();
    select.disabled=false;
    select.addEventListener("change",render);
  }catch{
    status.textContent="The continuation archive is unavailable. The exact results remain linked below.";
  }
}

const continuation=byId("continuation-case");
if(continuation)showContinuation(continuation);
