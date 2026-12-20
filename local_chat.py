"""Offline reply-only fallback. Never execute locally generated instructions."""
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


def reply(prompt):
    folder = snapshot()
    if not folder:
        raise RuntimeError("No cached Qwen model available.")
    tokenizer, model = load(folder)
    import torch
    messages = [{"role":"system","content":"You are Bablu, a local desktop assistant. Answer briefly. You cannot execute actions in this mode."},
                {"role":"user","content":prompt[:3500]}]
    text = tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
    inputs = tokenizer(text,return_tensors="pt")
    with torch.inference_mode():
        result = model.generate(**inputs,max_new_tokens=120,do_sample=False)
    return tokenizer.decode(result[0,inputs.input_ids.shape[1]:],skip_special_tokens=True).strip()
