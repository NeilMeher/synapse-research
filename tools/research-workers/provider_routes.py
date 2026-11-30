"""Fixed text-only routes. No SDK retries, redirects, tools or model fallback."""
from decimal import Decimal, InvalidOperation
from http.client import HTTPException, HTTPSConnection
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

BASE = {"openrouter":"https://openrouter.ai/api/v1", "nvidia":"https://integrate.api.nvidia.com/v1"}
KEY = {"openrouter":"OPENROUTER_API_KEY", "nvidia":"NVIDIA_API_KEY"}
KIMI_MODEL = "moonshotai/kimi-k3.1-pro"
MISTRAL_MODEL = "mistralai/mistral-large-4-1t-a52b"
MISTRAL_PROFILES = {"smoke":("none",1024),"units":("none",2048),
                    "proposal":("high",4096),"proposal-direct":("none",2048),
                    "proposal-explicit-none":("none",1024)}
ROUTES = {
    "openrouter":{
        "ultra":("nvidia/nemotron-3-ultra-550b-a55b:free","nvidia"),
        "super":("nvidia/nemotron-3.5-super-vl:free","nvidia"),
        "lightning":("nvidia/nemotron-3.5-lightning:free","nvidia/nvfp4"),
    },
    "nvidia":{
        "kimi":(KIMI_MODEL,"nvidia"),
        "mistral":(MISTRAL_MODEL,"nvidia"),
        "glm":("z-ai/glm-5.3-flash","nvidia"),
        "minimax":("minimaxai/minimax-m3.1-flash","nvidia"),
        "step":("stepfun-ai/step-5-preview","nvidia"),
        "ultra":("nvidia/nemotron-3-ultra-550b-a55b","nvidia"),
        "super":("nvidia/nemotron-3.5-super-vl-120b-a12b","nvidia"),
        "lightning":("nvidia/nemotron-3.5-lightning-30b-a3b","nvidia"),
        "laguna":("poolside/laguna-xs-2.1","nvidia"),
    },
}
NVIDIA_BUILD_SLUG = {
    KIMI_MODEL: "moonshotai/kimi-k3_1-pro",
    "z-ai/glm-5.3-flash": "z-ai/glm-5-3-flash",
}


class Blocked(Exception):
    pass


class ProviderError(Blocked):
    def __init__(self, status, headers):
        super().__init__(f"Provider returned HTTP {status}")
        self.status = status
        self.retry_after = headers.get("Retry-After")
        self.limits = rate_limits(headers)


class TransportError(Blocked):
    def __init__(self, category, status=None, limits=None):
        super().__init__(f"Provider response failed ({category})")
        self.category = category
        self.status = status
        self.limits = limits or {}


class PhaseConnection(HTTPSConnection):
    def connect(self):
        response_timeout = self.timeout
        self.timeout = min(10, response_timeout)
        try:
            super().connect()
        except TimeoutError:
            raise TransportError("connection-timeout") from None
        self.sock.settimeout(response_timeout)

    def send(self, data):
        try:
            super().send(data)
        except TimeoutError:
            raise TransportError("request-write-timeout") from None

    def getresponse(self):
        try:
            return super().getresponse()
        except TimeoutError:
            raise TransportError("response-header-timeout") from None


class PhaseHandler(HTTPSHandler):
    def https_open(self, req):
        return self.do_open(PhaseConnection, req, context=self._context)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def rate_limits(headers):
    return {key:headers[key] for key in ("X-RateLimit-Limit","X-RateLimit-Remaining","X-RateLimit-Reset")
            if key in headers and headers[key].isascii() and headers[key].isdigit() and len(headers[key])<=20}


