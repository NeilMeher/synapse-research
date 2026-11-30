"""Bounded, patch-only worker runner for the SYNAPSE repository."""
import argparse
import ast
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

from provider_routes import (
    Blocked, KEY, ROUTES, ProviderError, TransportError, account, completion, mistral_profile, preflight,
    stream_options, super_proposal_options,
)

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
TOKEN_BUDGET = {"smoke":1024,"units":4096,"proposal":8192,"proposal-direct":2048,"proposal-explicit-none":1024}
ROLLING_LIMITS = {"openrouter": (12,4), "nvidia": (30,5)}  # (24-hour, minute), local checkout limits.
KIMI_RETEST_TIMEOUT = 85
BASELINE = (
    ("node", "research/infrastructure-capacity/run.mjs", "verify"),
    ("python", "-B", "research/infrastructure-capacity/reference.py"),
    ("node", "scripts/programme-evidence.mjs", "verify"),
)
SAFE_PATH = re.compile(r"(?:tests/fixtures|research/worker-proposals)/[a-z0-9-]+\.(?:json|md|py|mjs)")
ID = re.compile(r"[a-z0-9][a-z0-9-]{2,63}")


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


def isolated_env(home, model, prompt_file, audit_file, output_limit):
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
        "SYNAPSE_WORKER_AUDIT":str(audit_file), "SYNAPSE_WORKER_MAX_TOKENS":str(output_limit),
        "OPENCODE_DISABLE_TELEMETRY":"1",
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


def provider_history(provider):
    for path in (LOCAL/"reports").glob("*.json"):
        obj = read(path)
        if path.name.startswith("smoke-"):
            runs = obj
        else:
            runs = obj.get("runs",[])
        for attempt in runs:
            if attempt.get("provider", "opencode") == provider:
                yield attempt


def provider_cooldown(provider="opencode"):
    return max((r.get("retryUntil",0) for r in provider_history(provider)),default=0)


def check_provider_cooldown(provider="opencode"):
    if any(row.get("costViolation") is True for row in provider_history(provider)):
        raise Blocked(f"{provider} returned a charge that needs owner review")
    until=provider_cooldown(provider)
    if until>time.time():
        stamp=datetime.fromtimestamp(until,UTC).isoformat(timespec="seconds")
        raise Blocked(f"{provider} provider cooldown until {stamp}")


def model_id(provider, role):
    if role is None:
        return None
    if provider=="opencode":
        return MODELS.get(role)
    return ROUTES.get(provider,{}).get(role,(None,))[0]


def model_alias(provider, selection):
    if selection is None:
        return None
    for alias in (MODELS if provider=="opencode" else ROUTES[provider]):
        if selection in (alias,model_id(provider,alias)):
            return alias
    raise Blocked("Model is outside this provider's allowlist")


def model_family(provider, alias):
    model=model_id(provider,alias)
    return ("nvidia" if provider=="opencode" else model.split("/",1)[0]) if model else None


def select_model(task, provider, override=None, *, ready_tasks=None):
    allowed=task.get("models",[task["worker"]])
    if override is not None:
        allowed=[override] if override in allowed else []
    if ready_tasks is None:
        return next((alias for alias in allowed if model_id(provider,alias)),None)
    counterpart=task.get("counterpart")
    families=set()
    if counterpart:
        _,other=task_state(ready_tasks[counterpart])
        families={run.get("modelFamily") or model_family(run.get("provider","opencode"),run.get("modelRole"))
                  for run in other["runs"] if run.get("candidateChecked") is True}
    return next((alias for alias in allowed if model_id(provider,alias) and has_smoke(alias,provider)
                 and model_family(provider,alias) not in families),None)


