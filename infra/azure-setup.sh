#!/usr/bin/env bash
# Creates every Azure resource for the project. Run it in Azure Cloud Shell (Bash).
# Usage: bash azure-setup.sh <allowed-region> <unique-suffix> <dockerhub-user/repository:tag>
# It is safe to run again: existing resources and their passwords are kept.
set -euo pipefail

LOCATION="${1:?allowed region is required, for example eastasia}"
SUFFIX="${2:?unique suffix is required, for example your roll number}"
IMAGE="${3:?published image is required, for example user/student-management:v1}"

# GitHub puts permanent owner and repository ids in the sign-in identity of new repositories.
GITHUB_SUBJECT="repo:Faizan-dev11@197488524/cloud-computing-semester-project@1519664524:environment:production"

GROUP="rg-student-management"
PLAN="plan-student-management"
WEBAPP="student-management-$SUFFIX"
DB_SERVER="psql-student-management-$SUFFIX"
WORKSPACE="log-student-management"
INSIGHTS="appi-student-management"
IDENTITY="id-github-actions"

say() { printf '\n== %s\n' "$1"; }
az config set extension.use_dynamic_install=yes_without_prompt --only-show-errors

say "Registering Azure services (the first time takes a few minutes)"
for provider in Microsoft.Web Microsoft.DBforPostgreSQL Microsoft.OperationalInsights \
                Microsoft.Insights Microsoft.ManagedIdentity; do
  az provider register --namespace "$provider" --wait
done

say "Resource group"
az group create --name "$GROUP" --location "$LOCATION" --output none

say "Monitoring"
az monitor log-analytics workspace create --resource-group "$GROUP" \
  --workspace-name "$WORKSPACE" --location "$LOCATION" --output none
workspace_id="$(az monitor log-analytics workspace show --resource-group "$GROUP" \
  --workspace-name "$WORKSPACE" --query id --output tsv)"
az monitor app-insights component create --app "$INSIGHTS" --resource-group "$GROUP" \
  --location "$LOCATION" --workspace "$workspace_id" --output none
insights="$(az monitor app-insights component show --app "$INSIGHTS" --resource-group "$GROUP" \
  --query connectionString --output tsv)"

say "App Service plan and web app"
az appservice plan create --name "$PLAN" --resource-group "$GROUP" --location "$LOCATION" \
  --is-linux --sku B1 --output none
if ! az webapp show --name "$WEBAPP" --resource-group "$GROUP" --output none 2>/dev/null; then
  # The first version was published by hand in the Docker phase. The pipelines replace it.
  az webapp create --name "$WEBAPP" --resource-group "$GROUP" --plan "$PLAN" \
    --container-image-name "$IMAGE" --https-only true --output none
fi

# Checked in its own step so a failed lookup stops the script instead of resetting passwords.
database_url="$(az webapp config appsettings list --name "$WEBAPP" --resource-group "$GROUP" \
  --query "[?name=='DATABASE_URL'].value" --output tsv)"
if [[ -z "$database_url" ]]; then
  db_password="$(openssl rand -hex 20)"
  if az postgres flexible-server show --name "$DB_SERVER" --resource-group "$GROUP" --output none 2>/dev/null; then
    say "Database server exists; setting a new password"
    az postgres flexible-server update --name "$DB_SERVER" --resource-group "$GROUP" \
      --admin-password "$db_password" --output none
  else
    say "PostgreSQL server (this takes several minutes)"
    # 0.0.0.0 means "Azure services only". The connection still needs the password and TLS.
    az postgres flexible-server create --name "$DB_SERVER" --resource-group "$GROUP" \
      --location "$LOCATION" --tier Burstable --sku-name Standard_B1ms --storage-size 32 \
      --version 17 --admin-user appadmin --admin-password "$db_password" \
      --public-access 0.0.0.0 --yes --output none
  fi
  az postgres flexible-server db create --server-name "$DB_SERVER" --resource-group "$GROUP" \
    --name students --output none

  admin_password="$(openssl rand -hex 10)"
  az webapp config appsettings set --name "$WEBAPP" --resource-group "$GROUP" --output none --settings \
    "DATABASE_URL=postgresql://appadmin:$db_password@$DB_SERVER.postgres.database.azure.com:5432/students?sslmode=require" \
    "SECRET_KEY=$(openssl rand -hex 32)" "ADMIN_USERNAME=admin" "ADMIN_PASSWORD=$admin_password"
fi

say "Port, health check and logs"
az webapp config appsettings set --name "$WEBAPP" --resource-group "$GROUP" --output none --settings \
  WEBSITES_PORT=8000 "APPLICATIONINSIGHTS_CONNECTION_STRING=$insights"
az webapp config set --name "$WEBAPP" --resource-group "$GROUP" --always-on true \
  --generic-configurations '{"healthCheckPath": "/health"}' --output none
az webapp log config --name "$WEBAPP" --resource-group "$GROUP" \
  --docker-container-logging filesystem --output none

say "Passwordless sign-in for GitHub Actions"
az identity create --name "$IDENTITY" --resource-group "$GROUP" --location "$LOCATION" --output none
az identity federated-credential create --name github-production --identity-name "$IDENTITY" \
  --resource-group "$GROUP" --issuer https://token.actions.githubusercontent.com \
  --subject "$GITHUB_SUBJECT" --audiences api://AzureADTokenExchange --output none
principal_id="$(az identity show --name "$IDENTITY" --resource-group "$GROUP" --query principalId --output tsv)"
webapp_id="$(az webapp show --name "$WEBAPP" --resource-group "$GROUP" --query id --output tsv)"
az role assignment create --role "Website Contributor" --assignee-object-id "$principal_id" \
  --assignee-principal-type ServicePrincipal --scope "$webapp_id" --output none

cat <<SUMMARY

== Done. Public address: https://$(az webapp show --name "$WEBAPP" --resource-group "$GROUP" --query defaultHostName --output tsv)

GitHub > Settings > Secrets and variables > Actions > Variables
  AZURE_RESOURCE_GROUP   $GROUP
  AZURE_WEBAPP_NAME      $WEBAPP
  DOCKERHUB_REPO         ${IMAGE%%:*}

GitHub > Settings > Secrets and variables > Actions > Secrets
  AZURE_CLIENT_ID        $(az identity show --name "$IDENTITY" --resource-group "$GROUP" --query clientId --output tsv)
  AZURE_TENANT_ID        $(az account show --query tenantId --output tsv)
  AZURE_SUBSCRIPTION_ID  $(az account show --query id --output tsv)

The app's sign-in is in Azure Portal > $WEBAPP > Environment variables:
  ADMIN_USERNAME and ADMIN_PASSWORD

Sign-in for Jenkins (its output contains a password, so do not take a screenshot of it):
  az ad sp create-for-rbac --name jenkins-student-management --role "Website Contributor" --scopes "$webapp_id"
SUMMARY
