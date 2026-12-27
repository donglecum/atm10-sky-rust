export HF_HOME=/m/hf HF_XET_HIGH_PERFORMANCE=1; mkdir -p /m; cd /m; rm -f dl.done; for i in 1 2 3 4; do hf download Qwen/Qwen4-35B-A3B-FP8 > /m/dl.log 2>&1 && touch /m/dl.done && break; sleep 3; done