def launch_allowed(provider, role, trial_only):
    if not model_id(provider,role):
        raise Blocked("No allowlisted model for this provider and role")
    check_provider_cooldown(provider)
    if provider in KEY and not os.environ.get(KEY[provider],"").strip():
        raise Blocked(f"{KEY[provider]} is missing")
    if provider=="nvidia" and not trial_only:
        raise Blocked("Direct NVIDIA requires trial-only confirmation for this invocation")
    if provider=="opencode":
        return
    now=time.time()
    starts=[]
    for receipt in provider_history(provider):
        if "startedEpoch" not in receipt:
            continue
        requests=receipt.get("requests")
        if (provider=="nvidia" and receipt.get("stage") in ("catalogue","account")
            and type(requests) is int and requests==0):
            continue
        starts.append(receipt.get("finishedEpoch",receipt["startedEpoch"]+receipt.get("seconds",0)))
    daily_limit, minute_limit = ROLLING_LIMITS[provider]
    if sum(s>now-86400 for s in starts)>=daily_limit:
        raise Blocked("Local provider limit reached for the rolling 24-hour period")
    if sum(s>now-60 for s in starts)>=minute_limit:
        raise Blocked("Local provider limit reached for the rolling minute")


def output_budget(provider, kind, role=None):
    limit=TOKEN_BUDGET[kind]
    profile=mistral_profile(provider,model_id(provider,role),kind)
    if profile:
        return min(limit,profile[1])
    return limit if provider=="openrouter" else min(limit,2048)


def request_profile(provider, role, prompt, output_limit, timeout, *, task_kind="smoke"):
    model=model_id(provider,role)
    fields=[provider,model,digest(prompt.encode("utf-8")),output_limit,timeout]
    options=stream_options(provider,model)
    transport={}
    if options:
        from kimi_stream import HEADER_LIMIT, OVERALL_MARGIN, READ_TIMEOUT
        transport={"responseMode":"sse","connectTimeoutSeconds":min(10,timeout),
                   "headerTimeoutSeconds":timeout if task_kind=="kimi-retest" else min(HEADER_LIMIT,timeout),
                   "readTimeoutSeconds":READ_TIMEOUT,
                   "overallTimeoutSeconds":timeout+OVERALL_MARGIN}
        fields.extend((options,transport))
    super_options=super_proposal_options(provider,model,task_kind)
    if super_options:
        fields.append(super_options)
        transport["reasoningEnabled"]=False
    mistral=mistral_profile(provider,model,task_kind)
    if mistral:
        transport={"responseMode":"json","messageFormat":"text-parts","reasoningEffort":mistral[0],
                   "connectTimeoutSeconds":min(10,timeout),
                   "headerTimeoutSeconds":timeout,"readTimeoutSeconds":timeout}
        if task_kind=="proposal-explicit-none":
            transport["reasoningFieldExplicit"]=True
        fields.append(transport)
    return {"requestProfileSHA256":digest(json.dumps(fields).encode("utf-8")),
            "outputTokenLimit":output_limit,"requestTimeoutSeconds":timeout,**transport}


def check_retry(history, provider, model, profile):
    for attempt in history:
        if attempt.get("requests")==0:
            continue
        old=attempt.get("requestProfileSHA256")
        same_legacy=(old is None and profile.get("responseMode")!="sse" and
                     attempt.get("provider","opencode")==provider and
                     attempt.get("model")==model and profile["outputTokenLimit"]==2048 and
                     profile["requestTimeoutSeconds"]==75)
        if old==profile["requestProfileSHA256"] or same_legacy:
            raise Blocked("This request profile already failed; retry requires a changed profile")


def hosted(role,prompt,timeout,provider="opencode",trial_only=False,output_limit=1024,*,task_kind="smoke"):
    if provider=="opencode":
        return opencode_hosted(role,prompt,timeout,output_limit)
    model=model_id(provider,role)
    receipt={"provider":provider,"model":model,"requests":0,"reportedCost":None,
             "httpStatus":[],"rateLimits":{},"requestedModel":model,"returnedModel":None,
             "finishReason":None,"nativeFinishReason":None,"reasoningTokens":None,
             "outputTokenLimit":output_limit,"timeoutCategory":None,"validationFailure":None}
    started=time.monotonic()
    stage="catalogue"
    try:
        check_provider_cooldown(provider)
        route=preflight(provider,role)[role]
        receipt.update({"upstream":route["upstream"],"endpoint":route.get("endpoint")})
        if provider=="openrouter":
            ceiling=route["maxCompletionTokens"]
            if type(ceiling) is not int or ceiling<output_limit or not route["supportsMaxTokens"]:
                raise Blocked("Live endpoint does not verify the approved completion budget")
        stage="account"
        key,entitlement=account(provider,model,trial_only)
        receipt["entitlement"]=entitlement
        stage="completion"
        receipt["requests"]=1
        response,details=completion(provider,route,key,prompt,timeout,output_limit,task_kind=task_kind)
        return response,{**receipt,**details,"seconds":round(time.monotonic()-started,2)}
    except (Blocked,KeyError,TypeError,ValueError,AttributeError) as error:
        receipt["stage"]=stage
        receipt["failure"]=str(error) if isinstance(error,Blocked) else "Unrecognized provider response"
        receipt["seconds"]=round(time.monotonic()-started,2)
        if isinstance(error,ProviderError):
            receipt["httpStatus"]=[error.status]
            receipt["rateLimits"]=error.limits
            if error.status in (402,429) or error.retry_after:
                wait=error.retry_after or ("86400" if error.status==402 else "")
                receipt["retryUntil"]=retry_until({"retryAfter":wait})
        if isinstance(error,TransportError):
            receipt["httpStatus"]=[error.status] if error.status is not None else []
            receipt["rateLimits"]=error.limits
            if error.category.endswith("-timeout"):
                receipt["timeoutCategory"]=error.category
            else:
                receipt["validationFailure"]=error.category
        return None,receipt


