# Vulnerable File Sharing Platform - Lab Setup & Deployment Guide

## Project Overview

This document provides complete instructions for deploying the **Vulnerable File Sharing Platform** as a complete penetration testing lab environment on Proxmox. This lab is designed for cybersecurity students and professionals to practice real-world hacking and defense techniques in a fully isolated, offline environment.

**Lab Architecture:**
- **Proxmox Hypervisor** - Virtualization platform
- **Isolated LAN Network** - Complete network isolation (no internet access)
- **Kali Linux VM** - Attacker/Penetration Testing Machine
- **Ubuntu Server VM** - Docker Host running the vulnerable application
- **Docker Containers** - Frontend, Backend API, and PostgreSQL Database

---

## Lab Architecture Overview

### High-Level Diagram
```
┌─────────────────────────────────────────────────────────────────┐
│                    PROXMOX HYPERVISOR                           │
└─────────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┴─────────────────────┐
        │                                           │
┌───────▼──────────┐                      ┌────────▼──────────┐
│  Kali Linux VM   │                      │ Ubuntu Server VM  │
│  (Attack Mach.)  │◄────── LAN ────────►│  (Docker Host)    │
│                  │    192.168.1.0/24   │                   │
└──────────────────┘                      └────────┬──────────┘
                                                   │
                                        ┌──────────▼──────────┐
                                        │  Docker Network     │
                                        │  172.17.0.0/16     │
                                        │                    │
                                        │ ┌────────────────┐ │
                                        │ │   Frontend     │ │
                                        │ │ Jinja2/Boostrap│ │
                                        │ └────────────────┘ │
                                        │                    │
                                        │ ┌────────────────┐ │
                                        │ │  Backend API   │ │
                                        │ │ FastAPI/PyJWT  │ │
                                        │ └────────────────┘ │
                                        │                    │
                                        │ ┌────────────────┐ │
                                        │ │   PostgreSQL   │ │
                                        │ │    Database    │ │
                                        │ └────────────────┘ │
                                        └────────────────────┘
```

### Network Isolation

```
PROXMOX HYPERVISOR
│
├── vmbr0 (Host Network - Connected to External Network)
│
└── vmbr1 (Isolated Lab Network - NO External Connectivity)
    │
    ├── Kali Linux    (192.168.1.10)
    └── Ubuntu Server (192.168.1.20)
        └── Docker    (172.17.0.0/16 - Internal Docker network)
```

**Security:** Complete network isolation ensures no accidental exposure to the internet.

---

## Prerequisites

### Minimum Hardware Requirements

| Component | Requirement |
|-----------|-------------|
| CPU | 4+ cores (virtualization capable) |
| RAM | 8GB minimum (16GB recommended) |
| Storage | 100GB free space |
| Network | At least 2 NICs (1 for host, 1 for lab) |
| Internet | Only needed for initial ISO downloads |

### ISO Files Needed

1. **Proxmox VE ISO** (or already installed)
   - Download from: https://www.proxmox.com/en/downloads

2. **Ubuntu Server 22.04 LTS ISO**
   - Download from: https://releases.ubuntu.com/22.04/

3. **Kali Linux ISO**
   - Download from: https://www.kali.org/get-kali/

### Network Requirements

- **Primary Network (vmbr0)**: Connected to your infrastructure
- **Lab Network (vmbr1)**: Isolated, NO internet access
- **IP Range for Lab**: 192.168.1.0/24 (suggested)

---

## Step-by-Step Lab Setup

### Phase 1: Proxmox Configuration (15 minutes)

#### Step 1.1: Create Isolated Network Bridge

Access Proxmox Shell and create a second bridge:

```bash
# SSH into Proxmox
ssh root@proxmox-ip

# Edit network config
nano /etc/network/interfaces

# Add isolated bridge (NO gateway, NO internet):
auto vmbr1
iface vmbr1 inet static
    address 192.168.1.1
    netmask 255.255.255.0
    bridge_ports none
    bridge_stp off
    bridge_fd 0

# Apply changes
systemctl restart networking
```

#### Step 1.2: Verify Network Bridge

```bash
# Check bridges are created
ip addr show | grep vmbr

# Expected output:
# vmbr0: Connected to external network
# vmbr1: 192.168.1.1/24 (isolated)
```

### Phase 2: Ubuntu Server VM Setup (30 minutes)

#### Step 2.1: Create Ubuntu VM in Proxmox

**Proxmox Web UI:**
1. Click "Create VM"
2. Name: `UbuntuDockerHost`
3. Node: Select your Proxmox node
4. OS: Linux / Ubuntu 22.04
5. Disks: 30GB
6. CPU: 2 cores
7. RAM: 4GB
8. Network: vmbr1 (Isolated network)

