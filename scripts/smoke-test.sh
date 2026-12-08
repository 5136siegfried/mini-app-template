#!/usr/bin/env bash
# Test de fumée d'une image : démarrage, /health, statut healthy, non-root, arrêt propre.
#   ./scripts/smoke-test.sh <image>
set -euo pipefail

image="${1:?usage: smoke-test.sh <image>}"
name="smoke-$$"
port="${SMOKE_PORT:-18080}"

cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT

fail() { echo "❌ $*" >&2; docker logs "$name" 2>&1 | tail -n 50 >&2 || true; exit 1; }

docker run -d --name "$name" -p "127.0.0.1:${port}:8080" "$image" >/dev/null

# 1. /health répond 200
ok=0
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:${port}/health" >/dev/null 2>&1; then ok=1; break; fi
  sleep 1
done
[ "$ok" = 1 ] || fail "/health ne répond pas en 20 s"
echo "✅ /health répond"

# 2. Le HEALTHCHECK Docker passe à healthy
for _ in $(seq 1 30); do
  status=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$name")
  [ "$status" = healthy ] && break
  [ "$status" = none ] && fail "aucun HEALTHCHECK dans l'image"
  sleep 1
done
[ "$status" = healthy ] || fail "statut healthcheck : $status"
echo "✅ healthcheck : healthy"

# 3. Utilisateur non-root
uid=$(docker exec "$name" id -u)
[ "$uid" != 0 ] || fail "le conteneur tourne en root"
echo "✅ utilisateur non-root (uid $uid)"

# 4. Logs JSON sur stdout
first=$(docker logs "$name" 2>&1 | head -n 1)
python3 -c 'import json,sys; json.loads(sys.argv[1])' "$first" 2>/dev/null \
  || echo "⚠️  première ligne de log non JSON : $first"

# 5. Arrêt propre sur SIGTERM en moins de 10 s
start=$(date +%s)
docker stop -t 10 "$name" >/dev/null
elapsed=$(( $(date +%s) - start ))
code=$(docker inspect -f '{{.State.ExitCode}}' "$name")
[ "$elapsed" -lt 10 ] || fail "arrêt trop lent (${elapsed}s, SIGTERM ignoré ?)"
[ "$code" = 0 ] || [ "$code" = 143 ] || fail "code de sortie inattendu : $code"
echo "✅ arrêt propre en ${elapsed}s (code $code)"

echo "✅ Smoke test OK"
