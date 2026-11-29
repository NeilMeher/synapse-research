"""Bounded, patch-only worker runner for the SYNAPSE repository."""
import argparse
from contextlib import contextmanager
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".worker-local"
CLI = LOCAL / "opencode" / "opencode.exe"
CLI_SHA256 = "e6c299e3276d7f693eebaf24447101fa61a987be160d2ab0d1edeb90a7452e51"
BOARD = ROOT / "research/task-board/queue.json"
CATALOG = "https://opencode.ai/inference/v1/models"
BASE_URL = "https://opencode.ai/inference/openai/v1"
MODELS = {
    "lightning": "nemotron-3.5-lightning-free",
    "super": "nemotron-3.5-super-vl-free",
}
SYNTHETIC_SMOKE = (
    'Read the approved synthetic input object supplied below. Return JSON only in the form '
    '{"product": number, "code": string}. Compute width × height and preserve code. '
    'Do not read or write any file, call a tool, or claim that tests were run.\n'
    '{"width":7,"height":6,"code":"public-fixture"}'
)
BASELINE = (
    ("node", "research/infrastructure-capacity/run.mjs", "verify"),
    ("python", "-B", "research/infrastructure-capacity/reference.py"),
    ("node", "scripts/programme-evidence.mjs", "verify"),
)
SAFE_PATH = re.compile(r"(?:tests/fixtures|research/worker-proposals)/[a-z0-9-]+\.(?:json|md|py|mjs)")
ID = re.compile(r"[a-z0-9][a-z0-9-]{2,63}")


class Blocked(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".new")
    tmp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def digest(data):
    return sha256(data).hexdigest()


def catalogue():
    try:
        if os.name == "nt":
            shell = shutil.which("pwsh") or shutil.which("powershell")
            command = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + (
                "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; "
                f"(Invoke-WebRequest -UseBasicParsing '{CATALOG}' -MaximumRedirection 0 -TimeoutSec 14).Content"
            )
            result = subprocess.run(
                [shell,"-NoProfile","-NonInteractive","-Command",command],
                capture_output=True,timeout=20,check=True,
            )
            if len(result.stdout)>4_000_000:
                raise ValueError("Catalogue exceeded the byte limit")
            data = json.loads(result.stdout)
        else:
            with build_opener(NoRedirect()).open(Request(CATALOG, headers={"Accept":"application/json"}),timeout=15) as res:
                data = json.loads(res.read(4_000_000))
        return {row["id"]:row for row in data["data"]}
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as error:
        raise Blocked("Live public pricing catalogue unavailable") from error


def free_record(role, public_models):
    model = MODELS.get(role)
    row = public_models.get(model, {})
    cost = row.get("cost", {})
    text = cost.get("text", {})
    for direction in ("input","output"):
        entry = text.get(direction, {})
        if type(entry.get("price")) not in (int,float) or entry["price"] != 0:
            raise Blocked("Explicit zero input and output pricing required")
        if set(entry)-{"price","cache"} or any(
            type(x) not in (int,float) or x != 0 for x in entry.get("cache",{}).values()
        ):
            raise Blocked("Unknown or nonzero cache tariff")
    if (model is None or row.get("owned_by") != "opencode" or
        row.get("api",{}).get("chat-completions",{}).get("base_url") != BASE_URL or
        row.get("recommended_api") != "chat-completions" or set(cost) != {"text"}):
        raise Blocked("Catalogue model, provenance, tariff or endpoint changed")
    return row


def installed():
    if LOCAL.resolve()!=LOCAL:
        raise Blocked("Worker state directory has been redirected")
    if not CLI.is_file() or digest(CLI.read_bytes()) != CLI_SHA256:
        raise Blocked("Approved OpenCode 2.4.2 executable is missing or changed")
    managed = os.environ.get("PROGRAMDATA")
    if managed and (Path(managed) / "opencode").exists():
        raise Blocked("Machine-managed OpenCode configuration would affect this isolated run")


def isolated_env(home, model, prompt_file, audit_file):
    env = {key:os.environ[key] for key in ("SystemRoot","SystemDrive","WINDIR","COMSPEC")
           if key in os.environ}
    paths = {
        "USERPROFILE":home, "APPDATA":home/"appdata", "LOCALAPPDATA":home/"local",
        "XDG_CONFIG_HOME":home/"config", "XDG_DATA_HOME":home/"data",
        "XDG_STATE_HOME":home/"state", "XDG_CACHE_HOME":home/"cache", "TEMP":home/"tmp", "TMP":home/"tmp",
    }
    for key,path in paths.items():
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    env.update({
        "Path":str(Path(os.environ.get("SystemRoot","C:/Windows"))/"System32"),
        "SYNAPSE_WORKER_MODEL":model, "SYNAPSE_WORKER_PROMPT":str(prompt_file),
        "SYNAPSE_WORKER_AUDIT":str(audit_file), "OPENCODE_DISABLE_TELEMETRY":"1",
        "GIT_CONFIG_NOSYSTEM":"1",
    })
    return env


