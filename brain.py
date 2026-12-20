import json
import local_chat
import base64
import io
import urllib.request

MODELS = {
    "plan": ["qwen3.5:4b"],
    "chat": ["lfm3:1.7b", "smollm3:3b", "qwen3.5:4b"],
    "code": ["qwen2.5-coder:3b", "qwen2.5-coder:1.5b"],
    "complete": ["qwen2.5-coder:1.5b", "qwen2.5-coder:3b"],
    "math": ["phi4-mini", "qwen3.5:4b"],
    "screen": ["gemma3:4b", "moondream"],
}


def request(endpoint, body=None):
    data = json.dumps(body).encode() if body else None
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with client.open("http://127.0.0.1:11434/api/"+endpoint, data, timeout=150 if body else 4) as res:
        return json.load(res)


def model_status(_=None):
    try:
        names = [item["name"] for item in request("tags")["models"]]
        message = "Ollama models: "+(", ".join(names) or "none")
    except OSError:
        message = "Ollama is offline."
    folder = local_chat.snapshot()
    if folder:
        message += " Cached chat model: "+folder.parent.parent.name.split("--")[-1]
    return message


def ask(kind, prompt, picture=None):
    try:
        return ollama(kind,prompt,picture)
    except (RuntimeError,OSError):
        if kind in ("chat","math","complete") and local_chat.snapshot():
            return local_chat.reply(prompt)
        raise


def ollama(kind, prompt, picture=None):
    tags = {item["name"] for item in request("tags")["models"]}
    for model in MODELS[kind]:
        if model in tags or model+":latest" in tags:
            break
    else:
        raise RuntimeError("Install with ollama pull "+MODELS[kind][0])
    body = dict(model=model, prompt=prompt, stream=False, keep_alive="90s",
                options=dict(num_ctx=8192 if kind == "code" else 4096, temperature=0.1))
    if picture:
        body["images"] = [picture]
    if kind == "plan":
        body.update(format="json", think=False)
    answer = request("generate", body)["response"].strip()
    if not answer:
        raise ValueError("Empty model reply. Try a shorter request.")
    return answer


def screen(prompt):
    from PIL import ImageGrab
    shot = ImageGrab.grab()
    shot.thumbnail((1280, 900))
    buf = io.BytesIO()
    shot.save(buf, format="PNG")
    return ask("screen", prompt, base64.b64encode(buf.getvalue()).decode())


def plan(command):
    prompt = ("Return JSON with action and value strings. Allowed actions: open (value one of "
              "youtube, google, github, notepad, calculator), type (literal text), "
              "remind (English 'remind me at 3 PM to study' syntax), math (problem), "
              "reply (answer directly). Never claim you took an action. User: ")
    try:
        data = json.loads(ask("plan", prompt+command))
    except OSError:
        return "reply", local_chat.reply(command)
    except RuntimeError:
        return "reply", ask("chat", command)
    if not isinstance(data, dict) or data.get("action") not in ("open","type","remind","math","reply"):
        raise ValueError("Unknown action. Please rephrase.")
    value = data.get("value")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing action details.")
    return data["action"], value.strip()
