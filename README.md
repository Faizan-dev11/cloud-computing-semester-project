# Student Management System

A small Flask application deployed to Microsoft Azure by two independent CI/CD pipelines, Jenkins and GitHub Actions. It is a university Cloud Computing project: *End-to-End Web Application Deployment Using DevOps and Microsoft Azure*.

## Features

- **Students:** add, view, search, edit and delete student records.
- **Courses:** manage courses, and enroll or remove students within each course's capacity.
- **Dashboard:** totals, seats filled by course, students by department and recent additions.
- **Sign-in** for the administrator, form validation, and a `/health` address that reports the live version.

## Technologies

| Purpose | Tool |
|---|---|
| Application | Python 3.13, Flask, SQLAlchemy |
| Database | PostgreSQL (SQLite for development and tests) |
| Tests and code style | pytest, Ruff |
| Container and registry | Docker, Docker Hub |
| Pipelines | GitHub Actions, Jenkins |
| Hosting | Azure App Service (Linux container) |
| Monitoring | Azure Monitor, Application Insights |

## How deployment works

```mermaid
flowchart TD
    Dev[Team] -->|pull request| Repo[GitHub repository]
    Repo -->|push to main| GHA[GitHub Actions]
    Repo -->|push to release| J[Jenkins]
    GHA -->|image gha-commit| Hub[Docker Hub]
    J -->|image jenkins-commit| Hub
    GHA -->|deploy with OIDC| App[Azure App Service]
    J -->|deploy with service principal| App
    Hub -->|pull image| App
    App --> DB[(Azure PostgreSQL)]
    App --> Mon[Azure Monitor]
```

Each pipeline has its own branch, so the two never deploy at the same moment. To ship the same code through Jenkins, merge `main` into `release`.

## Run it with Docker

Install Docker Desktop, then in **PowerShell**:

```powershell
git clone https://github.com/Faizan-dev11/cloud-computing-semester-project.git
cd cloud-computing-semester-project
Copy-Item .env.example .env
notepad .env          # change every value, then save
docker compose up -d --build
docker compose exec web flask seed-demo   # optional sample records
```

Open <http://localhost:8000> and sign in with the values from `.env`.

| Task | Command |
|---|---|
| See the logs | `docker compose logs web` |
| Stop and remove the containers | `docker compose down` |

## Run it without Docker

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
$env:FLASK_APP = "wsgi"
$env:ADMIN_PASSWORD = "choose-a-password"
flask init-db
flask run --debug
```

## Test

```powershell
ruff check .
pytest --cov=app
```

## Configuration

All settings are environment variables. Nothing secret is stored in this repository.

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs sessions; required when `APP_ENV` is `production` |
| `DATABASE_URL` | Database address |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Administrator account created on first start |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Turns on Azure monitoring |
| `PORT` | Port inside the container, `8000` by default |

## Deployment setup

1. **Publish a first image** (PowerShell): `docker login`, then `docker build -t YOUR-USER/student-management:v1 --build-arg APP_VERSION=v1 .` and `docker push YOUR-USER/student-management:v1`.
2. **Azure** (Azure Cloud Shell, Bash): run [`infra/azure-setup.sh`](infra/azure-setup.sh) with an allowed region, a unique suffix and that image name. It prints the values needed next.
3. **GitHub Actions**: add the printed variables and secrets, plus the secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`. Then set the variable `DEPLOY_ENABLED` to `true`.
4. **Jenkins**: follow [`jenkins/README.md`](jenkins/README.md).

## Recover from a bad release

Every image keeps its own tag on Docker Hub, so an earlier version can be put back without rebuilding.

- **GitHub Actions:** Actions > *Deploy to Azure* > *Run workflow*, then enter a working tag such as `gha-1a2b3c4`.
- **Jenkins:** *Build with Parameters*, then enter the tag in `ROLLBACK_TAG`.

Both pipelines then wait until `/health` reports that version.

This restores the application, not the data. A release that changes database tables needs its own plan.

## Remove the Azure resources

After grading, in Azure Cloud Shell: `az group delete --name rg-student-management`. This permanently deletes the app, its database and its logs.
