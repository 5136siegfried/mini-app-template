#!/usr/bin/env bash
# À lancer une fois juste après "Use this template" :
#   ./scripts/init-app.sh mon-app
# Remplace APP_NAME partout et date la fiche d'identité.
set -euo pipefail

name="${1:-$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")}"

if ! [[ "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "Nom invalide : '$name' (attendu : kebab-case, ex. mon-app)" >&2
  exit 1
fi

files=$(grep -rl --exclude-dir=.git --exclude-dir=scripts 'APP_NAME' . || true)
for f in $files; do
  sed -i.bak "s/APP_NAME/${name}/g" "$f" && rm -f "$f.bak"
done

sed -i.bak "s/AAAA-MM-JJ/$(date +%F)/" README.md && rm -f README.md.bak

echo "OK : APP_NAME → ${name}"
echo "Ensuite : remplir la fiche d'identité du README, puis copier infra/komodo-stack.toml dans le repo infra."