#### Step 2.2: Install Ubuntu Server

**Boot from Ubuntu Server ISO:**
```
Installation steps:
1. Language: English
2. Keyboard: Your language
3. Network: DHCP or static 192.168.1.20/24
4. Disk: Use entire disk (safe in VM)
5. Username: ubuntu
6. Password: ubuntu (change later!)
7. OpenSSH: Yes
8. Snap: Standard
```

#### Step 2.3: Post-Installation Configuration

```bash
# SSH into Ubuntu VM
ssh ubuntu@192.168.1.20

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
sudo apt install -y docker.io docker-compose

# Add user to docker group
sudo usermod -aG docker ubuntu

# Install PostgreSQL client (for testing)
sudo apt install -y postgresql-client

# Verify Docker installation
docker --version
docker-compose --version

# Enable Docker daemon on boot
sudo systemctl enable docker
```

### Phase 3: Kali Linux VM Setup (30 minutes)

#### Step 3.1: Create Kali VM in Proxmox

**Proxmox Web UI:**
1. Click "Create VM"
2. Name: `KaliAttackMachine`
3. OS: Linux / Kali
4. Disks: 50GB (for tools)
5. CPU: 2 cores
6. RAM: 4GB
7. Network: vmbr1 (Isolated network)

#### Step 3.2: Install Kali Linux

Boot from Kali ISO and complete installation:
```
1. Standard Kali setup
2. Network: DHCP or static 192.168.1.10/24
3. Username: kali
4. Hostname: kali-attack
```

#### Step 3.3: Install Penetration Testing Tools

```bash
# SSH into Kali
ssh kali@192.168.1.10

# Update package manager
sudo apt update && sudo apt upgrade -y

# Install essential tools
sudo apt install -y \
    burpsuite \
    sqlmap \
    hashcat \
    john \
    hydra \
    curl \
    wget \
    nmap \
    git \
    python3-pip \
    jq

# Install Python exploit libraries
pip install requests pyjwt

# Verify installations
sqlmap --version
hashcat --version
burpsuite --version
```

### Phase 4: Deploy Vulnerable Web Application

#### Step 4.1: Prepare Application Files

On Ubuntu Docker Host:

```bash
# Create application directory
mkdir -p /opt/vulnerable-app
cd /opt/vulnerable-app

# Clone or copy the vulnerable app files
# (Transfer your app files here)
# This includes:
# - main.py
# - backend/ directory
# - templates/ directory
# - static/ directory
# - seed_data.py
# - requirements.txt

# Verify files
ls -la
```

#### Step 4.2: Create Docker Compose Configuration

Create `/opt/vulnerable-app/docker-compose.yml`:

```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: vulnapp
      POSTGRES_PASSWORD: vulnapp123
      POSTGRES_DB: vulnapp
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - lab_network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U vulnapp"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: .
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql://vulnapp:vulnapp123@db:5432/vulnapp
    ports:
      - "5000:5000"
    depends_on:
      db:
        condition: service_healthy
    networks:
      - lab_network
    volumes:
      - ./uploads:/app/uploads

networks:
  lab_network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.17.0.0/16

volumes:
  postgres_data:
```

#### Step 4.3: Create Dockerfile

Create `/opt/vulnerable-app/Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy application
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Create uploads directory
RUN mkdir -p uploads

# Seed database and start app
CMD ["sh", "-c", "python seed_data.py && uvicorn main:app --host 0.0.0.0 --port 5000"]
```

#### Step 4.4: Create Requirements File

Ensure `/opt/vulnerable-app/requirements.txt` contains:

```
fastapi==0.104.1
uvicorn==0.24.0
pyjwt==2.8.1
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
python-multipart==0.0.6
jinja2==3.1.2
passlib==1.7.4
python-dotenv==1.0.0
```

#### Step 4.5: Deploy with Docker Compose

```bash
# Navigate to app directory
cd /opt/vulnerable-app

# Build and start containers
docker-compose up -d

# Verify containers are running
docker-compose ps

# Expected output:
# STATUS: Up X seconds

# Check logs
docker-compose logs -f backend

# Wait for database initialization (30-60 seconds)
# Once you see "Application startup complete"
```

#### Step 4.6: Verify Deployment

```bash
# From Ubuntu host
curl http://localhost:5000

# From Kali machine
curl http://192.168.1.20:5000

# Expected response: HTML of home page
```

---

## Lab Verification Checklist