def opencode_hosted(role,prompt,timeout,output_limit):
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
        env = isolated_env(home,model,prompt_file,audit_file,output_limit)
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
                   "requests":requests,"httpStatus":[e["status"] for e in responses],"reportedCost":None,
                   "requestedModel":model,"returnedModel":None,"finishReason":None,"reasoningTokens":None,
                   "outputTokenLimit":output_limit,"timeoutCategory":None,"validationFailure":None}
        if any(e["status"]==429 for e in responses):
            receipt["retryUntil"] = max(retry_until(e) for e in responses if e["status"]==429)
            receipt["failure"] = "provider rate limit"
            return None, receipt
        if result.returncode==124:
            receipt["failure"]="runtime limit reached"
            receipt["timeoutCategory"]="opencode-process-timeout"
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
    exists=path.exists()
    state=read(path) if exists else {"id":task["id"],"state":task["state"],"runs":[]}
    if task["state"]=="completed" and task.get("localEvidence"):
        if exists and state["state"]!="completed":
            state["previousWorkerState"]=state["state"]
            if "blocker" in state:
                state["previousWorkerBlocker"]=state.pop("blocker")
        state.update({"state":"completed","completionMethod":task.get("completionMethod","verified local work"),
                      "localEvidence":task["localEvidence"]})
    return path,state


def local_process_env():
    return {name:value for name,value in os.environ.items() if name.upper() not in KEY.values()}


def git(*args,cwd=None):
    result = subprocess.run(
        ["git","-c","core.hooksPath="+str(LOCAL/"no-hooks"),*args],
        cwd=ROOT if cwd is None else cwd,capture_output=True,timeout=60,
        env={**local_process_env(),"GIT_TERMINAL_PROMPT":"0"},
    )
    if result.returncode:
        raise Blocked("Git could not safely perform: "+args[0])
    return result.stdout.decode("utf-8").strip()


def worktree(task):
    path = LOCAL/"worktrees"/task["id"]
    if not path.resolve().is_relative_to(LOCAL.resolve()) or path.is_symlink() or path.is_junction():
        raise Blocked("Worktree path escaped the worker state directory")
    owner = task.get("assignment") or ("local" if task["worker"]=="local" else "nemotron-"+task["worker"])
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
    try:
        obj=json.loads(candidate)
    except ValueError:
        raise Blocked("Units reply is not valid JSON") from None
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
        result = subprocess.run(command,cwd=folder,capture_output=True,env=local_process_env(),
                                timeout=task["timeoutSeconds"])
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
        ["git","show","HEAD:"+relative],cwd=ROOT,capture_output=True,env=local_process_env(),timeout=6,check=True,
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


def proposal(candidate):
    if len(candidate.encode("utf-8"))>8192:
        raise Blocked("Proposal exceeded the byte budget")
    try:
        tree=ast.parse(candidate)
    except SyntaxError as error:
        raise Blocked("Proposal is not valid Python source") from error
    entries=[node for node in tree.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))
             and node.name=="solve"]
    if len(entries)!=1 or not isinstance(entries[0],ast.FunctionDef) or entries[0].decorator_list:
        raise Blocked("Proposal must have one undecorated top-level solve function")
    args=entries[0].args
    positional=args.posonlyargs+args.args
    if (len(positional)!=1 or positional[0].arg!="data" or args.defaults or args.kwonlyargs
        or args.vararg or args.kwarg):
        raise Blocked("The solve function must take only the required data input")
    return candidate.rstrip()+"\n"


