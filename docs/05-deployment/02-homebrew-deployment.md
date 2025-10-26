# Homebrew Deployment Guide

**Last Updated**: 2025-10-26
**Platform**: macOS or Linux with Homebrew

---

## Prerequisites

- Homebrew installed
- PostgreSQL 15 via Homebrew
- Redis via Homebrew
- Python 3.11
- LM Studio (optional)

---

## Deployment Steps

### 1. Install Services

```bash
brew install postgresql@15 redis
brew services start postgresql@15
brew services start redis
```

### 2. Create Database

```bash
createdb lugar
```

### 3. Install Lugar

```bash
git clone https://github.com/yourusername/lugar.git
cd lugar
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Configure

```bash
cp .env.example .env
# Edit .env with your settings
```

### 5. Run Migrations

```bash
alembic upgrade head
```

### 6. Start Services

**Terminal 1 - Scheduler**:
```bash
source venv/bin/activate
python -m src.scheduler
```

**Terminal 2 - Telegram Bot**:
```bash
source venv/bin/activate
python -m src.telegram.bot
```

**Terminal 3 - API (Optional)**:
```bash
source venv/bin/activate
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

---

## Process Management

### Using tmux

```bash
# Start tmux session
tmux new -s lugar

# Split windows
Ctrl+B then "    # Split horizontally
Ctrl+B then %    # Split vertically

# Run each service in a pane
```

### Using systemd (Linux)

Create service file: `/etc/systemd/system/lugar-scheduler.service`

```ini
[Unit]
Description=Lugar Scheduler
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=yourusername
WorkingDirectory=/path/to/lugar
ExecStart=/path/to/lugar/venv/bin/python -m src.scheduler
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable lugar-scheduler
sudo systemctl start lugar-scheduler
```

---

## Monitoring

```bash
# Check services
brew services list

# Check logs
tail -f logs/lugar.log

# Check process
ps aux | grep python
```

---

## Related Documentation

- [Homebrew Setup](../01-getting-started/02a-homebrew-setup.md)
