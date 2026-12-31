# Running Jenkins

Jenkins runs in Docker Desktop on one team computer. The **controller** shows the dashboard and schedules work. The **agent** runs every pipeline stage. Run the commands in **PowerShell**, in the `jenkins` folder.

## 1. Start the controller

```powershell
docker compose up -d --build jenkins
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Open <http://localhost:8080>, paste the password, choose **Select plugins to install > None** (the image already contains the required plugins), and create your administrator account.

## 2. Connect the agent

1. **Manage Jenkins > Nodes > Built-In Node > Configure**: set *Number of executors* to `0`, so the controller never runs builds.
2. **Manage Jenkins > Nodes > New Node**: name `docker-agent`, type *Permanent Agent*.
   - *Remote root directory*: `/home/jenkins/agent`
   - *Labels*: `docker`
   - *Launch method*: *Launch agent by connecting it to the controller*, with *Use WebSocket* ticked
3. Open the new node and copy the secret from the command it shows. Create a file `jenkins/.env` (Git ignores it):

   ```text
   JENKINS_AGENT_SECRET=paste-the-secret-here
   ```

4. Start it:

   ```powershell
   docker compose --profile agent up -d --build
   ```

The node should now show as connected.

## 3. Add credentials and settings

**Manage Jenkins > Credentials > System > Global credentials**:

| ID | Kind | Value |
|---|---|---|
| `dockerhub` | Username with password | Docker Hub username and an access token with read and write permission |
| `azure-service-principal` | Username with password | `appId` as username, `password` as password |
| `azure-tenant-id` | Secret text | `tenant` |

The last two come from the `az ad sp create-for-rbac` command printed by `infra/azure-setup.sh`.

**Manage Jenkins > System > Global properties > Environment variables**: add `DOCKERHUB_REPO`, `AZURE_RESOURCE_GROUP` and `AZURE_WEBAPP_NAME` with the same values as in GitHub.

## 4. Create the pipeline

**New Item > Pipeline**, named `student-management`. Under *Pipeline*, choose **Pipeline script from SCM**:

- *SCM*: Git
- *Repository URL*: `https://github.com/Faizan-dev11/cloud-computing-semester-project.git`
- *Branch*: `*/release`
- *Script Path*: `Jenkinsfile`

Create the `release` branch from `main` first, then choose **Build Now** once. That first run registers the triggers and the rollback parameter.

## 5. Connect the GitHub webhook

GitHub cannot reach your computer directly, so [smee.io](https://smee.io) passes the message on.

1. Open <https://smee.io/new> and copy the address. Add it to `jenkins/.env` as `SMEE_URL=...`
2. Start the forwarder: `docker compose --profile agent --profile webhook up -d`
3. In GitHub, **Settings > Webhooks > Add webhook**: paste the same address, choose content type `application/json` and the *push* event.

If a message is missed, Jenkins also checks GitHub about every five minutes.

## Security

The agent can control Docker on the computer it runs on, so the pipeline must build only the team's own `release` branch, never a stranger's pull request. The dashboard is reachable only from that computer.
