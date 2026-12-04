"""One OpenAI-compatible client for every model in the lab.

Models live on other machines and are reached through SSH tunnels
(run scripts/tunnels.sh first):
  glm        -> a6000 vLLM          (best tool calling; default agent model)
  qwen3      -> amdserver Ollama    (MoE 30B, tool calling)
  qwen-coder -> amdserver Ollama    (good at reading/writing Solidity)
  qwen14b    -> amdserver Ollama
  llama8b    -> amdserver Ollama    (small/weak model for comparison)
"""
import json
import re

from openai import OpenAI

VLLM = "http://127.0.0.1:8000/v1"
OLLAMA = "http://127.0.0.1:11435/v1"

MODELS = {
    "glm": (VLLM, "glm-4.7-flash"),
    "qwen3": (OLLAMA, "qwen3:30b-a3b"),
    "qwen-coder": (OLLAMA, "qwen2.5-coder:14b"),
    "qwen14b": (OLLAMA, "qwen2.5:14b"),
    "llama8b": (OLLAMA, "llama3.1:8b"),
}


def chat(model: str, messages: list, tools: list | None = None,
         temperature: float = 0.0, seed: int | None = 0, max_tokens: int = 4096):
    """Send one chat request; returns the assistant message object."""
    base_url, model_id = MODELS[model]
    client = OpenAI(base_url=base_url, api_key="local", timeout=600)
    kwargs = dict(model=model_id, messages=messages, temperature=temperature,
                  max_tokens=max_tokens)
    if seed is not None:
        kwargs["seed"] = seed
    if tools:
        kwargs["tools"] = tools
    return client.chat.completions.create(**kwargs).choices[0].message


def text(model: str, prompt: str, system: str | None = None, **kw) -> str:
    """Plain prompt -> answer text (reasoning traces stripped)."""
    msgs = ([{"role": "system", "content": system}] if system else []) + \
           [{"role": "user", "content": prompt}]
    out = chat(model, msgs, **kw).content or ""
    return re.sub(r"<think>.*?</think>", "", out, flags=re.S).strip()


def code_block(answer: str, lang: str = "solidity") -> str:
    """Pull the first fenced code block out of an LLM answer."""
    m = re.search(rf"```(?:{lang}|sol)?\s*\n(.*?)```", answer, flags=re.S | re.I)
    return (m.group(1) if m else answer).strip()


def tool_args(call) -> dict:
    try:
        return json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError:
        return {}