def retry_until(event):
    value = event.get("retryAfter") or ""
    now = time.time()
    if value.isdecimal():
        return now + max(60,int(value))
    try:
        return max(now+60, parsedate_to_datetime(value).timestamp())
    except (ValueError, TypeError):
        return now+60


def provider_cooldown():
    until = 0
    for path in (LOCAL/"reports").glob("*.json"):
        obj = read(path)
        if path.name.startswith("smoke-"):
            runs = obj
        else:
            runs = obj.get("runs",[])
        for attempt in runs:
            until=max(until,attempt.get("retryUntil",0))
    return until


def check_provider_cooldown():
    until=provider_cooldown()
    if until>time.time():
        stamp=datetime.fromtimestamp(until,UTC).isoformat(timespec="seconds")
        raise Blocked("OpenCode provider cooldown until "+stamp)


def hosted(role,prompt,timeout):
    check_provider_cooldown()
    installed()
    row = free_record(role, catalogue())
    model = row["id"]
    with tempfile.TemporaryDirectory(prefix="synapse-worker-") as run:
        folder = Path(run)
        home, cwd = folder/"home", folder/"session"
        guard = cwd/".opencode"/"plugins"
        guard.mkdir(parents=True)
        shutil.copyfile(Path(__file__).with_name("guard.js"),guard/"synapse-guard.js")
        code = {"action":"*","resource":"*","effect":"deny"}
        put(cwd/"opencode.json", {
            "model":"opencode/"+model,"default_agent":"worker","snapshots":False,
            "permissions":[code],"compaction":{"auto":False},
            "agents":{"worker":{"mode":"primary","steps":1,"permissions":[code],
                                "model":"opencode/"+model},
                      "title":{"disabled":True},"summary":{"disabled":True}},
            "policies":[{"action":"provider.use","resource":"*","effect":"deny"},
                        {"action":"provider.use","resource":"opencode","effect":"allow"},
                        {"action":"tool.use","resource":"*","effect":"deny"}],
        })
        prompt_file, audit_file = folder/"synthetic.txt", folder/"events.jsonl"
        prompt_file.write_text(prompt,encoding="utf-8")
        env = isolated_env(home,model,prompt_file,audit_file)
        start = time.monotonic()
        command = [str(CLI),"run","--standalone","--title","SYNAPSE trial",
                   "--agent","worker","--model","opencode/"+model,"--format","json",
                   "Complete the synthetic exercise in the approved prompt."]
        try:
            result = subprocess.run(command,cwd=cwd,env=env,capture_output=True,timeout=timeout)
        except subprocess.TimeoutExpired:
            result = subprocess.CompletedProcess(command,124,b"",b"")
        audit = [json.loads(line) for line in audit_file.read_text().splitlines()] if audit_file.exists() else []
        responses = [e for e in audit if e["event"] == "response"]
        requests = sum(e["event"] == "request" for e in audit)
        receipt = {"model":model,"seconds":round(time.monotonic()-start,2),"exit":result.returncode,
                   "requests":requests,"httpStatus":[e["status"] for e in responses]}
        if any(e["status"]==429 for e in responses):
            receipt["retryUntil"] = max(retry_until(e) for e in responses if e["status"]==429)
            receipt["failure"] = "provider rate limit"
            return None, receipt
        if result.returncode==124:
            receipt["failure"]="runtime limit reached"
            return None, receipt
        if requests != 1 or not responses or not all(200<=e["status"]<300 for e in responses) or result.returncode:
            receipt["failure"] = "isolated trial request did not complete"
            if not audit:
                receipt["failure"] = "isolated OpenCode request guard did not initialize"
            # Only fixed diagnostic categories leave the private scratch directory.
            for marker in ("Model unavailable","Unknown agent","ConfigInvalid","Session error","PermissionDenied",
                           "No messages","Permission denied","Invalid configuration","Cannot find package"):
                if marker.lower().encode() in (result.stdout+result.stderr).lower():
                    receipt["diagnostic"] = marker
                    break
            return None, receipt
        forms = []
        for line in result.stdout.splitlines():
            try:
                forms.append(json.loads(line))
            except ValueError:
                continue
        text = "".join(x.get("part",{}).get("text","") for x in forms if x.get("type")=="text")
        tokens = [x["part"]["tokens"] for x in forms if isinstance(x.get("part",{}).get("tokens"),dict)]
        if tokens:
            receipt["tokens"] = tokens[-1]
        receipt["eventTypes"] = sorted({x.get("type","") for x in forms})
        if any(x.get("type") in ("tool_use","tool_call","error") for x in forms) or not text:
            receipt["failure"] = "unexpected tool/error event or empty response"
            return None, receipt
        return text, receipt


