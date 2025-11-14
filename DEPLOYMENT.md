# Deployment Guide

This guide covers deploying the HyperOne Retail Intelligence Dashboard to various platforms.

## 📋 Prerequisites

- Python 3.8 or higher
- Git
- Your data file (Excel format)
- Dependencies from `requirements.txt`

## 🖥️ Local Deployment

### 1. Basic Setup

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/Hyper_one.git
cd Hyper_one

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Add your data file
# Place Excel file in data/ directory

# Run dashboard
streamlit run src/dashboard_app.py
```

### 2. Configuration

Create a `.streamlit/config.toml` file for custom Streamlit configuration:

```toml
[server]
port = 8501
address = "localhost"

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#FF4B4B"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F2F6"
textColor = "#262730"
font = "sans serif"
```

## ☁️ Cloud Deployment

### Streamlit Community Cloud

1. **Push to GitHub:**
   ```bash
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy on Streamlit Cloud:**
   - Visit [share.streamlit.io](https://share.streamlit.io)
   - Sign in with GitHub
   - Click "New app"
   - Select your repository and branch
   - Set main file path: `src/dashboard_app.py`
   - Add your data file via secrets or file upload

3. **Configure Secrets:**
   Add sensitive data in Streamlit Cloud dashboard under "Advanced settings" → "Secrets"

### Docker Deployment

Create a `Dockerfile`:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose Streamlit port
EXPOSE 8501

# Run application
CMD ["streamlit", "run", "src/dashboard_app.py", "--server.address", "0.0.0.0"]
```

Create a `docker-compose.yml`:

```yaml
version: '3.8'

services:
  streamlit:
    build: .
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data
      - ./outputs:/app/outputs
    environment:
      - PYTHONUNBUFFERED=1
```

Build and run:
```bash
docker-compose up --build
```

### Heroku Deployment

1. **Create `Procfile`:**
   ```
   web: streamlit run src/dashboard_app.py --server.port $PORT --server.address 0.0.0.0
   ```

2. **Create `runtime.txt`:**
   ```
   python-3.10.13
   ```

3. **Deploy:**
   ```bash
   heroku login
   heroku create your-app-name
   git push heroku main
   heroku open
   ```

### AWS EC2 Deployment

1. **Launch EC2 Instance:**
   - Choose Ubuntu Server AMI
   - Configure security group (allow port 8501)

2. **SSH into instance:**
   ```bash
   ssh -i your-key.pem ubuntu@your-instance-ip
   ```

3. **Setup:**
   ```bash
   sudo apt update
   sudo apt install python3-pip python3-venv git
   git clone https://github.com/YOUR_USERNAME/Hyper_one.git
   cd Hyper_one
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Run with systemd:**
   Create `/etc/systemd/system/streamlit.service`:
   ```ini
   [Unit]
   Description=Streamlit Dashboard
   After=network.target

   [Service]
   Type=simple
   User=ubuntu
   WorkingDirectory=/home/ubuntu/Hyper_one
   Environment="PATH=/home/ubuntu/Hyper_one/venv/bin"
   ExecStart=/home/ubuntu/Hyper_one/venv/bin/streamlit run src/dashboard_app.py

   [Install]
   WantedBy=multi-user.target
   ```

   Enable and start:
   ```bash
   sudo systemctl enable streamlit
   sudo systemctl start streamlit
   ```

## 🔒 Production Considerations

### Security

1. **Add Authentication:**
   - Use Streamlit Cloud authentication
   - Implement custom auth with `streamlit-authenticator`
   - Use reverse proxy (Nginx) with basic auth

2. **HTTPS:**
   - Use Let's Encrypt for SSL certificates
   - Configure reverse proxy (Nginx/Apache)

3. **Environment Variables:**
   - Never commit `.env` files
   - Use platform-specific secrets management

### Performance

1. **Caching:**
   - Use `@st.cache_data` for data loading
   - Cache Prophet models
   - Pre-generate reports

2. **Data Optimization:**
   - Compress large Excel files
   - Use Parquet format for better performance
   - Implement data pagination

3. **Monitoring:**
   - Add logging
   - Monitor resource usage
   - Set up alerts for errors

### Scaling

1. **Database Integration:**
   - Move from Excel to database (PostgreSQL, MySQL)
   - Use data warehouses for large datasets

2. **Load Balancing:**
   - Deploy multiple instances
   - Use load balancer (AWS ELB, Nginx)

3. **CDN:**
   - Serve static assets via CDN
   - Cache visualization images

## 🧪 Testing Deployment

Before production deployment:

1. **Test locally:**
   ```bash
   streamlit run src/dashboard_app.py
   ```

2. **Test in Docker:**
   ```bash
   docker-compose up
   ```

3. **Load testing:**
   - Use tools like Locust or Apache JMeter
   - Test with concurrent users

4. **Verify features:**
   - [ ] Dashboard loads correctly
   - [ ] All visualizations render
   - [ ] Filters work properly
   - [ ] Export functions work
   - [ ] Arabic text displays correctly

## 📊 Monitoring & Maintenance

1. **Logging:**
   - Check Streamlit logs regularly
   - Monitor error rates
   - Track performance metrics

2. **Updates:**
   - Keep dependencies updated
   - Monitor security advisories
   - Test updates in staging first

3. **Backups:**
   - Backup data files regularly
   - Version control all code
   - Document configuration changes

## 🆘 Troubleshooting

**Issue:** Port already in use
```bash
# Find process using port 8501
lsof -i :8501  # Linux/Mac
netstat -ano | findstr :8501  # Windows

# Kill process or use different port
streamlit run src/dashboard_app.py --server.port 8502
```

**Issue:** Module import errors
```bash
# Ensure you're in project root
cd /path/to/Hyper_one

# Verify Python path
python -c "import sys; print(sys.path)"

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

**Issue:** Arabic text not displaying
```bash
# Install required packages
pip install arabic-reshaper python-bidi

# Check font installation on system
```

## 📞 Support

For deployment issues:
1. Check logs first
2. Review this guide
3. Open an issue on GitHub
4. Contact the development team