def candidate_contract(task):
    if task.get("external")!="synthetic":
        raise Blocked("No approval to send external input")
    if task["check"]=="units":
        source=units_source(task)
        def check_units(candidate):
            return json.dumps(verify_units(source,candidate),indent=2)+"\n"
        return task["prompt"]+"\n"+json.dumps(source),check_units,["exact unit conversion, input IDs and order"]
    specs={
        "iii-c-investment-engine":"research/specifications/iii-c-investment-worker-contract.md",
        "iii-c-investment-reference":"research/specifications/iii-c-investment-worker-contract.md",
        "iii-c-cap-kernel":"research/iii-c-integrated/capacity-worker-contract.md",
        "iii-c-domestic-ledger":"research/iii-c-integrated/domestic-worker-contract.md",
        "iii-c-evsi-kernel":"research/iii-c-information/worker-contract.md",
        "iii-c-temporal-cuts":"research/iii-c-temporal/worker-contract.md",
        "iii-b2-symmetric-call":"research/iii-b2-strategic-call/worker-contract.md",
        "iii-b2-cap-cash":"research/iii-b2-hard-collateral/worker-contract.md",
        "iii-b2-rights-settlement":"research/iii-b2-transferable-rights/worker-contract.md",
        "iii-b2-rights-settlement-reference":"research/iii-b2-transferable-rights/worker-contract.md",
        "iii-b2-dealer-quote-cash":"research/iii-b2-dealer-quote/worker-contract.md",
        "iii-b2-adoption-equilibria":"research/iii-b2-technology-adoption/worker-contract.md",
        "iii-b2-quote-posterior":"research/iii-b2-price-inference/worker-contract.md",
        "iii-b2-wealth-settlement":"research/iii-b2-endogenous-wealth/worker-contract.md",
        "iii-e-audit-loss":"research/iii-e-cognition/worker-contract.md",
        "iii-f-sentinel-odds":"research/iii-f-adaptive/worker-contract.md",
        "iii-g-witness-product":"research/iii-g-information/worker-contract.md",
    }
    path=specs.get(task["id"])
    if (task["check"]!="proposal" or path is None or task["specification"]!=path
        or task["allowed"]!=f"research/worker-proposals/{task['id']}.py"):
        raise Blocked("No authorization to send this specification or stage that proposal")
    source=approved(path)
    if len(source)>5600:
        raise Blocked("Approved worker contract exceeded the prompt byte budget")
    return task["prompt"]+"\n"+source.decode("utf-8"),proposal,["Python syntax and solve(data) signature only"]


def accept_pilot(task):
    if task["id"]!="iii-c-units-pilot":
        raise Blocked("Independently review the scientific proposals outside the runner")
    path,state=task_state(task)
    approval=digest(approved("research/task-board/queue.json"))
    if state["state"]!="awaiting scientific review" or state.get("approvalSHA256")!=approval:
        raise Blocked("No matching pilot candidate is awaiting review")
    if not any(run.get("candidateChecked") is True and run.get("requests")==1
               and run.get("model")==model_id(run.get("provider","opencode"),"lightning") for run in state["runs"]):
        raise Blocked("Pilot candidate has no verified hosted receipt")
    work,_=worktree(task)
    target=safe_target(work,task["allowed"])
    if (git("status","--porcelain","--untracked-files=all",cwd=work).splitlines()!=["?? "+task["allowed"]]
        or digest(target.read_bytes())!=state["candidateSHA256"]):
        raise Blocked("Pilot candidate or worktree changed after validation")
    _,check,_=candidate_contract(task)
    check(target.read_text(encoding="utf-8"))
    state.update({"state":"approved","reviewRecordedUTC":datetime.now(UTC).isoformat(timespec="seconds")})
    put(path,state)
    return state


