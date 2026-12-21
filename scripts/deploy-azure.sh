#!/usr/bin/env bash
# Deploy a committed revision to an existing Linux App Service (classic container).
set -euo pipefail
: "${AZURE_GROUP:?Set AZURE_GROUP}"
: "${AZURE_APP:?Set AZURE_APP}"
: "${AZURE_REGISTRY:?Set AZURE_REGISTRY to the registry name}"
cd "$(git rev-parse --show-toplevel)"
if [[ -n "$(git status --porcelain)" ]]; then
    echo "Commit or stash changes first. Only HEAD is deployed." >&2
    exit 1
fi
webapp=(--resource-group "$AZURE_GROUP" --name "$AZURE_APP")
host=$(az webapp show "${webapp[@]}" --query defaultHostName -o tsv)
registry=$(az acr show -n "$AZURE_REGISTRY" --query loginServer -o tsv)
: "${host:?Missing web app hostname}" "${registry:?Missing registry hostname}"
for key in SECRET_KEY GEMINI_API_KEY DATABASE_URL CHAT_MODEL; do
    found=$(az webapp config appsettings list "${webapp[@]}" \
        --query "[?name=='$key' && value].name" -o tsv)
    if [[ "$found" != "$key" ]]; then
        echo "Configure $key in App Service before deploying." >&2
        exit 1
    fi
done

context=$(mktemp -d)
trap 'rm -rf "$context"' EXIT
git archive HEAD Dockerfile .dockerignore requirements.txt app frontend/src frontend/public \
    frontend/package.json frontend/package-lock.json | tar -x -C "$context"
tag="ragbot:$(git rev-parse --short=12 HEAD)"
az acr build --registry "$AZURE_REGISTRY" --image "$tag" "$context"

az webapp update "${webapp[@]}" --https-only true -o none
az webapp config set "${webapp[@]}" --always-on true \
    --generic-configurations '{"acrUseManagedIdentityCreds":true,"healthCheckPath":"/health"}' -o none
az webapp config appsettings set "${webapp[@]}" -o none --settings \
    WEBSITES_PORT=8000 WEBSITES_ENABLE_APP_SERVICE_STORAGE=true \
    FAISS_DIR=/home/ragbot/faiss UPLOAD_DIR=/home/ragbot/uploads HF_HOME=/home/ragbot/models \
    PUBLIC_BASE_URL="https://$host" CORS_ORIGINS="https://$host"
az webapp config container set "${webapp[@]}" --container-image-name "$registry/$tag" \
    --container-registry-url "https://$registry" -o none
az webapp restart "${webapp[@]}" -o none
echo "Requested $registry/$tag. Checking https://$host ..."
for attempt in {1..60}; do
    if curl -fsS --max-time 10 "https://$host/health" | grep -q '"ok"' &&
       curl -fsS --max-time 10 "https://$host/dashboard" | grep -q 'id="root"'; then
        echo "App responding at https://$host. Confirm the image tag in App Service logs."
        exit 0
    fi
    sleep 5
done
echo "Startup check failed. Inspect App Service logs." >&2
exit 1
