import {setupTheme} from "./theme.mjs";
import {byId} from "./view.mjs";

setupTheme();
const lab=byId("claim-lab");
const evidence=byId("claim-class");
const claims=[...byId("claim-results").querySelectorAll("article")];
for(const name of [...new Set(claims.map(item=>item.dataset.lab))].sort())lab.add(new Option(name,name));

function filter(){
  let count=0;
  for(const item of claims){
    item.hidden=(lab.value!=="all"&&lab.value!==item.dataset.lab)||
      (evidence.value!=="all"&&evidence.value!==item.dataset.evidence);
    if(!item.hidden)count++;
  }
  byId("claims-count").textContent=count+" "+(count===1?"claim":"claims");
}
lab.addEventListener("change",filter);
evidence.addEventListener("change",filter);
filter();
