#!/bin/bash
# Qwen4 35B A3B FP8 for many helpers at once (vLLM recipe for RTX PRO 6000)
export HF_HOME=/m/hf HF_XET_HIGH_PERFORMANCE=1; mkdir -p /m; cd /m; pkill -f "vllm serve"; sleep 1
nohup vllm serve Qwen/Qwen4-35B-A3B-FP8 --host 127.0.0.1 --port 8000 --served-model-name qwen4-35b qwen4-a qwen4-b --max-model-len 262144 --max-num-seqs 24 --gpu-memory-utilization 0.92 --kv-cache-dtype nvfp4 --attention-config.indexer_kv_dtype fp8 --trust-remote-code --enable-prefix-caching --reasoning-parser qwen4 --tool-call-parser qwen4 --enable-auto-tool-choice --disable-flashinfer-autotune --speculative-config '{"method":"mtp","num_speculative_tokens":3,"draft_lm_head_quantization":"nvfp4"}' > /m/vllm.log 2>&1 < /dev/null &
echo started