@contextmanager
def exclusive():
    LOCAL.mkdir(exist_ok=True)
    if LOCAL.resolve()!=LOCAL:
        raise Blocked("Worker state directory has been redirected")
    with (LOCAL/"queue.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            try:
                lock.seek(0)
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as error:
                raise Blocked("Another local worker is running") from error
        else:
            import fcntl
            try:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as error:
                raise Blocked("Another local worker is running") from error
        yield


def task_state(task):
    path = LOCAL/"reports"/(task["id"]+".json")
    return path, read(path) if path.exists() else {"id":task["id"],"state":task["state"],"runs":[]}


def git(*args,cwd=None):
    result = subprocess.run(
        ["git","-c","core.hooksPath="+str(LOCAL/"no-hooks"),*args],
        cwd=ROOT if cwd is None else cwd,capture_output=True,timeout=60,
        env={**os.environ,"GIT_TERMINAL_PROMPT":"0"},
    )
    if result.returncode:
        raise Blocked("Git could not safely perform: "+args[0])
    return result.stdout.decode("utf-8").strip()


def worktree(task):
    path = LOCAL/"worktrees"/task["id"]
    if not path.resolve().is_relative_to(LOCAL.resolve()) or path.is_symlink() or path.is_junction():
        raise Blocked("Worktree path escaped the worker state directory")
    owner = "local" if task["worker"] == "local" else "nemotron-"+task["worker"]
    branch = f"worker/{owner}/{task['id']}"
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        git("worktree","add","-b",branch,str(path),task["revision"])
    if (git("rev-parse","HEAD",cwd=path) != task["revision"] or
        git("branch","--show-current",cwd=path) != branch or
        Path(git("rev-parse","--show-toplevel",cwd=path)).resolve()!=path.resolve()):
        raise Blocked("Worker worktree or starting revision has changed")
    return path,branch


def verify_units(source,candidate):
    if len(candidate)>8192:
        raise Blocked("Candidate exceeded the fixture byte budget")
    obj = json.loads(candidate)
    rows = [{"id":case["id"],"facilityMWh":str(Fraction(case["kw"])*Fraction(case["pue"])*
                                              Fraction(case["hours"])/1000)} for case in source["cases"]]
    if obj != {"rows":rows}:
        raise Blocked("The deterministic exact-units test failed")
    return obj


def safe_target(work, relative):
    if not SAFE_PATH.fullmatch(relative):
        raise Blocked("Candidate file lies outside the data and proposal namespaces")
    target=work.joinpath(*PurePosixPath(relative).parts)
    if target.resolve() != work.resolve().joinpath(*PurePosixPath(relative).parts):
        raise Blocked("Candidate resolves through an alias or symbolic link")
    return target


def run_baseline(task):
    folder, _ = worktree(task)
    if git("status","--porcelain","--untracked-files=all",cwd=folder):
        raise Blocked("Deterministic worktree has local modifications")
    tests = []
    for command in BASELINE:
        result = subprocess.run(command,cwd=folder,capture_output=True,timeout=task["timeoutSeconds"])
        tests.append({"command":" ".join(command),"exit":result.returncode,
                      "summary":result.stdout.decode("utf-8",errors="replace")[-250:].strip()})
        if result.returncode:
            break
    return tests


def approved(relative):
    candidate = (ROOT/relative)
    if candidate.resolve()!=candidate or not candidate.resolve().is_relative_to(ROOT):
        raise Blocked("Approval or input path is outside the checkout")
    committed = subprocess.run(
        ["git","show","HEAD:"+relative],cwd=ROOT,capture_output=True,timeout=6,check=True,
    ).stdout
    current = candidate.read_bytes().replace(b"\r\n",b"\n")
    if current!=committed.replace(b"\r\n",b"\n"):
        raise Blocked("The approval package has an uncommitted change")
    return current


def units_source(task):
    if task.get("input")!="research/specifications/iii-c-units-input.json":
        raise Blocked("No authorization to send this input")
    source=json.loads(approved(task["input"]))
    if set(source)!={"cases"} or len(source["cases"])!=3 or any(
        set(case)!={"id","kw","pue","hours"} or
        not re.fullmatch(r"[a-z0-9_]{1,30}",case["id"]) or any(
            not re.fullmatch(r"[0-9]{1,7}(?:/[1-9][0-9]{0,6})?",case[key])
            for key in ("kw","pue","hours"))
        for case in source["cases"]
    ):
        raise Blocked("Input does not match the approved synthetic units schema")
    return source


def execute(task, tasks, resume=False):
    path, state = task_state(task)
    board_digest = digest(approved("research/task-board/queue.json"))
    if state.get("approvalSHA256",board_digest)!=board_digest:
        raise Blocked("The approved task board changed after execution began")
    if any(x not in task or not isinstance(task[x],int) for x in ("maxRuns","timeoutSeconds")) and task["state"]=="ready for worker":
        raise Blocked("Ready tasks require numeric execution limits")
    owner_fields = {k:task[k] for k in ("id","revision","purpose","specification","worker","class")}
    if task["state"]!="ready for worker" or task["class"] in ("A","G"):
        raise Blocked("Task has no executable approval")
    if any(task_state(tasks[x])[1]["state"] not in ("approved","completed") for x in task["depends"]):
        raise Blocked("Task dependencies are incomplete")
    if task["worker"]!="local":
        check_provider_cooldown()
        smoke=LOCAL/"reports"/f"smoke-{task['worker']}.json"
        if not smoke.exists() or not any(r.get("passed") is True for r in read(smoke)):
            raise Blocked("This model needs a passing synthetic smoke check")
    current = state["state"]
    if current!="ready for worker" and not (resume and current in ("blocked","in progress","automated checks pending")):
        raise Blocked("Task is already running, checked, or needs explicit resume")
    if not (1<=task["maxRuns"]<=2 and 1<=task["timeoutSeconds"]<=90):
        raise Blocked("Task is outside the execution budget")
    if (state["runs"] and state["runs"][-1].get("retryUntil",0)>time.time()):
        raise Blocked("Provider cooldown is still in effect")
    if git("rev-parse",task["revision"]+"^{commit}") != task["revision"]:
        raise Blocked("Starting commit is not pinned")
    state.update(owner_fields)
    state.update({"approvalSHA256":board_digest,"approvalRevision":git("rev-parse","HEAD"),"state":"in progress"})
    state.pop("blocker",None)
    put(path,state)
    try:
        if task["worker"]=="local":
            if len(state["runs"])>=task["maxRuns"]:
                raise Blocked("Deterministic task run budget exhausted")
            state["runs"].append({"kind":"deterministic","requests":0,"stage":"started"})
            put(path,state)
            tests = run_baseline(task)
            state["runs"][-1]={"kind":"deterministic","requests":0,"tests":tests}
            state["state"]="completed" if len(tests)==len(BASELINE) and all(x["exit"]==0 for x in tests) else "blocked"
        else:
            if task.get("external")!="synthetic" or task["worker"] not in MODELS or task["check"]!="units":
                raise Blocked("This trial runner only approves the exact synthetic data fixture")
            if len(state["runs"])>=task["maxRuns"]:
                raise Blocked("Per-task run budget exhausted")
            work, branch = worktree(task)
            target = safe_target(work,task["allowed"])
            actual=git("status","--porcelain","--untracked-files=all",cwd=work).splitlines()
            if actual and actual!=["?? "+task["allowed"]]:
                raise Blocked("Unrelated worktree modifications detected")
            source=units_source(task)
            if target.exists():
                if not resume:
                    raise Blocked("A candidate already exists")
                verify_units(source,target.read_text(encoding="utf-8"))
            else:
                state["runs"].append({"kind":"assistant-development","stage":"started","requests":"pending"})
                put(path,state)
                response, report = hosted(task["worker"],task["prompt"]+"\n"+json.dumps(source),task["timeoutSeconds"])
                state["runs"][-1] = {"kind":"assistant-development",**report}
                put(path,state)
                if response is None:
                    raise Blocked(report["failure"])
                candidate=verify_units(source,response)
                state["state"]="automated checks pending"
                put(path,state)
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open("x",encoding="utf-8",newline="\n") as handle:
                    json.dump(candidate,handle,indent=2)
                    handle.write("\n")
                verify_units(source,target.read_text(encoding="utf-8"))
                if git("status","--porcelain","--untracked-files=all",cwd=work).splitlines()!=["?? "+task["allowed"]]:
                    raise Blocked("Candidate modified unrelated worktree paths")
            state.update({
                "state":"awaiting scientific review","finalRevision":git("rev-parse","HEAD",cwd=work),
                "branch":branch,"changedFiles":[task["allowed"]],"candidateSHA256":digest(target.read_bytes()),
                "checks":["exact unit conversion, input IDs and order","candidate-only worktree scope"],
                "scientificIssues":[],"handoff":task["handoff"],
            })
    except (Blocked,ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as error:
        state["state"]="blocked"
        state["blocker"]=str(error) if isinstance(error,Blocked) else type(error).__name__
    put(path,state)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("list","show","validate","smoke","next","queue","run","resume","verify","review"))
    parser.add_argument("name",nargs="?")
    args=parser.parse_args()
    rows=read(BOARD)["tasks"]
    tasks={row["id"]:row for row in rows}
    if len(rows)!=len(tasks) or any(dep not in tasks for t in rows for dep in t["depends"]):
        raise Blocked("Duplicate task ID or unknown dependency")
    if any(not ID.fullmatch(task) for task in tasks):
        raise Blocked("Invalid task identifier")
    action=args.action
    if action=="list":
        until=provider_cooldown()
        value=[{"id":t["id"],"worker":t["worker"],"class":t["class"],
                "state":task_state(t)[1]["state"],
                **({"providerCooldownUTC":datetime.fromtimestamp(until,UTC).isoformat(timespec="seconds")}
                   if t["worker"] in MODELS and until>time.time() else {})}
               for t in tasks.values()]
    elif action=="validate":
        installed()
        rows=catalogue()
        value=[{"role":role,"id":free_record(role,rows)["id"],"inputPrice":0,"outputPrice":0} for role in MODELS]
    elif action=="smoke":
        if args.name not in MODELS:
            raise Blocked("Choose lightning or super")
        with exclusive():
            check_provider_cooldown()
            path=LOCAL/"reports"/f"smoke-{args.name}.json"
            history=read(path) if path.exists() else []
            if len(history)>=2:
                raise Blocked("This smoke has used its two-launch budget")
            if history and history[-1].get("retryUntil",0)>time.time():
                raise Blocked("Provider cooldown is still in effect")
            history.append({"kind":"assistant-development","started":datetime.now(UTC).isoformat()})
            put(path,history)
            try:
                response,value=hosted(args.name,SYNTHETIC_SMOKE,75)
            except Blocked as issue:
                response,value=None,{"requests":0,"failure":str(issue)}
            value["kind"]="assistant-development"
            try:
                value["passed"]=json.loads(response)=={"product":42,"code":"public-fixture"}
            except (ValueError,TypeError):
                value["passed"]=False
            history[-1]=value
            put(path,history)
    elif action=="queue":
        with exclusive():
            value=[]
            for t in tasks.values():
                if len(value)>=2:
                    break
                if task_state(t)[1]["state"]!="ready for worker" or any(
                    task_state(tasks[x])[1]["state"] not in ("approved","completed") for x in t["depends"]
                ):
                    continue
                if t["worker"]!="local":
                    probe=LOCAL/"reports"/f"smoke-{t['worker']}.json"
                    if provider_cooldown()>time.time() or not probe.exists() or not any(
                        r.get("passed") is True for r in read(probe)
                    ):
                        continue
                result=execute(t,tasks)
                value.append({"id":t["id"],"state":result["state"]})
                if result["state"]=="blocked":
                    print(json.dumps(value,indent=2))
                    return 1
    else:
        task=tasks.get(args.name) if args.name else None
        if action=="next":
            task=next((t for t in tasks.values() if task_state(t)[1]["state"]=="ready for worker"
                       and all(task_state(tasks[x])[1]["state"] in ("approved","completed") for x in t["depends"])),None)
        if task is None:
            raise Blocked("No matching approved task")
        if action=="show":
            value=task
        elif action=="review":
            value=task_state(task)[1]
        elif action=="verify":
            with exclusive():
                approved("research/task-board/queue.json")
                if task["state"]!="ready for worker":
                    raise Blocked("Task has no executable checks approved")
                if task["worker"]=="local":
                    tests=run_baseline(task)
                    value={"passed":len(tests)==len(BASELINE) and all(x["exit"]==0 for x in tests),"tests":tests}
                else:
                    work,_=worktree(task)
                    target=safe_target(work,task["allowed"])
                    value={"passed":bool(verify_units(units_source(task),target.read_text(encoding="utf-8")))}
        else:
            with exclusive():
                value=execute(task,tasks,resume=action=="resume")
    print(json.dumps(value,indent=2))
    if isinstance(value,dict) and (value.get("state")=="blocked" or value.get("passed") is False):
        return 1
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (Blocked,ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as issue:
        print(f"Blocked: {issue if isinstance(issue,Blocked) else type(issue).__name__}",file=sys.stderr)
        sys.exit(1)
