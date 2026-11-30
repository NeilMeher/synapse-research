import assert from "node:assert/strict";
import {createServer} from "node:http";
import {createRequire} from "node:module";
import {existsSync, mkdirSync, readFileSync, statSync} from "node:fs";
import {resolve, sep} from "node:path";
import {fileURLToPath} from "node:url";

const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE ?? "playwright");
const dist = fileURLToPath(new URL("../dist", import.meta.url));
const claimCount = JSON.parse(readFileSync(new URL("../research/claim-ledger.json", import.meta.url), "utf8")).claims.length;
const mime = new Map([["html", "text/html"], ["mjs", "text/javascript"], ["css", "text/css"], ["json", "application/json"], ["md", "text/plain"]]);
const server = createServer((request, response) => {
  const pathname = new URL(request.url, "http://localhost").pathname;
  const file = resolve(dist, "." + (pathname === "/" ? "/index.html" : pathname));
  if (!file.startsWith(dist + sep) || !existsSync(file) || !statSync(file).isFile()) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, {"content-type": mime.get(file.split(".").at(-1)) ?? "text/plain"}).end(readFileSync(file));
});
if (!process.env.SYNAPSE_URL) {
  await new Promise((accept, reject) => {
    server.on("error", reject);
    server.listen(0, "127.0.0.1", accept);
  });
}
const base = process.env.SYNAPSE_URL ?? "http://127.0.0.1:" + server.address().port + "/";
const screenshots = new URL("../.browser-qa/", import.meta.url);
mkdirSync(screenshots, {recursive: true});

