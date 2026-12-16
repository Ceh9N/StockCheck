#!/usr/bin/env bash
# Build and deploy to a local kind cluster. Never touches other contexts.
set -euo pipefail
cd "$(dirname "$0")/.."

cluster=portfolio
kube=(kubectl --context "kind-$cluster")

if ! kind get clusters 2>/dev/null | grep -qx "$cluster"; then
  kind create cluster --name "$cluster" --wait 120s
fi

docker build -t stockcheck:local .
kind load docker-image stockcheck:local --name "$cluster"

"${kube[@]}" apply -f k8s/namespace.yaml
kube+=(-n stockcheck)

has_secret() { [[ -n "$("${kube[@]}" get secret "$1" --ignore-not-found -o name)" ]]; }
has_secret stockcheck || "${kube[@]}" create secret generic stockcheck \
  --from-literal=django-secret-key="$(openssl rand -hex 32)"
has_secret stockcheck-db || "${kube[@]}" create secret generic stockcheck-db \
  --from-literal=POSTGRES_DB=stockcheck \
  --from-literal=POSTGRES_USER=stockcheck \
  --from-literal=POSTGRES_PASSWORD="$(openssl rand -hex 24)"

"${kube[@]}" apply -f k8s/postgres.yaml
"${kube[@]}" rollout status statefulset/postgres --timeout=180s

"${kube[@]}" delete job stockcheck-migrate --ignore-not-found
"${kube[@]}" apply -f k8s/migrate-job.yaml
if ! "${kube[@]}" wait --for=condition=complete job/stockcheck-migrate --timeout=120s; then
  "${kube[@]}" logs job/stockcheck-migrate || true
  exit 1
fi

"${kube[@]}" apply -k k8s
# The tag does not change between builds, so restart to pick up the new image.
"${kube[@]}" rollout restart deployment/stockcheck
"${kube[@]}" rollout status deployment/stockcheck --timeout=120s

echo "Open it with:"
echo "  kubectl --context kind-$cluster -n stockcheck port-forward service/stockcheck 8080:80"