def execute(task, tasks, resume=False, provider="opencode", trial_only=False, override=None):
    path, state = task_state(task)
    if task["state"]!="ready for worker" or task["class"] in ("A","G"):
        raise Blocked("Task has no executable approval")
    board_digest = digest(approved("research/task-board/queue.json"))
    if state.get("approvalSHA256",board_digest)!=board_digest:
        raise Blocked("The approved task board changed after execution began")
    if any(x not in task or not isinstance(task[x],int) for x in ("maxRuns","timeoutSeconds")) and task["state"]=="ready for worker":
        raise Blocked("Ready tasks require numeric execution limits")
    owner_fields = {k:task[k] for k in ("id","revision","purpose","specification","worker","class")}
    if any(task_state(tasks[x])[1]["state"] not in ("approved","completed") for x in task["depends"]):
        raise Blocked("Task dependencies are incomplete")
    current = state["state"]
    if current!="ready for worker" and not (resume and current in ("blocked","in progress","automated checks pending")):
        raise Blocked("Task is already running, checked, or needs explicit resume")
    if not (1<=task["maxRuns"]<=2 and 1<=task["timeoutSeconds"]<=90):
        raise Blocked("Task is outside the execution budget")
    if git("rev-parse",task["revision"]+"^{commit}") != task["revision"]:
        raise Blocked("Starting commit is not pinned")
    model_role=None
    if task["worker"]!="local":
        model_role=select_model(task,provider,override)
        if model_role is None:
            raise Blocked("This task has no matching allowlisted model on the selected provider")
    if model_role is not None:
        existing=LOCAL/"worktrees"/task["id"]
        preserved=resume and safe_target(existing,task["allowed"]).is_file()
        if not preserved:
            launch_allowed(provider,model_role,trial_only)
            model_role=select_model(task,provider,override,ready_tasks=tasks)
            if model_role is None:
                raise Blocked("No approved model with a passing smoke and a distinct counterpart family")
    if model_role is not None:
        prompt,check,checks=candidate_contract(task)
        task_kind=task["check"]
        if (provider=="nvidia" and model_role=="mistral"
            and task["id"] in ("iii-b2-rights-settlement","iii-e-audit-loss","iii-f-sentinel-odds")):
            task_kind="proposal-direct"
        if provider=="nvidia" and model_role=="mistral" and task["id"]=="iii-g-witness-product":
            task_kind="proposal-explicit-none"
        output_limit=output_budget(provider,task_kind,model_role)
        requested=task.get("outputTokens",output_limit)
        minimum = 256 if task_kind=="proposal-direct" else 1024
        if type(requested) is not int or not minimum<=requested<=8192:
            raise Blocked("Invalid output budget in the approved task board")
        output_limit=min(output_limit,requested)
        timeout=min(task["timeoutSeconds"],60) if task["check"]=="units" else task["timeoutSeconds"]
        profile=request_profile(provider,model_role,prompt,output_limit,timeout,task_kind=task_kind)
        if not preserved:
            if len(state["runs"])>=task["maxRuns"]:
                raise Blocked("Per-task run budget exhausted")
            if resume:
                check_retry(state["runs"],provider,model_id(provider,model_role),profile)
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
            work, branch = worktree(task)
            target = safe_target(work,task["allowed"])
            actual=git("status","--porcelain","--untracked-files=all",cwd=work).splitlines()
            if actual and actual!=["?? "+task["allowed"]]:
                raise Blocked("Unrelated worktree modifications detected")
            if target.exists():
                if not resume:
                    raise Blocked("A candidate already exists")
                check(target.read_text(encoding="utf-8"))
            else:
                started={"kind":"assistant-development","provider":provider,"model":model_id(provider,model_role),
                         "modelRole":model_role,"modelFamily":model_family(provider,model_role),**profile,
                         "stage":"started","requests":"pending","startedEpoch":time.time()}
                state["runs"].append(started)
                put(path,state)
                response,report=hosted(model_role,prompt,timeout,provider,trial_only,output_limit,
                                       task_kind=task_kind)
                state["runs"][-1]={**started,"stage":"returned","finishedEpoch":time.time(),**report}
                put(path,state)
                if response is None:
                    raise Blocked(report["failure"])
                try:
                    candidate=check(response)
                except Blocked as issue:
                    state["runs"][-1]["validationFailure"]=str(issue)
                    raise
                state["runs"][-1]["candidateChecked"]=True
                state["state"]="automated checks pending"
                put(path,state)
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open("x",encoding="utf-8",newline="\n") as handle:
                    handle.write(candidate)
                check(target.read_text(encoding="utf-8"))
                if git("status","--porcelain","--untracked-files=all",cwd=work).splitlines()!=["?? "+task["allowed"]]:
                    raise Blocked("Candidate modified unrelated worktree paths")
            state.update({
                "state":"awaiting scientific review","finalRevision":git("rev-parse","HEAD",cwd=work),
                "branch":branch,"changedFiles":[task["allowed"]],"candidateSHA256":digest(target.read_bytes()),
                "checks":[*checks,"candidate-only worktree scope"],
                "scientificIssues":[],"handoff":task["handoff"],
            })
    except (Blocked,ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as error:
        state["state"]="blocked"
        state["blocker"]=str(error) if isinstance(error,Blocked) else type(error).__name__
    put(path,state)
    return state


def smoke_path(provider, role):
    suffix=role if provider=="opencode" else f"{provider}-{role}"
    return LOCAL/"reports"/f"smoke-{suffix}.json"


def has_smoke(role,provider="opencode"):
    path=smoke_path(provider,role)
    return path.exists() and any(
        run.get("passed") is True and run.get("provider","opencode")==provider
        and run.get("model")==model_id(provider,role) and run.get("requests")==1
        for run in read(path)
    )


def is_runnable(task,tasks,provider="opencode",trial_only=False,override=None):
    if task_state(task)[1]["state"]!="ready for worker" or any(
        task_state(tasks[x])[1]["state"] not in ("approved","completed") for x in task["depends"]
    ):
        return False
    if task["worker"]=="local":
        return override is None
    role=select_model(task,provider,override,ready_tasks=tasks)
    try:
        launch_allowed(provider,role,trial_only)
    except Blocked:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("list","show","validate","smoke","next","queue","run","resume","verify","review","accept-pilot"))
    parser.add_argument("name",nargs="?")
    parser.add_argument("--provider",choices=("opencode","openrouter","nvidia"),default="opencode")
    parser.add_argument("--model","--model-role",dest="model",help="allowlisted alias or exact API model ID")
    parser.add_argument("--nvidia-trial-only",action="store_true")
    parser.add_argument("--kimi-streaming-retest",action="store_true",
                        help="Use the one approved additional NVIDIA Kimi streaming smoke")
    args=parser.parse_args()
    provider=args.provider
    if args.kimi_streaming_retest and not (
        provider=="nvidia" and args.action=="smoke" and args.nvidia_trial_only
        and model_alias(provider,args.name)=="kimi"
    ):
        raise Blocked("The streaming retest applies only to the NVIDIA trial Kimi smoke")
    if args.nvidia_trial_only and (provider!="nvidia" or args.action not in ("smoke","run","resume","next","queue")):
        raise Blocked("Trial-only confirmation applies to an explicit NVIDIA command")
    if args.model and args.action not in ("run","resume","next","queue"):
        raise Blocked("Use a model override only for task execution or selection")
    override=model_alias(provider,args.model)
    rows=read(BOARD)["tasks"]
    tasks={row["id"]:row for row in rows}
    if len(rows)!=len(tasks) or any(dep not in tasks for t in rows for dep in t["depends"]):
        raise Blocked("Duplicate task ID or unknown dependency")
    if any(tasks.get(row["counterpart"],{}).get("counterpart")!=row["id"]
           for row in rows if "counterpart" in row):
        raise Blocked("Each counterpart declaration must be reciprocal")
    if any(not ID.fullmatch(task) for task in tasks):
        raise Blocked("Invalid task identifier")
    action=args.action
    if action=="list":
        until=provider_cooldown(provider)
        value=[{"id":t["id"],"worker":t["worker"],"class":t["class"],
                "state":task_state(t)[1]["state"],
                **({"completionMethod":t.get("completionMethod","verified local work")} if t.get("localEvidence") else {}),
                "pendingDependencies":[d for d in t["depends"]
                                       if task_state(tasks[d])[1]["state"] not in ("approved","completed")],
                **({"providerCooldownUTC":datetime.fromtimestamp(until,UTC).isoformat(timespec="seconds")}
                   if select_model(t,provider) and until>time.time() else {})}
               for t in tasks.values()]
    elif action=="validate":
        if provider=="opencode":
            installed()
            rows=catalogue()
            value=[{"role":role,"id":free_record(role,rows)["id"],"inputPrice":0,"outputPrice":0} for role in MODELS]
        else:
            value={"routes":preflight(provider,model_alias(provider,args.name)),
                   "credentialConfigured":bool(os.environ.get(KEY[provider],"").strip())}
    elif action=="smoke":
        role=model_alias(provider,args.name)
        if role is None:
            raise Blocked("Supply a model alias or exact API ID")
        with exclusive():
            launch_allowed(provider,role,args.nvidia_trial_only)
            path=smoke_path(provider,role)
            history=read(path) if path.exists() else []
            if has_smoke(role,provider):
                raise Blocked("This model already has a passing smoke receipt in this checkout")
            if args.kimi_streaming_retest:
                if (len(history)!=2 or any(run.get("requests")!=1 or run.get("passed") is not False
                                           for run in history)
                    or history[-1].get("timeoutCategory")!="response-header-timeout"):
                    raise Blocked("The single Kimi retest requires the two recorded failed smokes")
            elif len(history)>=2:
                raise Blocked("This smoke has used its two-launch budget")
            deadline=KIMI_RETEST_TIMEOUT if args.kimi_streaming_retest else 60
            output_limit=output_budget(provider,"smoke",role)
            task_kind="kimi-retest" if args.kimi_streaming_retest else "smoke"
            profile=request_profile(provider,role,SYNTHETIC_SMOKE,output_limit,deadline,task_kind=task_kind)
            check_retry(history,provider,model_id(provider,role),profile)
            started={"kind":"assistant-development","provider":provider,"model":model_id(provider,role),
                     "modelRole":role,"modelFamily":model_family(provider,role),**profile,
                     "startedEpoch":time.time(),"requests":"pending","stage":"started"}
            if args.kimi_streaming_retest:
                started["authorizedKimiStreamingRetest"]=True
            history.append(started)
            put(path,history)
            try:
                response,report=hosted(role,SYNTHETIC_SMOKE,deadline,provider,args.nvidia_trial_only,output_limit,
                                       task_kind=task_kind)
            except Blocked as issue:
                response,report=None,{"requests":0,"failure":str(issue)}
            value={**started,"stage":"returned","finishedEpoch":time.time(),**report}
            value["passed"]=False
            if response is not None:
                try:
                    parsed=json.loads(response)
                except ValueError:
                    value["validationFailure"]="invalid-smoke-json"
                else:
                    if parsed=={"product":42,"code":"public-fixture"} and value["requests"]==1:
                        value["passed"]=True
                        value["completion"]=parsed
                    else:
                        value["validationFailure"]="smoke-fixture-mismatch"
            if not value["passed"]:
                value.setdefault("failure","Synthetic completion did not match the expected JSON")
            history[-1]=value
            put(path,history)
    elif action=="queue":
        with exclusive():
            value=[]
            for t in tasks.values():
                if len(value)>=(1 if provider=="nvidia" else 2):
                    break
                if not is_runnable(t,tasks,provider,args.nvidia_trial_only,override):
                    continue
                result=execute(t,tasks,provider=provider,trial_only=args.nvidia_trial_only,override=override)
                value.append({"id":t["id"],"state":result["state"],"runs":result["runs"]})
                if result["state"]=="blocked":
                    print(json.dumps(value,indent=2))
                    return 1
    else:
        task=tasks.get(args.name) if args.name else None
        if action=="next":
            task=next((t for t in tasks.values() if is_runnable(t,tasks,provider,args.nvidia_trial_only,override)),None)
        if task is None:
            raise Blocked("No matching approved task")
        if action=="show":
            value=task
        elif action=="review":
            value=task_state(task)[1]
        elif action=="accept-pilot":
            with exclusive():
                value=accept_pilot(task)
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
                    _,check,checks=candidate_contract(task)
                    check(target.read_text(encoding="utf-8"))
                    value={"passed":True,"checks":checks}
        else:
            with exclusive():
                value=execute(task,tasks,resume=action=="resume",provider=provider,
                              trial_only=args.nvidia_trial_only,override=override)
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
