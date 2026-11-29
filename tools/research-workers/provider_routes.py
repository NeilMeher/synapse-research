"""Fixed text-only routes. No SDK retries, redirects, tools or model fallback."""
from decimal import Decimal, InvalidOperation
import json
import os
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = {"openrouter":"https://openrouter.ai/api/v1", "nvidia":"https://integrate.api.nvidia.com/v1"}
KEY = {"openrouter":"OPENROUTER_API_KEY", "nvidia":"NVIDIA_API_KEY"}
ROUTES = {
    "openrouter":{
        "ultra":("nvidia/nemotron-3-ultra-550b-a55b:free","nvidia"),
        "super":("nvidia/nemotron-3.5-super-vl:free","nvidia"),
        "lightning":("nvidia/nemotron-3.5-lightning:free","nvidia/nvfp4"),
    },
    "nvidia":{
        "kimi":("moonshotai/kimi-k3.1-pro","nvidia"),
        "mistral":("mistralai/mistral-large-4-1t-a52b","nvidia"),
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
    "moonshotai/kimi-k3.1-pro": "moonshotai/kimi-k3_1-pro",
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
    try:
        with build_opener(NoRedirect()).open(Request(url,data=body,headers=headers),timeout=timeout) as result:
            limit = 4_000_000 if payload is None else 131_072
            raw = result.read(limit+1)
            if len(raw)>limit:
                raise Blocked("Provider response exceeded the byte limit")
            data=raw.decode("utf-8") if as_text else json.loads(raw)
            return data,result.status,rate_limits(result.headers)
    except HTTPError as issue:
        raise ProviderError(issue.code,issue.headers) from None
    except (OSError,ValueError) as issue:
        raise Blocked("Provider could not be reached or returned invalid data") from issue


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
    return {"provider":"openrouter","model":model,"upstream":"Nvidia","endpoint":tag,
            "priceFields":row["pricing"],"endpointPriceFields":matching[0]["pricing"],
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


def payload(provider, model, tag, prompt):
    body={"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":2048,"stream":False}
    if provider=="openrouter":
        body["provider"]={"only":[tag],"order":[tag],"allow_fallbacks":False,
                         "max_price":{"prompt":0,"completion":0,"request":0,"image":0}}
    return body


def completion(provider, route, key, prompt, timeout):
    model=route["model"]
    result,status,limits=request(BASE[provider]+"/chat/completions",key=key,
                                 payload=payload(provider,model,route.get("endpoint"),prompt),timeout=timeout)
    receipt={"httpStatus":[status],"rateLimits":limits,"reportedCost":None}
    usage=result.get("usage") or {}
    receipt["tokens"]={k:usage[k] for k in ("prompt_tokens","completion_tokens","total_tokens")
                       if type(usage.get(k)) is int}
    receipt["reportedCost"]=usage.get("cost") if type(usage.get("cost")) in (int,float) else None
    if usage.get("cost") is not None and not zero(usage["cost"]):
        return None,{**receipt,"failure":"Provider reported a nonzero or unverified charge","costViolation":True}
    if provider=="openrouter" and (
        result.get("provider")!="Nvidia" or not zero(receipt["reportedCost"]) or usage.get("is_byok") is True
    ):
        return None,{**receipt,"failure":"Upstream identity, zero reported cost or shared routing was unverified"}
    choices=result.get("choices") or []
    if result.get("model")!=model or len(choices)!=1 or choices[0].get("finish_reason")!="stop":
        return None,{**receipt,"failure":"Returned model or completion status was unverified"}
    message=choices[0].get("message",{})
    if (message.get("tool_calls") or message.get("function_call")
        or not isinstance(message.get("content"),str) or len(message["content"].encode("utf-8"))>8192):
        return None,{**receipt,"failure":"Invalid or oversized text-only completion"}
    return message["content"],receipt