```
├── [ ] Proxmox hypervisor running
├── [ ] vmbr1 (isolated network) created and configured
├── [ ] Ubuntu Server VM running on 192.168.1.20
├── [ ] Kali Linux VM running on 192.168.1.10
├── [ ] Docker installed and running on Ubuntu
├── [ ] Application containers started (docker-compose ps)
├── [ ] PostgreSQL database initialized and seeded
├── [ ] Access to http://192.168.1.20:5000 from Kali
├── [ ] Can login with admin/admin123 credentials
├── [ ] Network isolation verified (no internet from VMs)
└── [ ] All tools installed on Kali Linux
```

---

## Network Configuration Reference

### Ubuntu Server Network

```bash
# View network config
ip addr show

# Expected:
# eth0: 192.168.1.20/24 (lab network)
# docker0: 172.17.0.1/16 (Docker network)
```

### Docker Container IPs

```bash
# View container IPs
docker network inspect lab_network

# Expected:
# db: 172.17.0.2
# backend: 172.17.0.3
```

### Verify Network Isolation

From Kali machine:
```bash
# This should work (lab network)
ping 192.168.1.20

# This should FAIL (no internet)
ping 8.8.8.8

# This should work (lab network DNS shouldn't exist)
nslookup google.com
```

---

## Running Penetration Tests

### From Kali Attack Machine

#### Test 1: Basic Connectivity

```bash
# SSH into Kali
ssh kali@192.168.1.10

# Verify access to vulnerable app
curl http://192.168.1.20:5000

# Verify API access
curl http://192.168.1.20:5000/api/search/?query=test
```

#### Test 2: SQL Injection

```bash
# SQL injection in search endpoint
curl "http://192.168.1.20:5000/api/search/?query=' OR '1'='1"

# Extract user credentials
curl "http://192.168.1.20:5000/api/search/?query=' UNION SELECT id, username, password, email FROM users--"
```

#### Test 3: Brute Force Login

```bash
# Using Hydra for brute force
hydra -l admin -P /usr/share/wordlists/rockyou.txt \
  192.168.1.20 http-post-form \
  "/api/auth/login:{\"username\":\"\^USER\^\",\"password\":\"\^PASS\^\"}:Invalid"
```

#### Test 4: Password Hash Cracking

```bash
# Using Hashcat to crack MD5 hashes
hashcat -m 0 -a 3 hash.txt /usr/share/wordlists/rockyou.txt

# Or online at crackstation.net (if you export hashes)
```

---

## Lab Management Commands

### Docker Management

```bash
# View running containers
docker-compose ps

# View container logs
docker-compose logs backend
docker-compose logs db

# Stop all containers
docker-compose down

# Restart containers
docker-compose restart

# Rebuild application (if code changes)
docker-compose up -d --build

# Remove all data (reset lab)
docker-compose down -v
```

### Database Management

```bash
# Access PostgreSQL directly
docker-compose exec db psql -U vulnapp -d vulnapp

# Common SQL commands once inside PostgreSQL:
SELECT * FROM users;
SELECT * FROM files;
SELECT * FROM comments;
\dt (list all tables)
\q (quit)
```

### VM Management (From Proxmox)

```bash
# Stop Ubuntu VM
qm stop <vm-id>

# Start Ubuntu VM
qm start <vm-id>

# Create snapshot before testing
qm snapshot <vm-id> "Before-SQL-Injection-Test"

# Restore from snapshot
qm rollback <vm-id> "Before-SQL-Injection-Test"

# List snapshots
qm listsnapshot <vm-id>
```

---

## Troubleshooting Guide

### Problem: Containers Won't Start

```bash
# Check Docker daemon
sudo systemctl status docker

# View container logs for errors
docker-compose logs

# Common fixes:
docker-compose down
docker system prune -a
docker-compose up -d --build
```

### Problem: Database Connection Error

```bash
# Verify PostgreSQL is running
docker-compose ps db

# Check database logs
docker-compose logs db

# Reinitialize database
docker-compose exec backend python seed_data.py
```

### Problem: Can't Access from Kali

```bash
# From Kali, verify network connectivity
ping 192.168.1.20

# Check if port 5000 is listening
nmap -p 5000 192.168.1.20

# Should show: 5000/tcp open

# If not, check Ubuntu firewall
sudo ufw status
# If enabled, allow port:
# sudo ufw allow 5000
```

### Problem: Network Isolation Issues

```bash
# Verify vmbr1 has NO gateway
ip route

# Should NOT show default route via vmbr1
# Only static routes within 192.168.1.0/24

# Fix if needed (on Proxmox):
nano /etc/network/interfaces
# Ensure vmbr1 has NO gateway line
```

---

## Security & Best Practices

### Lab Isolation Guidelines

✅ **DO:**
- Keep lab completely offline
- Use VM snapshots before major tests
- Disable unnecessary services on VMs
- Monitor resource usage
- Document findings

