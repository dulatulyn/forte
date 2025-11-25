# GitHub Actions CI/CD

## Quick Start

### 1. Add GitHub Secrets

Repository → Settings → Secrets → Actions → New repository secret

**Required secrets:**

```bash
SSH_HOST=20.123.45.67                    # Your Azure VM IP
SSH_USER=azureuser                       # SSH username
SSH_PRIVATE_KEY=<paste your private key> # Content of ~/.ssh/id_rsa

DATABASE_URL=postgresql+asyncpg://postgres:PASSWORD@localhost:5432/mini_bank
SECRET_KEY=<generate with: openssl rand -hex 32>
MY_ADMIN_SECRET=<your admin secret>

# Optional for email
SMTP_USER=your@gmail.com
SMTP_PASSWORD=<16-char App Password>
SMTP_FROM=your@gmail.com
```

### 2. Prepare Azure VM

```bash
# Connect to VM
ssh azureuser@YOUR_VM_IP

# Install dependencies
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git postgresql

# Setup PostgreSQL
sudo -u postgres psql
CREATE DATABASE mini_bank;
CREATE USER postgres WITH PASSWORD 'YOUR_PASSWORD';
GRANT ALL PRIVILEGES ON DATABASE mini_bank TO postgres;
\q

# Clone repo
cd ~
git clone https://github.com/YOUR_USERNAME/mini_bank.git
cd mini_bank/app

# Setup Python env
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Open firewall
sudo ufw allow 8081/tcp
sudo ufw allow 22/tcp
sudo ufw enable
```

### 3. Deploy

```bash
# Push to prod branch triggers auto-deploy
git checkout prod
git merge main
git push origin prod
```

Watch deployment at: Repository → Actions

## Workflows

### `deploy.yml` - Production Deployment
- **Trigger:** Push to `prod` branch
- **Actions:**
  - SSH to Azure VM
  - Pull latest code
  - Install dependencies
  - Update .env with secrets
  - Restart application
  - Verify health

### `test.yml` - CI Tests
- **Trigger:** Push to `main`, `dev` or PR to `main`, `prod`
- **Actions:**
  - Run tests with PostgreSQL
  - Code linting

## Manual Deployment

```bash
ssh azureuser@YOUR_VM_IP
cd ~/mini_bank/app
./deploy.sh
```

## Monitoring

```bash
# View logs
ssh azureuser@YOUR_VM_IP
tail -f ~/mini_bank/app/app.log

# Check status
curl http://YOUR_VM_IP:8081/
```
