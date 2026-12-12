# node_env.sh  Source before anything runs on the Chameleon node (fairness log 87-89). Offline and single-threaded:
# every API-key variable is unset, and HTTP(S) proxies point at a closed local port, so any attempt to call a model API
# fails loudly (connection refused). The model-API hosts are also mapped to 127.0.0.1 in /etc/hosts (CHAMELEON_RUNBOOK.md).
for v in $(env | awk -F= 'toupper($1) ~ /(API_?KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL)/ {print $1}'); do unset "$v"; done
unset OPENAI_API_KEY ANTHROPIC_API_KEY GOOGLE_API_KEY GEMINI_API_KEY TOGETHER_API_KEY OPENROUTER_API_KEY MISTRAL_API_KEY \
      HF_TOKEN HUGGING_FACE_HUB_TOKEN GITHUB_TOKEN GH_TOKEN
export HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9 ALL_PROXY=http://127.0.0.1:9 NO_PROXY=
export http_proxy=$HTTP_PROXY https_proxy=$HTTPS_PROXY all_proxy=$ALL_PROXY no_proxy=
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
unset BATCH_QOS   # default priority on the node: a CPU cap there is final
