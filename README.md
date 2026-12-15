# Secure Multi-Stage DevSecOps CI/CD Pipeline

[![DevSecOps CI/CD Pipeline](https://github.com/Ansh668/devsecops-pipeline/actions/workflows/devsecops.yml/badge.svg)](https://github.com/Ansh668/devsecops-pipeline/actions/workflows/devsecops.yml)

End-to-end automated **DevSecOps CI/CD pipeline** for a custom Python Flask web application featuring Role-Based Access Control (RBAC), persistent SQLite storage, automated Trivy vulnerability scanning, and live Prometheus monitoring.

## Integrated DevOps & Security Tools
1. **GitHub Actions:** CI/CD orchestration on every push to `main`.
2. **Pytest:** Automated unit, API, and RBAC test suite (7 tests).
3. **Docker:** Multi-stage slim image running Gunicorn as a non-root user (`appuser`).
4. **Aqua Trivy:** Container vulnerability scanner blocking `HIGH` and `CRITICAL` CVEs.
5. **Prometheus:** Live application telemetry scraping `/metrics` every 5 seconds.

## Quick Start
```bash
DOCKERHUB_USERNAME=anshmogra docker compose up -d
```
* **Web Portal:** `http://localhost:5000` (Administrator: `admin` / `admin123`)
* **Prometheus Dashboard:** `http://localhost:9090`

---

## How to Reuse This Template on Your Own Machine

Anyone can clone or copy this project and enable automated CI/CD checks on every `git push`:

1. **Clone & Create Your Own GitHub Repository:**
   ```bash
   git clone https://github.com
   cd devsecops-pipeline
   git remote set-url origin https://github.com/<YOUR_GITHUB_USERNAME>/<YOUR_REPO_NAME>.git
   ```

2. **Configure Your Docker Hub Credentials:**
   * Generate a Personal Access Token on [Docker Hub](https://docker.com) (**Account Settings > Security > Personal access tokens**).
   * In your GitHub repo, go to **Settings > Secrets and variables > Actions** and add a repository secret named `DOCKERHUB_TOKEN`.
   * Replace `anshmogra` with your Docker Hub username in `.github/workflows/devsecops.yml` and `docker-compose.yml`.

3. **Trigger Automated CI/CD:**
   ```bash
   git push -u origin main
   ```
   Every subsequent `git push` to `main` will automatically run **Pytest**, build the **multi-stage Docker image**, scan for vulnerabilities with **Trivy**, and publish verified builds to Docker Hub.
