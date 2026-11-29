import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync, readFileSync, writeFileSync} from "node:fs";
import {solveContinuation} from "../../engine/institutional-continuation.mjs";

const root = new URL("../../", import.meta.url);
const protocolPath = "research/institutional-continuation/protocol.json";
const read = path => readFileSync(new URL(path, root));
const bytes = read(protocolPath);
const protocol = JSON.parse(bytes);
const [mode, revision] = process.argv.slice(2);
if (!["run","verify"].includes(mode)) throw new Error("Use run <freeze-commit> or verify.");
const directory = "research/evidence/" + protocol.id + "/";
const manifestPath = directory + "manifest.json";
const frozen = mode === "run" ? revision : JSON.parse(read(manifestPath)).protocolCommit;
if (!/^[a-f0-9]{40}$/.test(frozen)) throw new Error("An exact freeze commit is required.");
const shallow = execFileSync("git", ["rev-parse", "--is-shallow-repository"], {cwd:root, encoding:"utf8"}).trim() === "true";
if ((mode === "run" || !shallow) && !execFileSync("git", ["show", frozen + ":" + protocolPath], {cwd:root}).equals(bytes)) {
  throw new Error("The exact protocol differs from the frozen revision.");
}
const serialize = value => Buffer.from(JSON.stringify(value) + "\n");
const hash = value => ({bytes:value.length, sha256:createHash("sha256").update(value).digest("hex")});
const study = solveContinuation(protocol);
const archivePath = directory + "game.json";
const archive = serialize(study);
const manifest = serialize({id:protocol.id, evidence:protocol.evidence, stage:protocol.stage,
  status:"completed", protocolCommit:frozen, protocol:hash(bytes), outputs:{"game.json":hash(archive)}});
if (mode === "run") mkdirSync(new URL(directory, root));
for (const [path, data] of [[archivePath, archive], [manifestPath, manifest]]) {
  if (mode === "run") writeFileSync(new URL(path, root), data, {flag:"wx"});
  else if (!read(path).equals(data)) throw new Error("Frozen result differs: " + path);
}
console.log(JSON.stringify({mode, cases:Object.keys(study.cases).length, rankings:study.rankings,
  primary:Object.fromEntries(protocol.primary.map(id => [id, study.cases[id].payoff]))}));