try {
  const browser = await chromium.launch(process.env.CHROME_PATH ? {executablePath: process.env.CHROME_PATH} : {});
  console.log("Browser", browser.version());
  try {
    for (const width of [360, 390, 768, 1440]) {
      const page = await browser.newPage({viewport: {width, height: 920}, reducedMotion: "reduce"});
      page.setDefaultTimeout(Number(process.env.SYNAPSE_BROWSER_TIMEOUT??30000));
      const errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("requestfailed", request => errors.push(request.url() + " " + request.failure()?.errorText));
      const response = await page.goto(base);
      assert.equal(response.status(), 200);
      await page.getByText(/8,000 independent synthetic tasks/).waitFor();
      assert.equal(await page.locator("#findings article").count(), 3);
      assert.equal(await page.locator("#lab-list li").count(), 12);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      await page.keyboard.press("Tab");
      assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "Skip to main content");
      const screenshot = fileURLToPath(new URL("home-" + width + ".png", screenshots));
      await page.keyboard.press("Tab");
      await page.locator(".brand").first().blur();
      if(width===1440)assert.ok((await page.locator("#map-view").boundingBox()).y<600,"The graph should be visible on the first screen.");
      await page.screenshot({path: screenshot});
      let labChoice;
      if (width > 650) {
        await page.getByRole("button", {name:"Zoom in"}).click();
        assert.ok(await page.locator("#map-view").evaluate(element => element.scrollWidth > element.clientWidth));
        await page.getByRole("button", {name:"Reset view"}).click();
        labChoice = page.locator("#map-nodes").getByRole("button", {name:"MIRAGE", exact:true});
      } else {
        assert.equal(await page.locator(".list-view").evaluate(element => element.open), true);
        labChoice = page.locator("#lab-list").getByRole("button", {name:"MIRAGE", exact:true});
      }
      await page.getByRole("searchbox", {name:"Search laboratories"}).fill("no-such-lab");
      assert.equal(await page.getByText("No laboratories match your filters.").isVisible(), true);
      await page.getByRole("searchbox", {name:"Search laboratories"}).fill("self-monitoring");
      await labChoice.click();
      assert.match(page.url(), /#lab-mirage$/);
      assert.equal(await page.locator("#lab-detail h3").textContent(), "MIRAGE");
      await page.getByText("MIRAGE evidence",{exact:true}).click();
      assert.equal(await page.locator("#lab-detail").getByRole("link",{name:"Results and dataset"}).getAttribute("href"),"./data/mirage-confirmatory.json");
      await page.getByRole("searchbox",{name:"Search laboratories"}).fill("");
      await page.getByLabel("Status",{exact:true}).selectOption("proposed");
      assert.equal(await page.locator("#lab-list li:not([hidden])").count(),0);
      await page.getByLabel("Status",{exact:true}).selectOption("all");
      await labChoice.click();
      await page.getByLabel("Focus on selected lab").check();
      assert.deepEqual(await page.locator("#lab-list li:not([hidden]) button").allTextContents(),
        ["MIRAGE","MORPHEUS","ECHO","NOESIS","REFLEX"]);
      await page.getByLabel("Focus on selected lab").uncheck();
      await page.getByRole("searchbox",{name:"Search laboratories"}).fill("payoff matrices");
      assert.deepEqual(await page.locator("#lab-list li:not([hidden]) button").allTextContents(),["AXIOM"]);
      await page.getByText("AXIOM evidence",{exact:true}).click();
      assert.equal(await page.locator("#lab-detail").getByRole("link",{name:"Payoff matrices"}).getAttribute("href"),"./axiom.html#axiom-workbench");
      await page.getByRole("searchbox",{name:"Search laboratories"}).fill("");
      await page.getByText("Scientific discovery",{exact:true}).click();
      assert.equal(await page.locator("#map-journeys").getByRole("link",{name:"EPISTEME"}).getAttribute("href"),"./episteme.html");
      await page.getByText("From computing infrastructure to national economic systems",{exact:true}).click();
      assert.equal(await page.locator("#map-journeys").getByRole("link",{name:"NEXUS scenarios"}).getAttribute("href"),"./nexus.html#evidence");
      if (width>650){
        await page.getByRole("button",{name:"Fit graph"}).click();
        assert.ok(await page.locator("#map-view").evaluate(element=>element.scrollWidth<=element.clientWidth));
        const science=page.getByRole("button",{name:"Scientific intelligence",exact:true});
        await science.click();
        assert.equal(await science.getAttribute("aria-expanded"),"false");
        assert.equal(await page.locator("#map-nodes").getByRole("button",{name:"NOESIS"}).count(),0);
        await science.click();
      }
      const summary = page.locator("#network-summary");
      const initialText = await summary.textContent();
      await page.getByRole("button", {name:"Next", exact:true}).click();
      assert.notEqual(await summary.textContent(), initialText);
      await page.getByRole("button", {name:"Play", exact:true}).click();
      await page.getByRole("button", {name:"Pause", exact:true}).click();
      await page.getByRole("button", {name:"Reset", exact:true}).click();
      assert.equal(await page.locator("#round").inputValue(), "0");
      await page.getByLabel("Archived replay").selectOption("trial-one-verified");
      assert.match(await page.locator("#scenario-tag").textContent(), /ARCHIVED/);
      await page.getByLabel("Agents", {exact:true}).fill("9");
      await page.getByRole("button", {name:"Run scenario"}).click();
      assert.equal(await page.locator("#agent option").count(), 9);
      assert.match(await page.locator("#scenario-tag").textContent(), /BROWSER/);
      const [download] = await Promise.all([
        page.waitForEvent("download"),
        page.getByRole("button", {name:"Download replay"}).click(),
      ]);
      const exported = JSON.parse(readFileSync(await download.path()));
      assert.equal(exported.scenario.settings.agents, 9);
      assert.deepEqual(exported.scenario.task, exported.comparison.task);
      await page.getByRole("button", {name:"Light theme"}).click();
      assert.equal(await page.locator("html").getAttribute("data-theme"), "light");
      await page.getByRole("link", {name:"ECHO lab", exact:true}).click();
      await page.locator("#replay-bar, .replay-bar").scrollIntoViewIfNeeded();
      await page.screenshot({path:fileURLToPath(new URL("echo-" + width + ".png", screenshots))});
      await page.getByRole("link", {name:"Dependence", exact:true}).click();
      await page.getByText(/echo2-confirmatory-001 · 16,000/).waitFor();
      assert.match(await page.locator("#robust-gap").textContent(), /-13\.75 pp/);
      assert.match(await page.locator("#robust-bounds").textContent(), /36\.0% to 94\.0%/);
      assert.equal(await page.locator("#robust-grid tr").count(),6);
      await page.getByLabel("Pairwise correlation").fill("0");
      await page.getByRole("button",{name:"Compare dependence laws"}).click();
      assert.equal(await page.locator("#robust-gap").textContent(),"0.00 pp");
      assert.equal(await page.locator("#robust-summary tr").count(),2);
      await page.getByLabel("Replay round").press("End");
      assert.equal(await page.locator("#robust-round").textContent(),"4");
      await page.getByLabel("Replay agent").selectOption("2");
      assert.equal(await page.locator("#robust-agent-data tr").count(),2);
      const [robustExport]=await Promise.all([
        page.waitForEvent("download"),
        page.getByRole("button",{name:"Download exact values and replay"}).click(),
      ]);
      const scenario=JSON.parse(readFileSync(await robustExport.path())).scenario;
      assert.equal(scenario.rho,0);
      assert.deepEqual(scenario.models[0].correctness,scenario.models[1].correctness);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      await page.locator("#robust-title").scrollIntoViewIfNeeded();
      await page.screenshot({path:fileURLToPath(new URL("echo2-" + width + ".png",screenshots))});
      const robustArtifact=await page.request.get(new URL("data/echo2-confirmatory.manifest.json",base).href);
      assert.equal((await robustArtifact.json()).id,"echo2-confirmatory-001");

      for (const [route,status] of [["mirage","mirage-confirmatory-001"],["reflex","reflex-confirmatory-001"],
        ["convergence","convergence-confirmatory-001"],["morpheus","morpheus-confirmatory-001"],
        ["alpha-decay","alpha-decay-confirmatory-001"],["noesis","noesis-confirmatory-001"],["scientia","scientia-confirmatory-001"],["episteme","episteme-confirmatory-001"],["axiom","axiom-pilot-001"],["civilizations","civilizations-confirmatory-001"],["polis","polis-confirmatory-001"],["polis2","polis2-confirmatory-001"],["artha","artha-scenario-001"],["energia","energia-scenario-001"],["nexus","nexus-scenario-001"],["chronos","chronos-scenario-001"]]) {
        const studyResponse=await page.goto(new URL(route+".html",base).href);
        assert.equal(studyResponse.status(),200);
        await page.waitForFunction(({route,status})=>document.getElementById((route==="alpha-decay"?"alpha":route==="artha"?"artha-archive":route)+"-status")?.textContent.includes(status),{route,status});
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width,route+" viewport overflow at "+width+"px");
        if (route==="mirage"){
          assert.equal(await page.locator("#mirage-metrics tr").count(),5);
          await page.getByLabel("Hint regime").selectOption("misleading");
          assert.match(await page.locator("#mirage-metrics").textContent(),/0\.2202/);
          await page.getByLabel("Forecast to plot").selectOption("oracle");
          assert.equal(await page.locator("#mirage-risk-table tr").count(),5);
        }
        if (route==="reflex"){
          await page.locator("#liquidity-evidence").filter({hasText:"58.62%"}).waitFor();
          await page.locator("#liquidity-law").selectOption("beta");
          assert.match(await page.locator("#liquidity-outcomes tr").first().textContent(),/2\.1452/);
          await page.locator("#liquidity-regime").selectOption("deepBayes");
          assert.match(await page.locator("#liquidity-outcomes tr").first().textContent(),/0\.0000/);
          assert.equal(await page.locator("#liquidity-feedback tr").count(),4);
          await page.locator("#reflex-dependence-outcomes tr").first().waitFor();
          assert.match(await page.locator("#reflex-dependence-outcomes").textContent(),/23\.96%.*64\.06%/s);
          await page.locator("#reflex-dependence-case").selectOption("zero");
          assert.match(await page.locator("#reflex-dependence-outcomes").textContent(),/16\.000.*0\.00%/s);
          await page.getByLabel("Price impact per unit").selectOption("4");
          await page.getByLabel("Market round").press("End");
          assert.match(await page.locator("#reflex-quote").textContent(),/Round 6/);
          assert.equal(await page.locator("#reflex-ledger tr").count(),11);
          assert.equal(await page.locator("#reflex-trades tr").count(),9);
        }
        if (route==="convergence"){
          assert.equal(await page.locator("#convergence-arm option").count(),22);
          await page.getByRole("button",{name:"Market outcome"}).click();
          await page.getByLabel("Order in episode").press("End");
          assert.match(await page.locator("#convergence-stage").textContent(),/executed units.*Midpoint/);
          assert.equal(await page.locator("#convergence-trades tr").count(),15);
          assert.equal(await page.locator("#convergence-contrasts tr").count(),2);
        }
        if (route==="morpheus"){
          assert.match(await page.locator("#dynamic-trust").textContent(),/29\.43.*13\.75/s);
          await page.locator("#morpheus-audit-counts tr").first().waitFor();
          assert.match(await page.locator("#morpheus-audit-counts").textContent(),/7,009 \/ 24,576/);
          await page.locator("#morpheus-audit-environment").selectOption("chanceAudit");
          assert.match(await page.locator("#morpheus-audit-counts").textContent(),/6,986 \/ 24,576/);
          await page.getByLabel("Memory timeline step").press("End");
          assert.match(await page.locator("#morpheus-step-summary").textContent(),/Step 15/);
          await page.getByLabel("Architecture").selectOption("keyword");
          assert.match(await page.locator("#morpheus-step-summary").textContent(),/keyword predicted/);
          await page.getByLabel("Regime").selectOption("clean");
          const inject=page.getByRole("button",{name:"Simulate clone divergence"});
          await inject.click();
          assert.equal(await inject.getAttribute("aria-pressed"),"true");
          assert.match(await page.locator("#morpheus-clone-note").textContent(),/Original prediction.*clone prediction/);
          await page.getByRole("row",{name:/demo-injection/}).click();
          assert.match(await page.locator("#morpheus-inspector").textContent(),/verified=false/);
          await inject.click();
          assert.equal(await page.getByRole("row",{name:/demo-injection/}).count(),0);
        }
        if (route==="alpha-decay"){
          await page.locator("#adoption-evidence").filter({hasText:"4 pure equilibria"}).waitFor();
          await page.locator("#adoption-regime").selectOption("band");
          assert.match(await page.locator("#adoption-outcomes").textContent(),/1, 2, 3, 4.*8\.00.*4\.00/);
          await page.locator("#adoption-regime").selectOption("revealed");
          assert.match(await page.locator("#adoption-outcomes").textContent(),/None/);
          assert.match(await page.locator("#capital-allocation").textContent(),/166\.84 basis points/);
          await page.getByLabel("Scenario arm").selectOption("impact4-adopters-9");
          await page.getByLabel("Episode round").press("End");
          const impacted=await page.locator("#alpha-round-summary").textContent();
          assert.match(impacted,/Round 8.*End midpoint/);
          await page.getByLabel("Scenario arm").selectOption("control0-adopters-9");
          assert.notEqual(await page.locator("#alpha-round-summary").textContent(),impacted);
          assert.equal(await page.locator("#alpha-trades tr").count(),12);
          assert.ok(await page.locator("#alpha-chart").evaluate(canvas =>
            canvas.getContext("2d").getImageData(0,0,canvas.width,canvas.height).data.some((v,i)=>i%4===3&&v>0)));
        }
        if (route==="noesis"){
          await page.locator("#finite-discovery-counts tr").first().waitFor();
          assert.match(await page.locator("#finite-discovery-counts").textContent(),/68\.50%.*1\.67130/s);
          await page.locator("#finite-discovery-world").selectOption("outOfLibrary");
          assert.match(await page.locator("#finite-discovery-counts").textContent(),/35\.87%/);
          await page.locator("#noesis-arm").selectOption("uniform_grid");
          await page.getByLabel("Archived measurement step").press("End");
          assert.match(await page.locator("#noesis-step-output").textContent(),/7 \/ 7/);
          await page.locator("#noesis-toggle-truth").click();
          assert.match(await page.locator("#noesis-truth-display").textContent(),/Ground Truth Law/);
          const measure=page.getByRole("button",{name:"Measure",exact:true});
          await page.getByLabel("Measurement location").selectOption("-1.8");
          await measure.click();
          assert.match(await page.locator("#noesis-challenge-status").textContent(),/1 of 8/);
          assert.match(await page.locator("#noesis-challenge-observations").textContent(),/-1.8/);
          for(let i=1;i<8;i++)await measure.click();
          assert.equal(await measure.isDisabled(),true);
          await page.getByRole("button",{name:"Reveal practice law"}).click();
          assert.match(await page.locator("#noesis-challenge-outcome").textContent(),/RMSE on 20 never-selectable midpoints/);
          await page.getByRole("button",{name:"Start world"}).click();
          assert.equal(await measure.isEnabled(),true);
        }
        if (route==="scientia"){
          await page.locator("#sequential-counts tr").first().waitFor();
          assert.match(await page.locator("#sequential-counts").textContent(),/6\.30%/);
          await page.locator("#sequential-rate").selectOption("3/4");
          assert.match(await page.locator("#sequential-counts").textContent(),/52\.15%/);
          await page.getByLabel("Archived design").selectOption("1");
          assert.equal(await page.locator("#scientia-study tr").count(),8);
          assert.match(await page.locator("#scientia-contrast").textContent(),/15\.32 pp/);
          await page.getByRole("button",{name:"Replay first programme"}).click();
          assert.equal(await page.locator("#scientia-trace tr").count(),20);
          await page.getByLabel("Research procedure").selectOption("replicate");
          assert.match(await page.locator("#scientia-score").textContent(),/Independent replication/);
          await page.getByLabel("Hypotheses",{exact:true}).fill("4");
          await page.getByRole("button",{name:"Generate programme"}).click();
          assert.equal(await page.locator("#scientia-trace tr").count(),4);
          assert.match(await page.locator("#scientia-budget").textContent(),/128 observations/);
          assert.match(await page.locator("#scientia-exact").textContent(),/18\.55%/);
        }
        if (route==="episteme"){
          await page.locator("#multiclaim-counts tr").first().waitFor();
          assert.match(await page.locator("#multiclaim-counts").textContent(),/2\.34%.*7\.29%/s);
          await page.locator("#multiclaim-world").selectOption("copiedNull");
          assert.match(await page.locator("#multiclaim-counts").textContent(),/85\.68%/);
          await page.locator("#selection-counts tr").first().waitFor();
          assert.match(await page.locator("#selection-counts").textContent(),/5\.08%/);
          await page.locator("#selection-world").selectOption("duplicateBoundary");
          assert.match(await page.locator("#selection-counts").textContent(),/50\.00%/);
          assert.equal(await page.locator("#episteme-observations tr").count(),1);
          assert.equal(await page.locator("#episteme-weights tr").count(),4);
          await page.getByLabel("Inquiry stage").press("End");
          assert.match(await page.locator("#episteme-decision").textContent(),/Provisionally accepted/);
          assert.equal(await page.locator("#episteme-blocks tr").count(),8);
          await page.getByLabel("Hidden-law regime").selectOption("1");
          assert.match(await page.locator("#episteme-decision").textContent(),/Unresolved/);
          await page.getByLabel("Measurement policy").selectOption("disagreement");
          await page.getByLabel("Replay example").selectOption("rejected");
          assert.match(await page.locator("#episteme-decision").textContent(),/Rejected at/);
          await page.getByRole("button",{name:"Reveal simulated truth"}).click();
          assert.match(await page.locator("#episteme-truth").textContent(),/Sine \+ quadratic.*14 disjoint/);
        }
        if (route==="axiom"){
          await page.locator("#load-contract-choices").click();
          await page.locator("#contract-capital-status").filter({hasText:"4.1875"}).waitFor();
          assert.match(await page.locator("#contract-capital-rows tr").nth(2).textContent(),/Yes.*work.*4\.1875/);
          await page.locator("#contract-renewal").selectOption("lateAudit");
          assert.match(await page.locator("#contract-capital-rows tr").nth(2).textContent(),/Yes.*shirk/);
          await page.locator("#continuation-status").filter({hasText:"Seller selects work"}).waitFor();
          assert.match(await page.locator("#continuation-payoff tr").last().textContent(),/10\.9750/);
          await page.locator("#continuation-case").selectOption("transit");
          assert.match(await page.locator("#continuation-payoff tr").last().textContent(),/11\.7250/);
          assert.equal(await page.locator("#continuation-histories tr").count(),4);
          await page.locator("#continuation-case").selectOption("effort-no-commitment");
          assert.match(await page.locator("#continuation-status").textContent(),/selects shirk/);
          assert.match(await page.locator("#axiom-response").textContent(),/2\.25.*4/);
          await page.locator("#axiom-presentation").selectOption("both");
          assert.match(await page.locator("#axiom-columns").textContent(),/Opponent B.*25\.0%.*Opponent A.*75\.0%/);
          assert.match(await page.locator("#axiom-distance").textContent(),/0\.0000/);
          await page.locator("#axiom-policy").selectOption("position");
          assert.match(await page.locator("#axiom-distance").textContent(),/1\.0000/);
          await page.locator("#axiom-game").selectOption("1");
          await page.locator("#axiom-policy").selectOption("utility");
          await page.locator("#axiom-defect").check();
          assert.match(await page.locator("#axiom-equivalence").textContent(),/fault/);
          assert.match(await page.locator("#axiom-distance").textContent(),/0\.5000/);
          await page.getByRole("spinbutton",{name:"Row A, column A, player 1 payoff"}).fill("10");
          await page.getByRole("button",{name:"Restore registered payoffs"}).click();
          assert.equal(await page.getByRole("spinbutton",{name:"Row A, column A, player 1 payoff"}).inputValue(),"4");
          const evidence=await page.request.get(new URL("data/axiom-pilot.json",base).href);
          assert.equal((await evidence.json()).summary.presentations,80);
        }
        if (route==="civilizations"){
          await page.locator("#inspection-timing-status").filter({hasText:"4,096 paired worlds"}).waitFor();
          assert.match(await page.locator("#inspection-timing-rows tr").first().textContent(),/1\.0962/);
          await page.locator("#inspection-regime").selectOption("uninformative");
          assert.match(await page.locator("#inspection-timing-status").textContent(),/768 paired worlds/);
          assert.match(await page.locator("#reputation-recovery").textContent(),/40\.38 percentage points/);
          const probeRow=page.locator("#trust-comparison").getByRole("row",{name:/Observed probes/});
          await probeRow.getByText("41.64%",{exact:true}).waitFor();
          assert.equal(await probeRow.getByText("40.89%",{exact:true}).count(),1);
          await page.locator("#trust-scenario").selectOption("delayed");
          await page.locator("#trust-contract").selectOption("prepay");
          assert.match(await page.locator("#trust-comparison-status").textContent(),/384.*longer audit delay.*Pay in advance/);
          assert.match(await page.locator("#village-mode").textContent(),/Registered first-world replay/);
          await page.locator("#village-climate").selectOption("stress");
          await page.locator("#village-policy").selectOption("pooled");
          assert.match(await page.locator("#village-contrast").textContent(),/-9\.61 pp/);
          await page.locator("#village-day").press("End");
          assert.match(await page.locator("#village-day-label").textContent(),/24 of 24/);
          for (const ledger of await page.locator("#village-ledger tr").all()){
            const [initial,made,used,lost,stored]=(await ledger.locator("td").allTextContents()).map(Number);
            assert.equal(initial+made-used-lost,stored);
          }
          await page.locator("#village-agent").selectOption("2");
          assert.match(await page.locator("#village-detail").textContent(),/Agent 3/);
          await page.getByRole("button",{name:"Run sandbox"}).click();
          assert.match(await page.locator("#village-mode").textContent(),/Live sandbox/);
          await page.getByRole("button",{name:"Next day"}).click();
          assert.match(await page.locator("#village-day-label").textContent(),/Day 2/);
          await page.getByRole("button",{name:"Load registered replay"}).click();
          assert.match(await page.locator("#village-mode").textContent(),/Registered first-world replay/);
        }
        if (route==="polis"){
          assert.equal(await page.locator(".polis-chain li").count(),4);
          assert.equal(await page.locator("#polis-agents tr").count(),8);
          const original=await page.locator("#polis-agents tr").allTextContents();
          await page.locator("#polis-policy").selectOption("fixedPrior");
          assert.deepEqual(await page.locator("#polis-agents tr").allTextContents(),original);
          assert.match(await page.locator("#polis-decision").textContent(),/fixed delivery belief/);
          await page.locator("#polis-policy").selectOption("cautious");
          assert.match(await page.locator("#polis-decision").textContent(),/recorded failure/);
          await page.locator("#polis-day").press("End");
          assert.match(await page.locator("#polis-day-label").textContent(),/24 of 24/);
          assert.equal(await page.locator("#polis-outcomes tr").count(),4);
          await page.locator("#polis-climate").selectOption("moderate");
          assert.match(await page.locator("#polis-intake").textContent(),/units consumed this day/);
        }
        if (route==="polis2"){
          assert.match(await page.locator("#polis2-interaction").textContent(),/-9\.60 pp/);
          assert.match(await page.locator("#polis2-payer").textContent(),/-0\.20/);
          await page.locator("#polis2-payment").selectOption("delivery");
          assert.match(await page.locator("#polis2-payer").textContent(),/0\.60/);
          assert.match(await page.locator("#polis2-contrast").textContent(),/0\.00 pp/);
          await page.locator("#polis2-surplus").selectOption("3");
          assert.match(await page.locator("#polis2-payer").textContent(),/0\.00/);
          assert.equal(await page.locator("#polis2-results tr").count(),4);
        }

        if(route==="artha"){
          await page.locator("#artha-status").filter({hasText:/34 industries/}).waitFor();
          assert.equal(await page.locator("#artha-output").textContent(),"$185.09m");
          await page.locator("#artha-detail").selectOption("aggregated");
          assert.equal(await page.locator("#artha-output").textContent(),"$188.41m");
          await page.locator("#artha-year").selectOption("2023");
          assert.equal(await page.locator("#artha-output").textContent(),"$191.9m");
          await page.locator("#artha-amount").fill("-1");
          assert.match(await page.locator("#artha-status").textContent(),/Enter a whole amount/);
          await page.locator("#artha-amount").fill("0");
          assert.equal(await page.locator("#artha-output").textContent(),"$0m");
          assert.equal(await page.locator("#artha-flows tr").count(),10);
        }

        if(route==="energia"){
          assert.match(await page.locator("#energia-energy").textContent(),/594\.27 MWh/);
          assert.match(await page.locator("#energia-npv").textContent(),/-\$648,033/);
          assert.equal(await page.locator("#energia-gap").textContent(),"Year 5");
          await page.locator("#energia-case").selectOption("no-debt");
          assert.equal(await page.locator("#energia-dscr").textContent(),"—");
          assert.match(await page.locator("#energia-npv").textContent(),/-\$648,033/);
          await page.locator("#energia-case").selectOption("stress");
          assert.equal(await page.locator("#energia-gap").textContent(),"Year 2");
          await page.locator("#energia-tariff").fill("-1");
          assert.match(await page.locator("#energia-input-status").textContent(),/within the displayed bounds/);
          await page.locator("#energia-grid-choice").selectOption("debtHardware");
          assert.equal(await page.locator("#energia-grid tr").count(),3);
          assert.equal(await page.locator("#energia-frontier").getByText("Pareto frontier",{exact:true}).count(),1);
        }

        if(route==="nexus"){
          assert.equal(await page.locator("#nexus-output").textContent(),"$1,208,727");
          assert.equal(await page.locator("#nexus-domestic").textContent(),"$649,000");
          await page.locator("#nexus-local").press("End");
          assert.equal(await page.locator("#nexus-domestic").textContent(),"$825,750");
          assert.equal(await page.locator("#nexus-output").textContent(),"$1,564,563");
          await page.locator("#nexus-design").selectOption("efficient");
          assert.match(await page.locator("#nexus-operating").textContent(),/544\.05 MWh.*-\$622,256/);
          assert.equal(await page.locator("#nexus-output").textContent(),"$1,564,563");
          assert.match(await page.locator("#nexus-procurement tr").filter({hasText:"Accelerator package"}).textContent(),/0%.*\$0.*\$896,000/);
          await page.locator("#nexus-buyer").selectOption("c18");
          assert.equal(await page.locator("#nexus-links tr").count(),8);
          assert.equal(await page.locator("#nexus-archive tr").count(),4);
          await page.locator("#nexus-load-capacity").click();
          await page.locator("#nexus-capacity-status").filter({hasText:/4 racks/}).waitFor();
          await page.locator("#nexus-capacity-case").selectOption("efficient-grid-upgrade");
          assert.match(await page.locator("#nexus-capacity-status").textContent(),/5 racks/);
          await page.locator("#nexus-capacity-case").selectOption("efficient-electrical-shortage");
          assert.match(await page.locator("#nexus-capacity-status").textContent(),/2 racks/);
          assert.match(await page.locator("#nexus-capacity-rows tr").nth(4).textContent(),/domestic electrical equipment/);
        }

        if(route==="chronos"){
          assert.equal(await page.locator("#chronos-national tr").count(),17);
          await page.locator("#chronos-mode").selectOption("growth");
          await page.locator("#chronos-window").selectOption("modern");
          assert.equal(await page.locator("#chronos-national tr").count(),10);
          await page.locator("#chronos-region-year").selectOption("2014");
          assert.match(await page.locator("#chronos-region-rows").textContent(),/Telangana.*1,753.*scope as ambiguous/);
          await page.locator("#chronos-synthetic").selectOption("different-trends");
          assert.match(await page.locator("#chronos-teaching").textContent(),/ATT 4.*differences-in-differences 7/);
          await page.locator("#chronos-event-window").selectOption("early");
          assert.equal(await page.locator("#chronos-events li").count(),1);
          assert.match(await page.locator("#chronos-conditional").textContent(),/64\.95%/);
          assert.match(await page.locator("#chronos-locators").textContent(),/65,510/);
        }
        if (["morpheus","alpha-decay","noesis","scientia","episteme","civilizations","polis","polis2"].includes(route)){
          const evidence=page.getByRole("link",{name:/Confirmatory results/i});
          const response=await page.request.get(new URL(await evidence.getAttribute("href"),base).href);
          assert.equal(response.status(),200);
          assert.equal((await response.json()).config.id,status);
        }
        if (width===390 || width===1440) {
          await page.evaluate(()=>scrollTo(0,0));
          await page.screenshot({path:fileURLToPath(new URL(route+"-" + width + ".png",screenshots))});
        }
      }
      assert.equal((await page.goto(new URL("academy.html",base).href)).status(),200);
      for(const [id,pattern] of [["contract-evidence",/0\.7203/],["portfolio-capacity",/309 ticks/]]){
        const exercise=page.locator("#"+id+" details").first();
        await exercise.locator("summary").click();
        await exercise.getByText(pattern).waitFor();
      }
      assert.equal(await page.locator("article.lesson").count(),21);
      assert.match(await page.locator("#academy-io-result").textContent(),/102\.04.*20\.41.*122\.45/);
      assert.match(await page.locator("#academy-energy-result").textContent(),/720\.0 kWh/);
      assert.match(await page.locator("#academy-finance-result").textContent(),/4\.13.*0\.66.*2\.00/);
      await page.locator("#academy-opt-result").filter({hasText:/frontier full-equity/}).waitFor();
      await page.locator("#academy-water-limit").press("Home");
      assert.match(await page.locator("#academy-opt-result").textContent(),/0 feasible.*frontier empty/);
      await page.locator("#academy-history-result").filter({hasText:/29\.56|129\.56/}).waitFor();
      assert.match(await page.locator("#academy-selection-result").textContent(),/Post-only difference 12.*known treatment effect 4/);
      await page.locator("#academy-trend").press("Home");
      assert.match(await page.locator("#academy-trend-result").textContent(),/DiD -2.*bias -6/);
      assert.match(await page.locator("#academy-rounding-result").textContent(),/consistent after rounding/);
      await page.locator("#academy-history").selectOption("pooled");
      assert.match(await page.locator("#academy-cooperation-result").textContent(),/Pooled history.*fulfilled.*Gini/);
      await page.locator("#academy-barter").fill("4");
      assert.match(await page.locator("#academy-resources-result").textContent(),/A \[4, 4\].*B \[4, 4\].*8 \/ 8/);
      await page.locator("#academy-opponent").fill("3");
      assert.match(await page.locator("#academy-strategy-result").textContent(),/3\.00.*3\.00.*50\.0%/);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      await page.getByLabel("Pairwise correlation").press("End");
      assert.match(await page.locator("#academy-dependence").textContent(),/65\.0% with shared shock and 65\.0%/);
      await page.getByLabel("Observation",{exact:true}).selectOption("disagree");
      assert.match(await page.locator("#academy-bayes").textContent(),/33\.33%/);
      assert.match(await page.locator("#academy-market").textContent(),/at 102, 105/);
      await page.getByLabel("Probability of choosing A").press("End");
      assert.match(await page.locator("#academy-sampling-result").textContent(),/Choice A 100.0%.*entropy 0.000.*answer 0.0%/);
      await page.locator("#academy-shared-draw").fill("100");
      assert.match(await page.locator("#academy-shared-result").textContent(),/65\.00%.*20\.00%/);
      await page.getByLabel("Voting rule",{exact:true}).selectOption("plurality");
      assert.match(await page.locator("#academy-vote-result").textContent(),/chooses A/);
      await page.locator("#academy-triple").fill("36");
      assert.match(await page.locator("#academy-triple-result").textContent(),/74\.00%.*0\.00%/);
      await page.locator("#academy-trust").fill("2");
      assert.match(await page.locator("#academy-trust-result").textContent(),/46\.67%.*zero weight/);
      assert.match(await page.locator("#academy-ewma-result").textContent(),/81\.92%.*0\.37%/);
      await page.locator("#academy-ewma-rate").fill("50");
      assert.match(await page.locator("#academy-ewma-result").textContent(),/99\.84%.*34\.39%/);
      assert.match(await page.locator("#academy-audit-result").textContent(),/0\.35.*lower risk/);
      await page.locator("#academy-audit-cost").fill("25");
      assert.match(await page.locator("#academy-audit-result").textContent(),/0\.50.*All three actions tie/);
      assert.match(await page.locator("#academy-audit-accuracy-result").textContent(),/44\.00%.*6\.160/);
      await page.locator("#academy-audit-accuracy").fill("50");
      assert.match(await page.locator("#academy-audit-accuracy-result").textContent(),/50\.00%.*no reliability information/);
      assert.match(await page.locator("#academy-decision-signal-result").textContent(),/0\.1887 bits.*decision value 0\.0000/);
      await page.locator("#academy-decision-signal").fill("95");
      assert.match(await page.locator("#academy-decision-signal-result").textContent(),/decision value 0\.3750/);
      await page.getByLabel("Printed label of the correct answer").selectOption("D");
      assert.match(await page.locator("#academy-bias-result").textContent(),/Always-A is incorrect.*Always-first-position is correct/);
      await page.getByLabel("Requested lots").press("Home");
      assert.match(await page.locator("#academy-market").textContent(),/1 of 1 lots filled/);
      assert.match(await page.locator("#academy-information").textContent(),/0\.2781 bits/);
      await page.getByLabel("Multiplicity rule").selectOption("holm");
      assert.match(await page.locator("#academy-testing").textContent(),/64\.15%.*H1, H2\./);
      await page.getByLabel("Multiplicity rule").selectOption("bh");
      assert.match(await page.locator("#academy-testing").textContent(),/H1, H2, H3\./);
      assert.equal(await page.locator("html").getAttribute("data-theme"),"light");
      await page.getByRole("button",{name:"Dark theme"}).click();
      assert.equal(await page.locator("html").getAttribute("data-theme"),"dark");
      assert.equal((await page.goto(new URL("library.html",base).href)).status(),200);
      const studies=[
        ["ECHO v1","index.html#evidence","confirmatory","echo"],
        ["ECHO 2.0","index.html#robustness","echo2-confirmatory","echo2"],
        ["MIRAGE","mirage.html","mirage-confirmatory","mirage"],
        ["REFLEX","reflex.html","reflex-confirmatory","reflex"],
        ["CONVERGENCE","convergence.html","convergence-confirmatory","convergence"],
        ["MORPHEUS","morpheus.html","morpheus-confirmatory","morpheus"],
        ["ALPHA DECAY","alpha-decay.html","alpha-decay-confirmatory","alpha-decay"],
        ["NOESIS","noesis.html","noesis-confirmatory","noesis"],
        ["SCIENTIA","scientia.html","scientia-confirmatory","scientia"],
        ["EPISTEME","episteme.html","episteme-confirmatory","episteme"],
        ["AXIOM","axiom.html","axiom-pilot","axiom"],
        ["GAME OF CIVILIZATIONS","civilizations.html","civilizations-confirmatory","civilizations"],
        ["POLIS","polis.html","polis-confirmatory","polis"],
        ["POLIS 2.0","polis2.html","polis2-confirmatory","polis2"],
        ["ARTHA","artha.html","artha-scenario","artha"],
        ["ENERGIA","energia.html","energia-scenario","energia"],
        ["NEXUS","nexus.html","nexus-scenario","nexus"],
        ["CHRONOS","chronos.html","chronos-scenario","chronos"],
      ];
      assert.deepEqual(await page.locator("#studies article h2").allTextContents(),studies.map(([name])=>name));
      for (const [index,[,route,result,paper]] of studies.entries()){
        const links=await page.locator("#studies article").nth(index).locator("a").evaluateAll(nodes=>nodes.map(n=>n.getAttribute("href")));
        assert.deepEqual(links.slice(0,5),["./"+route,"./data/"+result+".json","./data/"+result+".manifest.json","./papers/"+paper+".md","./reader.html?study="+paper]);
        if(width===1440){
          for(const href of links)assert.equal((await page.request.get(new URL(href,base).href)).status(),200);
        }
      }


      await page.locator("[data-study=chronos]").getByText("Evidence and reproduction",{exact:true}).click();
      assert.ok(await page.locator("[data-study=chronos]").getByRole("link",{name:"Read manuscript"}).isVisible());
      await page.locator("#catalogue-evidence").selectOption("Official historical data");
      assert.deepEqual(await page.locator("#studies article:not([hidden]) h2").allTextContents(),["CHRONOS"]);
      await page.locator("#catalogue-evidence").selectOption("all");
      await page.locator("#catalogue-direction").selectOption("Inconclusive");
      assert.deepEqual(await page.locator("#studies article:not([hidden]) h2").allTextContents(),["CONVERGENCE","NOESIS"]);
      await page.getByRole("link",{name:"Explore the claim ledger"}).click();
      await page.locator("#claims-count").filter({hasText:new RegExp("^" + claimCount + " claims$")}).waitFor();
      await page.locator("#claim-lab option[value='ARTHA']").waitFor({state:"attached"});
      await page.locator("#claim-lab").selectOption("ARTHA");
      assert.match(await page.locator("#artha-capped-bundle:not([hidden])").textContent(),/59\.59%/);
      await page.locator("#claim-class").selectOption("F");
      assert.match(await page.locator("#claims-count").textContent(),/0 claims/);
      await page.locator("#claim-class").selectOption("C");
      await page.locator("#claim-lab").selectOption("NEXUS");
      const temporalClaim = page.locator("#nexus-temporal-service-and-investment:not([hidden])");
      assert.deepEqual(await temporalClaim.locator("dd").allTextContents(), ["3","6","37/8","7/2"]);
      if (width === 1440) {
        const archive = await temporalClaim.getByRole("link",{name:"Archive",exact:true}).getAttribute("href");
        const response = await page.request.get(new URL(archive,base).href);
        assert.ok(response.ok());
        assert.equal((await response.json()).summary.disjointBlindChoices, 6);
      }
      const indexResponse=page.waitForResponse(new URL("data/research-index.json",base).href);
      assert.equal((await page.goto(new URL("knowledge.html?q=electrification",base).href)).status(),200);
      const searchIndex=await indexResponse;
      assert.ok(searchIndex.ok());
      assert.equal(await searchIndex.finished(),null);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      await page.locator("#knowledge-type").selectOption("Study");
      await page.locator("#knowledge-results").getByRole("button",{name:"CHRONOS",exact:true}).click();
      assert.match(await page.locator("#knowledge-edges").textContent(),/Manuscript|manuscript/);
      await page.locator("#knowledge-rel").selectOption("has limitation");
      assert.match(await page.locator("#knowledge-edges").textContent(),/limitation/i);
      assert.equal((await page.goto(new URL("reader.html?study=chronos",base).href)).status(),200);
      await page.locator("#study-paper h1").filter({hasText:/CHRONOS/}).waitFor();
      assert.equal(await page.locator("#study-paper table").count(),1);
      assert.equal(await page.getByRole("link",{name:"Original Markdown"}).getAttribute("href"),new URL("papers/chronos.md",base).href);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      await page.keyboard.press("Tab");
      assert.equal(await page.evaluate(()=>document.activeElement.textContent.trim()),"Skip to main content");
      if(width===1440){
        const navigation=await page.evaluate(()=>performance.getEntriesByType("navigation")[0].domContentLoadedEventEnd);
        console.log("Reader DOMContentLoaded at 1440px · "+Math.round(navigation)+" ms");
      }

      if(width===390){
        assert.equal((await page.goto(new URL("reader.html?report=review",base).href)).status(),200);
        await page.locator("#study-paper h1").filter({hasText:/external specialist review package/i}).waitFor();
        const nav=page.getByRole("navigation",{name:"Evidence and downloads"});
        for(const [label,title] of [
          ["Monograph",/architecture of evidence/i],
          ["Metacognition manuscript",/consequential metacognition/i],
          ["Collateral manuscript",/collateral, price feedback/i],
        ]){
          await nav.getByRole("link",{name:label,exact:true}).click();
          await page.locator("#study-paper h1").filter({hasText:title}).waitFor();
          assert.match(await page.locator("#reader-status").textContent(),/Independent review pending/);
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
        }
        console.log("Final monograph, review package and both manuscript readers passed at 390px");
      }

      assert.equal((await page.goto(new URL("observatory.html",base).href)).status(),200);
      await page.getByText(/128 planned model requests/).waitFor();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      assert.match(await page.locator("#obs-headline").textContent(),/\+0\.178.*52 \/ 64/);
      assert.deepEqual(await page.locator("#obs-metrics tr").filter({hasText:"Scorable confidence"}).locator("td").allTextContents(),["52","64"]);
      await page.getByLabel("Task family").selectOption("conditional");
      assert.deepEqual(await page.locator("#obs-metrics tr").filter({hasText:"Scorable confidence"}).locator("td").allTextContents(),["4","16"]);
      await page.getByLabel("Chart condition").selectOption("incorrectCue");
      await page.getByLabel("Response filter").selectOption("incomplete");
      assert.equal(await page.locator("#obs-task option").count(),12);
      await page.getByLabel("Task",{exact:true}).press("End");
      assert.match(await page.locator("#obs-detail").textContent(),/Correct option [A-D].*Abstained.*Scorable/s);
      if(width===390||width===1440){
        await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
        await page.screenshot({path:fileURLToPath(new URL("observatory-"+width+".png",screenshots))});
      }
      await page.getByRole("link",{name:/Explore MIRAGE 002/}).click();
      await page.getByText(/genuine model outputs · mirage-empirical-robustness-002/).waitFor();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      await page.getByLabel("Task family",{exact:true}).selectOption("wood");
      assert.deepEqual(await page.locator("#robust-arm-metrics tr").filter({hasText:"Planned requests"}).locator("td").allTextContents(),["32","32","32","32"]);
      await page.getByLabel("Cue condition",{exact:true}).selectOption("incorrect");
      await page.getByLabel("Matrix",{exact:true}).selectOption("cueLabelByAnswer");
      assert.equal(await page.locator("#robust-matrix tbody td").count(),16);
      assert.match(await page.locator("#robust-matrix-title").textContent(),/Incorrect advice/);
      await page.getByRole("button",{name:"Load recorded responses"}).click();
      await page.getByText("Recorded presentations loaded.").waitFor();
      assert.equal(await page.locator("#robust-task option").count(),32);
      await page.getByLabel("Presentation",{exact:true}).selectOption("labels");
      await page.getByLabel("Replay cue",{exact:true}).selectOption("correct");
      assert.equal(await page.locator(".robust-replay-card").count(),2);
      assert.match(await page.locator("#robust-task-detail").textContent(),/Verified C0.*Grammar order.*Suggested content C0/s);
      await page.getByLabel("Show tasks with incomplete responses").check();
      assert.equal(await page.locator("#robust-task option").count(),0);
      await page.getByText("No recorded tasks match this filter.").waitFor();
      await page.getByLabel("Show tasks with incomplete responses").uncheck();
      if(width===390||width===1440){
        await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
        await page.screenshot({path:fileURLToPath(new URL("mirage-robustness-"+width+".png",screenshots))});
      }
      await page.getByRole("link",{name:/Explore MIRAGE 004/}).click();
      await page.getByText(/192 genuine outputs.*mirage-empirical-decoding-004/).waitFor();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      assert.match(await page.locator("#decode-headline").textContent(),/-26\.3 pp.*16 \/ 16/);
      assert.deepEqual(await page.locator("#decode-metrics tr").filter({hasText:"Scorable responses"}).locator("td").allTextContents(),["16","80","80","7"]);
      await page.getByRole("button",{name:"Load recorded samples"}).click();
      await page.getByText("Recorded samples loaded.").waitFor();
      assert.equal(await page.locator("#decode-task option").count(),16);
      await page.getByLabel("Recorded configuration",{exact:true}).selectOption("moderate");
      assert.equal(await page.locator("#decode-detail article").count(),5);
      assert.match(await page.locator("#decode-detail").textContent(),/Within-task entropy.*5 answers/s);
      assert.equal(await page.locator("#decode-detail section").filter({hasText:"Reported confidence counts"}).locator("li").count(),6);
      await page.getByLabel("Recorded configuration",{exact:true}).selectOption("format");
      assert.equal(await page.locator("#decode-detail article").count(),1);
      if(width===390||width===1440){
        await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
        await page.screenshot({path:fileURLToPath(new URL("mirage-decoding-"+width+".png",screenshots))});
      }
      assert.equal((await page.goto(new URL("mirage-qwen.html",base).href)).status(),200);
      await page.getByText(/12 genuine Qwen capability outputs/).waitFor();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      assert.match(await page.locator("#qwen-headline").textContent(),/5 \/ 12.*12 \/ 12.*0 \/ 512/);
      assert.equal(await page.locator("#qwen-question option").count(),12);
      await page.getByLabel("Capability question",{exact:true}).selectOption("p3-control-05");
      assert.match(await page.locator("#qwen-answer").textContent(),/Verified answer blue box · label C.*Answer: D/s);
      assert.match(await page.locator("#qwen-shared").textContent(),/Qwen answered 2.*SmolLM2 answered 2/);
      if(width===390||width===1440){
        await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
        await page.screenshot({path:fileURLToPath(new URL("mirage-qwen-"+width+".png",screenshots))});
      }
      assert.equal((await page.goto(new URL("echo-public.html",base).href)).status(),200);
      await page.locator("#echo-data").waitFor();
      assert.match(await page.locator("#echo-language").textContent(),/54\.48%.*24\.63%.*29\.28/s);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      assert.match(await page.locator("#echo-headline").textContent(),/44\.23%.*71\.88%.*27\.65 pp/);
      assert.equal(await page.locator("#echo-optimization-rows tr").count(),10);
      assert.equal(await page.locator("#echo-question option").count(),1074);
      assert.match(await page.locator("#echo-unanimous").textContent(),/144 of 1074/);
      await page.getByLabel("Matrix measure",{exact:true}).selectOption("wrongAgreement");
      assert.match(await page.locator("#echo-matrix").textContent(),/53\.59%/);
      await page.getByLabel("Voting policy",{exact:true}).selectOption("plurality");
      assert.match(await page.locator("#echo-explore").textContent(),/63\.41%/);
      await page.getByLabel("Question",{exact:true}).selectOption({index:5});
      const question=await page.locator("#echo-question").inputValue();
      assert.match(await page.locator("#echo-replay h3").textContent(),new RegExp(question));
      for(const checkbox of await page.locator("#echo-members input").all())await checkbox.uncheck();
      assert.match(await page.locator("#echo-explore").textContent(),/Select at least one model/);
      if(width===390||width===1440){
        await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
        await page.screenshot({path:fileURLToPath(new URL("echo-public-"+width+".png",screenshots))});
      }
      assert.deepEqual(errors, []);
      const evidence = await page.request.get(new URL("data/confirmatory.manifest.json", base).href);
      assert.equal(evidence.ok(), true);
      assert.equal((await evidence.json()).status, "completed");
      console.log(width + "px: map, keyboard, layout, replay, export, theme and provenance passed");
      await page.close();
    }
    const fallback = await browser.newPage();
    await fallback.route("**/data/confirmatory.json", route => route.fulfill({status:503, body:"unavailable"}));
    await fallback.goto(base);
    await fallback.getByText(/Experiment artifact unavailable/).waitFor();
    assert.equal(await fallback.getByRole("button", {name:"Run scenario"}).isEnabled(), true);
    console.log("503 artifact fallback passed");
    const villageFallback=await browser.newPage();
    await villageFallback.route("**/data/civilizations-confirmatory.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await villageFallback.goto(new URL("civilizations.html",base).href);
    await villageFallback.getByText("Archive unavailable. The live sandbox is ready.",{exact:true}).waitFor();
    await villageFallback.getByRole("button",{name:"Run sandbox"}).click();
    assert.match(await villageFallback.locator("#village-mode").textContent(),/Live sandbox/);
    console.log("503 economy archive fallback passed");
    const missingIndia=await browser.newPage();
    await missingIndia.route("**/data/processed/artha-india.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingIndia.goto(new URL("artha.html",base).href);
    await missingIndia.getByText(/The national source tables are unavailable/).waitFor();
    assert.equal(await missingIndia.locator("#artha-amount").isDisabled(),true);
    await missingIndia.getByText(/12 deterministic comparisons/).waitFor();
    console.log("503 official dataset fallback passed");
    const missingFinance=await browser.newPage();
    await missingFinance.route("**/experiments/energia-scenario.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingFinance.goto(new URL("energia.html",base).href);
    await missingFinance.getByText(/The scenario assumptions are unavailable/).waitFor();
    assert.equal(await missingFinance.locator("#energia-case").isDisabled(),true);
    await missingFinance.getByText(/six deterministic ledgers/).waitFor();
    console.log("503 finance configuration fallback passed");
    const missingBridge=await browser.newPage();
    await missingBridge.route("**/data/processed/nexus-capital-map.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingBridge.goto(new URL("nexus.html",base).href);
    await missingBridge.getByText(/The linked source data are unavailable/).waitFor();
    assert.equal(await missingBridge.locator("#nexus-local").isDisabled(),true);
    await missingBridge.getByText(/four matched deterministic scenarios/).waitFor();
    console.log("503 procurement concordance fallback passed");
    const missingHistory=await browser.newPage();
    await missingHistory.route("**/data/processed/chronos-rail.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingHistory.goto(new URL("chronos.html",base).href);
    await missingHistory.getByText(/Historical source files are unavailable/).waitFor();
    assert.equal(await missingHistory.locator("#chronos-metric").isDisabled(),true);
    await missingHistory.locator("#chronos-synthetic").selectOption("spillover");
    assert.match(await missingHistory.locator("#chronos-teaching").textContent(),/bias -2/);
    console.log("503 historical data fallback passed");
    const missingIndex=await browser.newPage();
    await missingIndex.route("**/data/research-index.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingIndex.goto(new URL("knowledge.html?q=freight",base).href);
    await missingIndex.getByText(/Registry search remains available/).waitFor();
    assert.ok(await missingIndex.locator("#knowledge-results li").count()>0);
    console.log("503 research index fallback passed");
    const missingEmpirical=await browser.newPage();
    await missingEmpirical.route("**/empirical/**/responses.ndjson",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingEmpirical.goto(new URL("observatory.html",base).href);
    await missingEmpirical.getByText(/The empirical archive is unavailable/).waitFor();
    assert.equal(await missingEmpirical.locator("#obs-data").isVisible(),false);
    console.log("503 empirical archive fallback passed");
    const missingRobust=await browser.newPage();
    await missingRobust.route("**/mirage-empirical-robustness-002/analysis.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingRobust.goto(new URL("mirage-robustness.html",base).href);
    await missingRobust.getByText(/MIRAGE 002 archive is unavailable/).waitFor();
    assert.equal(await missingRobust.locator("#robust-outcomes").isVisible(),false);
    console.log("503 MIRAGE 002 archive fallback passed");
    const missingDecoding=await browser.newPage();
    await missingDecoding.route("**/mirage-empirical-decoding-004/analysis.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingDecoding.goto(new URL("mirage-decoding.html",base).href);
    await missingDecoding.getByText(/decoding archive is unavailable/).waitFor();
    assert.equal(await missingDecoding.locator("#decode-outcomes").isVisible(),false);
    console.log("503 MIRAGE 004 archive fallback passed");
    const missingQwen=await browser.newPage();
    await missingQwen.route("**/empirical/qwen/capability-review.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingQwen.goto(new URL("mirage-qwen.html",base).href);
    await missingQwen.getByText(/Qwen capability archive is unavailable/).waitFor();
    assert.equal(await missingQwen.locator("#qwen-results").isVisible(),false);
    console.log("503 Qwen capability archive fallback passed");
    const missingEchoPublic=await browser.newPage();
    await missingEchoPublic.route("**/echo-public-empirical-001/results.json",route=>route.fulfill({status:503,body:"unavailable"}));
    await missingEchoPublic.goto(new URL("echo-public.html",base).href);
    await missingEchoPublic.getByText(/ECHO public archive is unavailable/).waitFor();
    assert.equal(await missingEchoPublic.locator("#echo-data").isVisible(),false);
    console.log("503 ECHO public archive fallback passed");
    if(process.env.AXE_SCRIPT){
      const violations=[];
      const scoped={"civilizations.html":"#reputation-recovery, #inspection-timing","axiom.html":"#institutional-liquidity, #institutional-continuation",
        "reflex.html":"#market-dependence, #endogenous-liquidity","alpha-decay.html":"#capital-allocation, #strategic-adoption","nexus.html":"#capacity-study"};
      const auditRoutes=["index.html","chronos.html","knowledge.html?q=electrification","library.html","claims.html","reader.html?study=chronos","academy.html","observatory.html","mirage-robustness.html","mirage-decoding.html","mirage-qwen.html","echo-public.html","noesis.html","scientia.html","episteme.html",...Object.keys(scoped)];
      for(const width of [390,1440]){
        const page=await browser.newPage({viewport:{width,height:900},reducedMotion:"reduce"});
        for(const path of auditRoutes){
          await page.goto(new URL(path,base).href);
          if(path==="observatory.html")await page.locator("#obs-data").waitFor();
          if(path==="mirage-robustness.html")await page.locator("#robust-outcomes").waitFor();
          if(path==="mirage-decoding.html")await page.locator("#decode-outcomes").waitFor();
          if(path==="mirage-qwen.html")await page.locator("#qwen-results").waitFor();
          if(path==="echo-public.html")await page.locator("#echo-data").waitFor();
          await page.evaluate(()=>document.fonts.ready);
          await page.addScriptTag({path:process.env.AXE_SCRIPT});
          for(const theme of ["dark","light"]){
            await page.locator("html").evaluate((element,value)=>{element.dataset.theme=value;},theme);
            const results=await page.evaluate(selector=>{
              const options={runOnly:["wcag2a","wcag2aa","wcag21a","wcag21aa"]};
              return selector?window.axe.run({include:[selector]},options):window.axe.run(options);
            },scoped[path]??null);
            violations.push(...results.violations.map(issue=>({width,path,theme,id:issue.id,
              targets:issue.nodes.map(details=>details.target).slice(0,12)})));
          }
        }
        await page.close();
      }
      assert.deepEqual(violations,[]);
      console.log("axe accessibility checks passed on "+auditRoutes.length+" routes at two widths in both themes");
    }
  } finally {
    await browser.close();
  }
} finally {
  if (server.listening) server.close();
}
