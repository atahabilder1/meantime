#!/usr/bin/env bash
# Batch-convert a curated reading list into Meantime episodes.
# Audio lands in ./episodes/ (git-ignored); re-running skips episodes already made.
# Usage:  scripts/batch.sh [model] [minutes]
set -u
cd "$(dirname "$0")/.."
source .venv/bin/activate
MODEL="${1:-glm}"
MIN="${2:-18}"
PAPERS="/home/anik/code/BigDataLab/LLM_Blockchain_Security"
mkdir -p episodes

# ensure the LLM tunnel to the a6000 vLLM server is up
ss -ltn | grep -q "127.0.0.1:8000 " || ssh -fN -o ExitOnForwardFailure=yes -L 8000:127.0.0.1:8000 a6000

# name|pdf  — the "read first" papers across all three categories (edit freely)
LIST=(
  "A_gptscan|$PAPERS/LLM_for_Blockchain/A01_GPTScan_ICSE24.pdf"
  "A_smartinv|$PAPERS/LLM_for_Blockchain/A02_SmartInv_SP24.pdf"
  "A_propertygpt|$PAPERS/LLM_for_Blockchain/A03_PropertyGPT_NDSS25.pdf"
  "A_iaudit|$PAPERS/LLM_for_Blockchain/A04_iAudit_ICSE25.pdf"
  "B_zkllm|$PAPERS/Blockchain_for_LLM/B04_zkLLM_CCS24.pdf"
  "B_toploc|$PAPERS/Blockchain_for_LLM/B05_TOPLOC_ICML25.pdf"
  "B_sok_deai|$PAPERS/Blockchain_for_LLM/B10_SoK_Decentralized_AI_SaTML26.pdf"
  "B_opml|$PAPERS/Blockchain_for_LLM/B11_opML_arXiv24.pdf"
  "C_fake_memories|$PAPERS/Blockchain_LLM_Interaction/C11_Fake_Memories_Web3_Agents_FC26.pdf"
  "C_a1_exploit|$PAPERS/Blockchain_LLM_Interaction/C12_A1_Agent_Exploit_Generation_FC26.pdf"
  "C_x402|$PAPERS/Blockchain_LLM_Interaction/C01_x402_Payments_Risks_USENIXSec26.pdf"
  "C_agentdojo|$PAPERS/Blockchain_LLM_Interaction/C04_AgentDojo_NeurIPS24.pdf"
)

n=0; ok=0
for item in "${LIST[@]}"; do
  name="${item%%|*}"; pdf="${item#*|}"; n=$((n+1))
  if [ -f "episodes/$name.mp3" ]; then echo "[$n/${#LIST[@]}] skip $name (exists)"; ok=$((ok+1)); continue; fi
  if [ ! -f "$pdf" ]; then echo "[$n/${#LIST[@]}] MISSING pdf: $pdf"; continue; fi
  echo "[$n/${#LIST[@]}] $name"
  if python -m meantime.cli "$pdf" --model "$MODEL" --minutes "$MIN" --out "$name" --outdir episodes; then
    ok=$((ok+1))
  else
    echo "    FAILED: $name"
  fi
done
echo "=== done: $ok/${#LIST[@]} episodes in $(pwd)/episodes ==="
# refresh the podcast feed so new episodes show up on your phone (see scripts/serve_feed.sh)
python -m meantime.feed episodes || true
ls -lh episodes/*.mp3 2>/dev/null