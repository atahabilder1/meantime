#!/usr/bin/env bash
# Forward the remote LLM servers to this PC (they only listen on their own localhost).
#   127.0.0.1:8000  -> a6000:8000      vLLM  (glm-4.7-flash, tool calling)
#   127.0.0.1:11435 -> amdserver:11434 Ollama (qwen2.5-coder:14b, qwen3:30b-a3b, llama3.1:8b, ...)
set -e
open() { # name localport remoteport
  if ss -ltn | grep -q "127.0.0.1:$2 "; then echo "tunnel $1 already up on :$2"; return; fi
  ssh -fN -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L "$2:127.0.0.1:$3" "$1" && echo "tunnel $1 up on :$2"
}
open a6000 8000 8000
open amdserver 11435 11434
