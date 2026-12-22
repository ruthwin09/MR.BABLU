"""Local inference. Only the host can approve and dispatch proposed actions."""
from pathlib import Path
import os
from functools import lru_cache


def snapshot():
    hub = Path(os.getenv("HF_HUB_CACHE",Path.home()/".cache/huggingface/hub"))
    for size in ("0.5B","1.5B"):
        base = hub / ("models--Qwen--Qwen2.5-"+size+"-Instruct")
        if not (base/"refs/main").is_file():
            continue
        folder = base/"snapshots"/(base/"refs/main").read_text().strip()
        if all((folder/name).is_file() for name in ("model.safetensors","config.json","tokenizer.json")):
            return folder
    return None


@lru_cache(maxsize=1)
def load(folder):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    torch.set_num_threads(min(4,os.cpu_count() or 1))
    tokenizer = AutoTokenizer.from_pretrained(str(folder),local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(str(folder),local_files_only=True,
                                                 dtype="auto",use_safetensors=True)
    return tokenizer, model.eval()


def generate(prompt, system, limit=120):
    folder = snapshot()
    if not folder:
        raise RuntimeError("No cached Qwen model available.")
    tokenizer, model = load(folder)
    import torch
    messages = [{"role":"system","content":system},
                {"role":"user","content":prompt[:3500]}]
    text = tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
    inputs = tokenizer(text,return_tensors="pt")
    with torch.inference_mode():
        result = model.generate(**inputs,max_new_tokens=limit,do_sample=False)
    return tokenizer.decode(result[0,inputs.input_ids.shape[1]:],skip_special_tokens=True).strip()

def reply(prompt):
    return generate(prompt,"You are Bablu, a local desktop assistant. Answer briefly. Never claim to have performed an action.")


def interpret(prompt):
    system = """You are Bablu. Understand the request. Return only one JSON object.
If the user wants an app, choose exactly one of chrome, gmail, youtube, github, calculator, paint, notepad.
For a question or conversation, answer briefly in value. Never claim an action was performed.
Examples:
I need to check my inbox -> {"action":"open","value":"gmail"}
I want to jot down some notes -> {"action":"open","value":"notepad"}
Find videos about binary trees -> {"action":"youtube","value":"binary trees"}
Look up the weather in Bengaluru -> {"action":"google","value":"weather in Bengaluru"}
What is Python? -> {"action":"reply","value":"Python is a programming language."}
"""
    return generate(prompt,system,96)
