import {byId,node} from "./view.mjs";

const archive="./research/evidence/reflex-endogenous-liquidity-003/";
const number=(x,digits=4)=>x.toFixed(digits);
const percent=x=>number(x*100,2)+"%";

async function loadEvidence(file){
  const response=await fetch(archive+file);
  if(!response.ok)throw new Error("Exact archive unavailable.");
  return response.json();
}

function row(title, values){
  const tr=node("tr");
  const th=node("th",title);
  th.scope="row";
  tr.append(th,...values.map(value=>node("td",value)));
  return tr;
}

async function renderLiquidity(law,regime){
  const status=byId("liquidity-evidence");
  try{
    const archive=await loadEvidence("study.json");
    const render=()=>{
      const cell=archive.markets[law.value][regime.value];
      const names={ignore:"Ignore first quote",conditional:"Condition on the quote and own signal",
        naive:"Treat quote as independent",distorted:"Square the conditional odds"};
      status.textContent="Class A exact evidence. "+cell.states+" weighted market states. The band binds in "+percent(cell.binding)+".";
      byId("liquidity-outcomes").replaceChildren(
        row("Unfilled lots",[number(cell.unfilled)]),
        row("Dealer lots executed",[number(cell.dealerLots)]),
        row("Clearing price MSE, ticks²",[number(cell.priceMSE)]),
        row("30-tick error event",[percent(cell.tailProbability)]),
        row("Worst 5% mean error, ticks",[number(cell.expectedShortfall)]));
      byId("liquidity-feedback").replaceChildren(...Object.entries(archive.cognition[law.value].metrics)
        .map(([key,m])=>row(names[key],[number(m.brier),number(m.exposure),number(m.unfilled)])));
    };
    render();
    for(const control of [law,regime]){
      control.disabled=false;
      control.addEventListener("change",render);
    }
  }catch{
    status.textContent="The archived results are unavailable. The research report remains linked below.";
  }
}

async function renderAdoption(select){
  const status=byId("adoption-evidence");
  try{
    const archive=await loadEvidence("adoption.json");
    const render=()=>{
      const cell=archive[select.value];
      status.textContent=cell.equilibria.length+" pure "+(cell.equilibria.length===1?"equilibrium":"equilibria")+
        " across "+cell.profiles.length+" exact adoption profiles.";
      byId("adoption-outcomes").replaceChildren(...cell.equilibria.map(mask=>{
        const r=cell.profiles[mask];
        const names=cell.lots.flatMap((_,i)=>mask&(1<<i)?[String(i+1)]:[]);
        return row(names.length?names.join(", "):"None",
          [number(r.intended,2),number(r.executed,2),number(r.aggregate,2),number(r.priceMSE,2)]);
      }));
    };
    render();
    select.disabled=false;
    select.addEventListener("change",render);
  }catch{
    status.textContent="The exact profiles are unavailable. The research report remains linked below.";
  }
}
const law=byId("liquidity-law");
if(law)renderLiquidity(law,byId("liquidity-regime"));
const adoption=byId("adoption-regime");
if(adoption)renderAdoption(adoption);
