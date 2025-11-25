# Deployment Guide

## GitHub Actions Setup

### Required GitHub Secrets

Go to your GitHub repository → Settings → Secrets and variables → Actions → New repository secret

Add the following secrets:

#### SSH Configuration
- `SSH_HOST` - Azure VM IP address or hostname (e.g., `20.123.45.67`)
- `SSH_USER` - SSH username (e.g., `azureuser`)
- `SSH_PRIVATE_KEY` - Your SSH private key content (entire content of `~/.ssh/id_rsa`)

#### Application Configuration
- `DATABASE_URL` - PostgreSQL connection string:
  ```
  postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/mini_bank
  ```
- `SECRET_KEY` - JWT secret key (generate with: `openssl rand -hex 32`)
- `MY_ADMIN_SECRET` - Admin panel secret password

#### Email Configuration (Optional)
- `SMTP_USER` - Gmail address (e.g., `youremail@gmail.com`)
- `SMTP_PASSWORD` - Gmail App Password (16-character code from Google)
- `SMTP_FROM` - From email address

### Azure VM Setup

1. **Connect to your Azure VM:**
   ```bash
   ssh azureuser@YOUR_VM_IP
   ```

2. **Install prerequisites:**
   ```bash
   sudo apt update
   sudo apt install -y python3 python3-pip python3-venv git postgresql postgresql-contrib
   ```

3. **Setup PostgreSQL:**
   ```bash
   sudo -u postgres psql
   CREATE DATABASE mini_bank;
   CREATE USER postgres WITH PASSWORD 'YOUR_PASSWORD';
   GRANT ALL PRIVILEGES ON DATABASE mini_bank TO postgres;
   \q
   ```

4. **Clone repository:**
   ```bash
   cd ~
   git clone https://github.com/YOUR_USERNAME/mini_bank.git
   cd mini_bank/app
   ```

5. **Create Python virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

6. **Setup firewall:**
   ```bash
   sudo ufw allow 8081/tcp
   sudo ufw allow 22/tcp
   sudo ufw enable
   ```

7. **Add SSH key to VM:**
   ```bash
   mkdir -p ~/.ssh
   nano ~/.ssh/authorized_keys
   # Paste your public key, save and exit
   chmod 700 ~/.ssh
   chmod 600 ~/.ssh/authorized_keys
   ```

### Deployment Process

1. **Push to prod branch:**
   ```bash
   git checkout prod
   git merge main
   git push origin prod
   ```

2. **GitHub Actions will automatically:**
   - Connect to your Azure VM via SSH
   - Stop the existing application
   - Pull latest code from prod branch
   - Install/update dependencies
   - Update .env file with secrets
   - Start the application
   - Verify it's running

3. **Monitor deployment:**
   - Go to GitHub repository → Actions tab
   - Click on the latest workflow run
   - Watch the deployment logs in real-time

### Manual Deployment

If you need to deploy manually:

```bash
ssh azureuser@YOUR_VM_IP
cd ~/mini_bank/app
./deploy.sh
```

### Monitoring

**View application logs:**
```bash
ssh azureuser@YOUR_VM_IP
tail -f ~/mini_bank/app/app.log
```

**Check application status:**
```bash
curl http://YOUR_VM_IP:8081/
```

**Restart application:**
```bash
ssh azureuser@YOUR_VM_IP
cd ~/mini_bank/app
pkill -f "python main.py"
nohup venv/bin/python main.py > app.log 2>&1 &
```

### Using systemd Service (Recommended)

Create a systemd service for automatic restart:

```bash
sudo nano /etc/systemd/system/minibank.service
```

```ini
[Unit]
Description=Mini Bank API
After=network.target postgresql.service

[Service]
Type=simple
User=azureuser
WorkingDirectory=/home/azureuser/mini_bank/app
Environment="PATH=/home/azureuser/mini_bank/app/venv/bin"
ExecStart=/home/azureuser/mini_bank/app/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable minibank
sudo systemctl start minibank
sudo systemctl status minibank
```

View logs:
```bash
sudo journalctl -u minibank -f
```

Update GitHub Actions workflow to use systemd:
```yaml
script: |
  cd /home/${{ secrets.SSH_USER }}/mini_bank/app
  git pull origin prod
  source venv/bin/activate
  pip install -r requirements.txt
  sudo systemctl restart minibank
  sleep 5
  sudo systemctl status minibank
```

### Troubleshooting

**Deployment fails:**
- Check GitHub Actions logs for specific error
- Verify all secrets are set correctly
- Ensure SSH key has proper permissions on VM

**Application won't start:**
- Check logs: `tail -f ~/mini_bank/app/app.log`
- Verify PostgreSQL is running: `sudo systemctl status postgresql`
- Test database connection: `psql -U postgres -d mini_bank`

**Port 8081 not accessible:**
- Check firewall: `sudo ufw status`
- Verify Azure Network Security Group allows port 8081
- Check if app is running: `netstat -tulpn | grep 8081`

### Rollback

If deployment breaks production:

```bash
ssh azureuser@YOUR_VM_IP
cd ~/mini_bank/app
git log --oneline
git checkout <previous_commit_hash>
./deploy.sh
```