❌ **DON'T:**
- Connect lab VMs to internet
- Use production passwords
- Store real data in lab
- Share lab access without supervision
- Leave VMs running when not in use

### Snapshot Strategy

```bash
# Create baseline snapshot after setup
qm snapshot kali "Baseline-Clean"
qm snapshot ubuntu "Baseline-Clean"

# Before testing each vulnerability
qm snapshot ubuntu "Before-SQLi-Testing"

# Quickly revert after each test
qm rollback ubuntu "Before-SQLi-Testing"
```

### Resource Monitoring

```bash
# Monitor container resource usage
docker stats

# Monitor system resources
top
free -h
df -h

# Stop containers if running low on resources
docker-compose down
```

---

## Testing Scenarios

### Scenario 1: Basic Exploitation Path (1 hour)

1. Reconnaissance: Map all endpoints
2. SQL Injection: Extract user credentials
3. Password Cracking: Crack MD5 hashes
4. JWT Forging: Create admin token
5. Admin Access: Access restricted endpoints

### Scenario 2: Complete Compromise (2 hours)

1. SQL Injection to extract credentials
2. Crack passwords for different accounts
3. Upload malicious files
4. Store XSS payloads
5. Escalate privileges
6. Access sensitive files via path traversal
7. Establish persistent access

### Scenario 3: Incident Response (1.5 hours)

1. Given a compromised account
2. Trace attack path through logs
3. Identify all vulnerable endpoints exploited
4. Determine data exposure
5. Document remediation steps
6. Test patches

---

## Lab Shutdown & Maintenance

### Daily Shutdown

```bash
# From Ubuntu host
cd /opt/vulnerable-app
docker-compose down

# From Proxmox
qm stop <ubuntu-vm-id>
qm stop <kali-vm-id>
```

### Weekly Maintenance

```bash
# Clean up unused Docker images
docker image prune -a

# Check disk space
df -h

# Review and clean logs
docker system prune
```

### Lab Reset

```bash
# Complete reset to baseline
docker-compose down -v

# Recreate everything
docker-compose up -d --build

# Reseed database
docker-compose exec backend python seed_data.py

# Verify
curl http://localhost:5000/api/auth/login
```

---

## Performance Tuning

### If Lab Runs Slow

```bash
# Proxmox VM Resource Allocation
# Ubuntu: Increase to 6GB RAM, 4 cores if available
# Kali: Increase to 6GB RAM, 2 cores

# Docker Optimization
# Edit /etc/docker/daemon.json
{
  "storage-driver": "overlay2",
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  }
}

# Restart Docker
sudo systemctl restart docker
```

---

## Learning Outcomes

By completing this lab setup and exploitation scenarios, students will:

✅ Understand network security and isolation  
✅ Learn Docker containerization  
✅ Practice SQL injection exploitation  
✅ Master JWT token manipulation  
✅ Perform password cracking  
✅ Test access control vulnerabilities  
✅ Exploit file upload vulnerabilities  
✅ Practice privilege escalation  
✅ Understand defense mechanisms  
✅ Document findings professionally  

---

## Additional Resources

### Official Documentation
- [Proxmox VE Documentation](https://pve.proxmox.com/wiki/Main_Page)
- [Docker Documentation](https://docs.docker.com/)
- [Kali Linux Documentation](https://docs.kali.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

### Learning Resources
- [PortSwigger Web Security Academy](https://portswigger.net/web-security)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [HackTheBox](https://www.hackthebox.com/)
- [TryHackMe](https://tryhackme.com/)

### Tools Reference
- [Burp Suite Community](https://portswigger.net/burp/communitydownload)
- [SQLMap Documentation](http://sqlmap.org/)
- [Hashcat Wiki](https://hashcat.net/wiki/)
- [Hydra Documentation](https://github.com/vanhauser-thc/thc-hydra)

---

## Support & Troubleshooting

For issues:

1. Check Docker logs: `docker-compose logs`
2. Verify network connectivity: `ping`, `nslookup`
3. Review application logs: `docker-compose logs backend`
4. Check PostgreSQL: `docker-compose exec db psql`
5. Reset lab if necessary: `docker-compose down -v && docker-compose up -d --build`

---

## Legal Notice

This lab environment is for **educational purposes only**. 

**By using this lab, you agree to:**
- Use it in isolated, controlled environments only
- Not deploy to production systems
- Follow all applicable laws and regulations
- Only test systems you have permission to test
- Use knowledge responsibly and ethically

**Unauthorized access to computer systems is illegal.**

---

## License

This project is for educational use only. Use responsibly.

---

*Happy learning! This lab provides a complete, isolated environment for mastering web application security concepts.* 🔐
