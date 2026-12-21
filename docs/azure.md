# Deploy RAGBot to Azure App Service

The [deployment script](../scripts/deploy-azure.sh) builds the committed revision in Azure Container Registry (ACR) and updates an existing Linux App Service. The dashboard, widget, and API share one HTTPS hostname. Azure resources and model requests can incur charges.

## 1. Prepare the resources

Use a dedicated **Linux Web App** configured for a **classic single Docker container** with sidecar support disabled. Select a plan supporting Always On, with enough memory for CPU inference. Start with one instance and at least 4 GB of RAM. Use a placeholder container until the first deployment.

Create or select these resources in the same subscription.

- An ACR registry with Tasks enabled and the **RBAC Registry Permissions** role assignment mode.
- An Azure Database for PostgreSQL Flexible Server database reachable from the app. Give the application user permission to create tables in its own schema. Use the server hostname, enable TLS, and allow only the required network paths.
- A Gemini API key and a model ID available to that key.

Keep one instance and one Uvicorn worker. FAISS index and metadata files are updated together on disk without distributed locking. Avoid simultaneous uploads and deletions. Back up the database and the corresponding files together. This setup starts with an empty database and does not migrate local data.

## 2. Grant the app access to its registry

Run these Bash commands from the repository root with the Azure CLI installed. Select the intended subscription and replace the example resource names. The account needs permission to assign roles, run ACR builds, and configure the web app.

```bash
az login
az account set --subscription "YOUR_SUBSCRIPTION_ID"
export AZURE_GROUP="YOUR_WEB_APP_RESOURCE_GROUP"
export AZURE_APP="YOUR_WEB_APP_NAME"
export AZURE_REGISTRY="YOUR_REGISTRY_NAME"

principal=$(az webapp identity assign -g "$AZURE_GROUP" -n "$AZURE_APP" --query principalId -o tsv)
registry=$(az acr show -n "$AZURE_REGISTRY" --query id -o tsv)
az role assignment create --assignee-object-id "$principal" \
  --assignee-principal-type ServicePrincipal --scope "$registry" --role AcrPull
```

The [App Service managed identity](https://learn.microsoft.com/en-us/azure/app-service/configure-custom-container#use-managed-identity-to-pull-image-from-azure-container-registry) pulls the image without a stored registry password.

## 3. Configure App Service environment variables

In the Azure portal, open the web app’s **Settings → Environment variables → App settings**. Save these values directly there or use [Key Vault references](https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references).

| Setting | Value |
| --- | --- |
| `SECRET_KEY` | A new, stable value generated with `openssl rand -hex 32` |
| `GEMINI_API_KEY` | A fresh server-side Gemini credential |
| `CHAT_MODEL` | The Gemini model ID for new bots using the server default |
| `DATABASE_URL` | `postgresql+psycopg://USER:PASSWORD@SERVER.postgres.database.azure.com:5432/DB?sslmode=require` |

URL-encode special characters in the database username and password. Optionally set `REDIS_URL` to a reachable private Redis endpoint. Otherwise the cache resets on restart.

Before launch, restrict access to trusted testers using [App Service access restrictions](https://learn.microsoft.com/en-us/azure/app-service/app-service-ip-restrictions). These also restrict the widget. For public traffic, protect registration separately and enforce request and upload limits at your gateway. The built-in chat rate limit is per process and does not restrict signups.

## 4. Deploy and verify

Use a clean, committed checkout. Review the selected subscription and application before running the script.

```bash
git status --short
az account show --query name -o tsv
bash scripts/deploy-azure.sh
```

The script archives only application and build files from `HEAD`, tags the image with the commit ID, and configures [persistent App Service storage](https://learn.microsoft.com/en-us/azure/app-service/configure-custom-container#use-persistent-shared-storage). It sets port 8000, HTTPS, Always On, the health path, and the following paths under `/home/ragbot`.

| Directory | Contents |
| --- | --- |
| `uploads/` | Original business documents |
| `faiss/` | Search indexes and passage metadata |
| `models/` | Hugging Face model cache |

The script resets `PUBLIC_BASE_URL` and `CORS_ORIGINS` to the default Azure HTTPS hostname on each deployment. For a custom domain, update both settings afterward and recopy widget snippets.

Check **Deployment Center** or the container logs for the expected tag. A previous container may still answer requests while Azure pulls the new image. Confirm `/health` returns `{"status":"ok"}`, refresh `/dashboard`, and repeat the [sample upload and chat](../README.md#3-try-the-refund-example). Restart the app once and verify the uploaded document remains searchable. Health alone does not exercise model access or persistence.

If startup fails, check the ACR pull role, PostgreSQL connectivity, and port configuration. If the first upload fails, check memory, write access under `/home`, and outbound access to Hugging Face. For generation errors, verify Gemini access and the model saved on the bot.

For later releases, rerun the script from a clean commit. To roll back, select the previous image tag in Deployment Center and restart. Rolling back the image does not restore database or file changes.