def request(url, *, key=None, payload=None, timeout=15, as_text=False):
    headers = {"Accept":"text/html" if as_text else "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    status, limits = None, {}
    try:
        with build_opener(PhaseHandler(),NoRedirect()).open(
            Request(url,data=body,headers=headers),timeout=timeout
        ) as result:
            status, limits = result.status, rate_limits(result.headers)
            byte_limit = 4_000_000 if payload is None else 131_072
            deadline = time.monotonic() + timeout
            raw = bytearray()
            while len(raw)<=byte_limit:
                if time.monotonic() >= deadline:
                    raise TransportError("response-body-timeout",status,limits)
                chunk = result.read1(min(65_536, byte_limit+1-len(raw)))
                if not chunk:
                    break
                raw.extend(chunk)
            if len(raw)>byte_limit:
                raise TransportError("response-too-large",status,limits)
            if result.length not in (0,None):
                raise TransportError("incomplete-http-response",status,limits)
            data=raw.decode("utf-8") if as_text else json.loads(raw)
            return data,status,limits
    except HTTPError as issue:
        raise ProviderError(issue.code,issue.headers) from None
    except TimeoutError:
        raise TransportError("response-body-timeout" if status is not None else "network-timeout",
                             status,limits) from None
    except URLError as issue:
        category="network-timeout" if isinstance(issue.reason,TimeoutError) else "network-error"
        raise TransportError(category,status,limits) from None
    except HTTPException:
        raise TransportError("incomplete-http-response",status,limits) from None
    except OSError:
        raise TransportError("network-error",status,limits) from None
    except ValueError:
        raise TransportError("invalid-json" if not as_text else "invalid-text",status,limits) from None


def zero(value):
    try:
        return type(value) in (str,int,float) and Decimal(str(value)) == 0
    except (InvalidOperation,ValueError):
        return False


def zero_price(pricing):
    return isinstance(pricing,dict) and all(zero(pricing.get(k)) for k in ("prompt","completion")) and all(
        zero(value) for value in pricing.values()
    )


def openrouter_route(model, tag, prices):
    row = next((x for x in prices if x.get("id")==model),{})
    if not model.endswith(":free") or not zero_price(row.get("pricing")):
        raise Blocked("Exact free alias or zero catalogue price changed")
    endpoints,_,_ = request(f"{BASE['openrouter']}/models/{model}/endpoints")
    matching = [x for x in endpoints["data"]["endpoints"] if x.get("tag")==tag]
    if (len(matching)!=1 or matching[0].get("provider_name")!="Nvidia"
        or matching[0].get("status")!=0 or not zero_price(matching[0].get("pricing"))):
        raise Blocked("Approved Nvidia endpoint is absent, unavailable or priced")
    endpoint=matching[0]
    return {"provider":"openrouter","model":model,"upstream":"Nvidia","endpoint":tag,
            "priceFields":row["pricing"],"endpointPriceFields":endpoint["pricing"],
            "maxCompletionTokens":endpoint.get("max_completion_tokens"),
            "supportsMaxTokens":"max_tokens" in endpoint.get("supported_parameters",[]),
            "catalogueEligible":True}


def nvidia_route(model):
    slug=NVIDIA_BUILD_SLUG.get(model,model)
    url=f"https://build.nvidia.com/{slug}/build"
    page,_,_=request(url,as_text=True)
    denied=("api access for this model is not available","playground use only",
            "no api key will authorize","stg/"+model)
    if ("Start building with a free API endpoint" not in page or model not in page
        or BASE["nvidia"] not in page or any(marker in page.lower() for marker in denied)):
        raise Blocked("NVIDIA Build does not verify this model for the public free prototype")
    return {"provider":"nvidia","model":model,"upstream":"Nvidia","publicFreePrototype":True,
            "buildURL":url,"accountEligibility":"requires an eligible trial-only Build key"}


def preflight(provider, role=None):
    routes = ROUTES[provider]
    if role is not None and role not in routes:
        raise Blocked("No allowlisted model for this role and provider")
    chosen = [role] if role else list(routes)
    if provider=="openrouter":
        catalogue,_,_=request(BASE[provider]+"/models")
        return {r:openrouter_route(*routes[r],catalogue["data"]) for r in chosen}
    return {r:nvidia_route(routes[r][0]) for r in chosen}


def account(provider, model, trial_only):
    key=os.environ.get(KEY[provider],"").strip()
    if not key:
        raise Blocked(f"{KEY[provider]} is missing")
    if provider=="nvidia":
        if not trial_only:
            raise Blocked("Direct NVIDIA requires explicit trial-only confirmation for this invocation")
        listing,_,_=request(BASE[provider]+"/models",key=key)
        if model not in {row.get("id") for row in listing["data"]}:
            raise Blocked("Model absent from authenticated NVIDIA catalogue")
        return key,{"trialOnlyConfirmedByOwner":True}
    status,_,_=request(BASE[provider]+"/key",key=key)
    data=status["data"]
    quota=data.get("free_model_daily_requests",{})
    if (data.get("is_free_tier") is not True or type(quota.get("remaining")) is not int
        or quota["remaining"]<=0 or not zero(data.get("byok_usage"))):
        raise Blocked("OpenRouter free-tier entitlement or remaining free requests could not be confirmed")
    return key,{"freeRequestsBefore":quota["remaining"]}


def stream_options(provider, model):
    if provider=="nvidia" and model==KIMI_MODEL:
        return {"stream":True,"reasoning_effort":"low","seed":0,"stream_options":{"include_usage":True}}
    return {}


def mistral_profile(provider, model, task_kind):
    if provider!="nvidia" or model!=MISTRAL_MODEL:
        return None
    if task_kind not in MISTRAL_PROFILES:
        raise Blocked("No approved NVIDIA Mistral profile for this task")
    return MISTRAL_PROFILES[task_kind]


def super_proposal_options(provider, model, task_kind):
    if provider=="openrouter" and model==ROUTES["openrouter"]["super"][0] and task_kind=="proposal":
        return {"reasoning":{"enabled":False}}
    return {}


def payload(provider, model, tag, prompt, output_limit, *, task_kind="smoke"):
    body={"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":output_limit,"stream":False}
    profile=mistral_profile(provider,model,task_kind)
    if profile:
        effort,ceiling=profile
        if type(output_limit) is not int or not 1<=output_limit<=ceiling:
            raise Blocked("Mistral output limit exceeds the approved task profile")
        body["messages"][0]["content"]=[{"type":"text","text":prompt}]
        if effort!="none" or task_kind=="proposal-explicit-none":
            body["reasoning_effort"]=effort
    if provider=="openrouter":
        body["provider"]={"only":[tag],"order":[tag],"allow_fallbacks":False,
                         "max_price":{"prompt":0,"completion":0,"request":0,"image":0}}
    super_options=super_proposal_options(provider,model,task_kind)
    if super_options:
        body["provider"]["require_parameters"]=True
    return {**body,**stream_options(provider,model),**super_options}


def safe_field(value, pattern, key):
    if isinstance(value,str) and re.fullmatch(pattern,value) and (not key or key not in value):
        return value
    return None


def completion(provider, route, key, prompt, timeout, output_limit, *, task_kind="smoke"):
    model=route["model"]
    body=payload(provider,model,route.get("endpoint"),prompt,output_limit,task_kind=task_kind)
    stream_diagnostics={}
    if body["stream"]:
        from kimi_stream import request_kimi
        if task_kind=="kimi-retest":
            result,status,limits,stream_diagnostics=request_kimi(body,timeout,header_limit=timeout)
        else:
            result,status,limits,stream_diagnostics=request_kimi(body,timeout)
    else:
        result,status,limits=request(BASE[provider]+"/chat/completions",key=key,payload=body,timeout=timeout)
    receipt={"httpStatus":[status],"rateLimits":limits,"reportedCost":None,**stream_diagnostics,
             "requestedModel":model,"returnedModel":None,"finishReason":None,"nativeFinishReason":None,
             "outputTokenLimit":output_limit,"reasoningTokens":None,"timeoutCategory":None,
             "validationFailure":None,"generationId":None}
    if not isinstance(result,dict):
        return None,{**receipt,"failure":"Invalid API response object","validationFailure":"invalid-api-response"}
    usage=result.get("usage")
    if not isinstance(usage,dict):
        usage={}
    receipt["tokens"]={k:usage[k] for k in ("prompt_tokens","completion_tokens","total_tokens")
                       if type(usage.get(k)) is int and usage[k]>=0}
    details=usage.get("completion_tokens_details")
    reasoning=usage.get("reasoning_tokens")
    if isinstance(details,dict):
        reasoning=details.get("reasoning_tokens",reasoning)
    if type(reasoning) is int and reasoning>=0:
        receipt["reasoningTokens"]=reasoning
    receipt["completionAtLimit"]=receipt["tokens"].get("completion_tokens",0)>=output_limit
    receipt["returnedModel"]=safe_field(result.get("model"),r"[A-Za-z0-9_.-]{1,50}/[A-Za-z0-9_.:+-]{1,100}",key)
    receipt["generationId"]=safe_field(result.get("id"),r"gen-[A-Za-z0-9-]{1,90}",key)
    choices=result.get("choices")
    choice=choices[0] if isinstance(choices,list) and len(choices)==1 and isinstance(choices[0],dict) else {}
    for source,destination in (("finish_reason","finishReason"),("native_finish_reason","nativeFinishReason")):
        receipt[destination]=safe_field(choice.get(source),r"[A-Za-z0-9_-]{1,40}",key)
    receipt["reportedCost"]=usage.get("cost") if type(usage.get("cost")) in (int,float) else None
    if usage.get("cost") is not None and not zero(usage["cost"]):
        return None,{**receipt,"failure":"Provider reported a nonzero or unverified charge","costViolation":True}
    if provider=="openrouter" and (
        result.get("provider")!="Nvidia" or not zero(receipt["reportedCost"]) or usage.get("is_byok") is True
    ):
        return None,{**receipt,"failure":"Upstream identity, zero reported cost or shared routing was unverified"}
    issues=[]
    if result.get("model")!=model:
        issues.append("returned-model-mismatch")
    if not choice or result.get("error") or choice.get("error"):
        issues.append("invalid-api-response")
    elif receipt["finishReason"]=="length" or receipt["nativeFinishReason"] in (
        "length","max_tokens","max_output_tokens","token_limit"
    ):
        issues.append("output-token-limit")
    elif receipt["finishReason"]!="stop":
        issues.append("unexpected-finish-reason")
    if issues:
        if "invalid-api-response" in issues:
            receipt["validationFailure"]="invalid-api-response"
        return None,{**receipt,"failure":", ".join(issues),"completionFailures":issues}
    message=choice.get("message")
    if (not isinstance(message,dict) or message.get("tool_calls") or message.get("function_call")
        or not isinstance(message.get("content"),str) or not message["content"].strip()
        or len(message["content"].encode("utf-8"))>8192):
        return None,{**receipt,"failure":"Invalid or oversized text-only completion","validationFailure":"invalid-text-completion"}
    if provider=="nvidia" and model==MISTRAL_MODEL:
        reasoning_text=message.get("reasoning_content")
        if (message.get("role")!="assistant"
            or (reasoning_text is not None and not isinstance(reasoning_text,str))):
            return None,{**receipt,"failure":"Invalid Mistral assistant response",
                         "validationFailure":"invalid-mistral-message"}
        if key and key in message["content"]:
            return None,{**receipt,"failure":"Credential echoed in response",
                         "validationFailure":"credential-in-response"}
        receipt["reasoningPresent"]=bool(reasoning_text)
    return message["content"],receipt
