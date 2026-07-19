# Deployment Guide

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com

This guide covers deploying the PyBotchi Agent API to various hosting platforms.

---

## Table of Contents

- [Quick Start](#quick-start)
- [Local Development](#local-development)
- [Docker Deployment](#docker)
- [Cloud Platforms](#cloud-platforms)
  - [AWS](#aws)
  - [Google Cloud](#google-cloud)
  - [Azure](#azure)
  - [Heroku](#heroku)
  - [Railway](#railway)
  - [Render](#render)
- [Production Checklist](#production-checklist)
- [Environment Variables](#environment-variables)
- [Health Checks](#health-checks)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)

---

## Quick Start

```bash
# Clone the repository
git clone https://github.com/OumaCavin/pybotchi-state-routing-docs.git
cd pybotchi-state-routing-docs

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Run the server
uvicorn app:app --host 0.0.0.0 --port 8000
```

---

## Local Development

### Using Virtual Environment

```bash
# Create and activate
python3 -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn app:app --host 127.0.0.1 --port 8000 --reload

# Access documentation
open http://localhost:8000/docs
```

### Using Docker

```bash
# Build image
docker build -t pybotchi-agent .

# Run container
docker run -d \
  --name pybotchi-agent \
  -p 8000:8000 \
  --env-file .env \
  pybotchi-agent

# Check logs
docker logs -f pybotchi-agent

# Stop container
docker stop pybotchi-agent
```

---

## Docker

### Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY .env.example .env

# Create non-root user
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  pybotchi-agent:
    build: .
    container_name: pybotchi-agent
    ports:
      - "8000:8000"
    env_file:
      - .env
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    deploy:
      resources:
        limits:
          memory: 512M

  # Optional: Redis for production caching
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  redis_data:
```

### Docker Commands

```bash
# Build and run
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after code changes
docker-compose up -d --build --force-recreate
```

---

## Cloud Platforms

### AWS

#### Using EC2

```bash
# SSH into your EC2 instance
ssh -i your-key.pem ubuntu@your-ec2-ip

# Install dependencies
sudo apt update
sudo apt install python3.12 python3.12-venv git

# Clone and setup
git clone https://github.com/OumaCavin/pybotchi-state-routing-docs.git
cd pybotchi-state-routing-docs
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
nano .env  # Add your credentials

# Run with systemd
sudo nano /etc/systemd/system/pybotchi-agent.service
```

Create `/etc/systemd/system/pybotchi-agent.service`:

```ini
[Unit]
Description=PyBotchi Agent API
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/pybotchi-state-routing-docs
ExecStart=/home/ubuntu/pybotchi-state-routing-docs/.venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000
Restart=always
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable pybotchi-agent
sudo systemctl start pybotchi-agent

# Check status
sudo systemctl status pybotchi-agent

# View logs
sudo journalctl -u pybotchi-agent -f
```

#### Using AWS ECS

```bash
# Build and tag image
docker build -t pybotchi-agent:latest .
docker tag pybotchi-agent:latest your-aws-account.dkr.ecr.us-east-1.amazonaws.com/pybotchi-agent:latest

# Push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin your-aws-account.dkr.ecr.us-east-1.amazonaws.com
docker push your-aws-account.dkr.ecr.us-east-1.amazonaws.com/pybotchi-agent:latest
```

#### Using AWS Lambda

For serverless deployment, wrap the API with AWS SAM or Serverless Framework.

---

### Google Cloud

#### Using Cloud Run

```bash
# Set project
gcloud config set project your-project-id

# Build and push to Artifact Registry
gcloud artifacts repositories create pybotchi-repo --repository-format=docker
gcloud auth configure-docker us-central1-docker.pkg.dev

docker build -t us-central1-docker.pkg.dev/your-project-id/pybotchi-repo/pybotchi-agent:latest .
docker push us-central1-docker.pkg.dev/your-project-id/pybotchi-repo/pybotchi-agent:latest

# Deploy to Cloud Run
gcloud run deploy pybotchi-agent \
  --image us-central1-docker.pkg.dev/your-project-id/pybotchi-repo/pybotchi-agent:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --port 8000 \
  --memory 512Mi \
  --set-env-vars "JWT_SECRET_KEY=your-secret,JWT_SECRET_KEY=your-secret"
```

#### Using Compute Engine

```bash
# Similar to EC2 setup, SSH into instance and follow Linux deployment steps
```

---

### Azure

#### Using Azure App Service

```bash
# Login to Azure
az login

# Create App Service plan
az appservice plan create \
  --name pybotchi-plan \
  --resource-group your-resource-group \
  --sku B1 \
  --is-linux

# Create web app
az webapp create \
  --name pybotchi-agent \
  --resource-group your-resource-group \
  --plan pybotchi-plan \
  --runtime "PYTHON|3.12" \
  --deployment-local-git

# Configure app settings
az webapp config appsettings set \
  --resource-group your-resource-group \
  --name pybotchi-agent \
  --settings \
    JWT_SECRET_KEY=your-secret \
    AZURE_OPENAI_API_KEY=your-key \
    AZURE_OPENAI_API_BASE=your-endpoint \
    SCM_DO_BUILD_DURING_DEPLOYMENT=true

# Deploy via Git
git remote add azure https://your-user@pybotchi-agent.scm.azurewebsites.net/pybotchi-agent.git
git push azure main
```

#### Using Azure Container Instances

```bash
# Create Azure Container Registry
az acr create --resource-group your-group --name pybotchiacr --sku Basic

# Build and push
az acr build --registry pybotchiacr --image pybotchi-agent:latest .

# Deploy container
az container create \
  --resource-group your-group \
  --name pybotchi-agent \
  --image pybotchiacr.azurecr.io/pybotchi-agent:latest \
  --dns-name-label pybotchi-agent \
  --ports 8000 \
  --environment-variables \
    JWT_SECRET_KEY=your-secret \
    AZURE_OPENAI_API_KEY=your-key
```

---

### Heroku

```bash
# Install Heroku CLI
# brew install heroku/brew/heroku  # macOS

# Login
heroku login

# Create app
heroku create pybotchi-agent

# Set buildpacks
heroku buildpacks:set heroku/python
heroku buildpacks:add heroku/nodejs  # If using Node dependencies

# Set environment variables
heroku config:set JWT_SECRET_KEY=your-secret
heroku config:set AZURE_OPENAI_API_KEY=your-key
heroku config:set AZURE_OPENAI_API_BASE=your-endpoint
heroku config:set AZURE_OPENAI_DEPLOYMENT_NAME=your-deployment
heroku config:set AZURE_OPENAI_API_VERSION=2024-01-01

# Add Procfile
echo "web: uvicorn app:app --host 0.0.0.0 --port \$PORT" > Procfile
git add Procfile
git commit -m "Add Procfile"

# Deploy
git push heroku main

# Check logs
heroku logs --tail
```

---

### Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize project
railway init
# Follow prompts to link to GitHub repo

# Add environment variables
railway variables set JWT_SECRET_KEY=your-secret
railway variables set AZURE_OPENAI_API_KEY=your-key
railway variables set AZURE_OPENAI_API_BASE=your-endpoint
railway variables set AZURE_OPENAI_DEPLOYMENT_NAME=your-deployment
railway variables set AZURE_OPENAI_API_VERSION=2024-01-01

# Deploy
railway up

# Get URL
railway domain
```

Or use Railway's web dashboard to connect your GitHub repo and configure environment variables.

---

### Render

1. Go to [render.com](https://render.com) and sign up
2. Connect your GitHub repository
3. Create a new Web Service
4. Configure:
   - **Root Directory**: (leave empty)
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port 10000`
   - **Plan**: Free tier available

5. Add Environment Variables:
   - `JWT_SECRET_KEY`
   - `AZURE_OPENAI_API_KEY`
   - `AZURE_OPENAI_API_BASE`
   - `AZURE_OPENAI_DEPLOYMENT_NAME`
   - `AZURE_OPENAI_API_VERSION`

6. Click "Create Web Service"

---

## Production Checklist

### Security

- [ ] Use strong `JWT_SECRET_KEY` (minimum 32 characters)
- [ ] Enable HTTPS on all cloud platforms
- [ ] Set up API rate limiting (already built-in)
- [ ] Configure CORS if needed
- [ ] Use environment variables for all secrets
- [ ] Enable request logging
- [ ] Set up authentication for admin endpoints

### Performance

- [ ] Enable response caching
- [ ] Configure session cleanup interval
- [ ] Set appropriate rate limits
- [ ] Use Redis for production (optional)
- [ ] Monitor memory usage
- [ ] Enable connection pooling

### Reliability

- [ ] Set up health check endpoint monitoring
- [ ] Configure automatic restarts
- [ ] Set up alerting for errors
- [ ] Implement graceful shutdown
- [ ] Configure log aggregation
- [ ] Set up backup for session data

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `JWT_SECRET_KEY` | Yes | Secret key for JWT tokens (min 32 chars) |
| `AZURE_OPENAI_API_KEY` | Yes | Azure OpenAI API key |
| `AZURE_OPENAI_API_BASE` | Yes | Azure OpenAI endpoint URL |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Yes | Model deployment name |
| `AZURE_OPENAI_API_VERSION` | Yes | API version (e.g., `2024-01-01`) |

### Generating a Secure Secret

```bash
# Generate a secure secret key
python3 -c "import secrets; print(secrets.token_hex(32))"
```

---

## Health Checks

The API includes a `/health` endpoint:

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "llm_configured": true,
  "active_sessions": 5,
  "version": "1.0.0"
}
```

### Cloud Health Check Configuration

- **Path**: `/health`
- **Expected Status**: `200`
- **Interval**: 30 seconds
- **Timeout**: 10 seconds

---

## Monitoring

### Application Metrics

```bash
# Get global analytics
curl http://localhost:8000/analytics/global

# Get session analytics
curl http://localhost:8000/analytics/session/{session_id}

# Get recent metrics
curl http://localhost:8000/analytics/metrics?limit=50
```

### Cache Statistics

```bash
# Get cache stats
curl http://localhost:8000/cache/stats
```

---

## Troubleshooting

### Application Won't Start

1. Check `.env` file exists with all required variables
2. Verify Azure OpenAI credentials are correct
3. Check port 8000 is not in use
4. Review logs for specific errors

### LLM Connection Failed

1. Verify `AZURE_OPENAI_API_KEY` is correct
2. Check `AZURE_OPENAI_API_BASE` matches Azure portal
3. Ensure deployment name matches exactly
4. Verify API version is valid

### Memory Issues

1. Reduce session timeout
2. Clear old sessions manually
3. Add swap space
4. Scale to larger instance

### Deployment Issues

#### Heroku

```bash
# Check build logs
heroku builds

# Check release logs
heroku releases

# Restart app
heroku restart
```

#### Docker

```bash
# Check container logs
docker logs pybotchi-agent

# Rebuild without cache
docker-compose build --no-cache
```

#### Cloud Run

```bash
# Check logs
gcloud run services logs read pybotchi-agent --region us-central1

# Check revisions
gcloud run revisions list --service pybotchi-agent
```

---

## License

Apache 2.0
