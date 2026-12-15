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
