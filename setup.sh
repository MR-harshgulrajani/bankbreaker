#!/bin/bash
# BankBreaker — One command setup

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${CYAN}"
echo "╔══════════════════════════════════════════════╗"
echo "║   BankBreaker — Auto Setup                  ║"
echo "╚══════════════════════════════════════════════╝"
echo -e "${NC}"

cd "$(dirname "$0")"

echo -e "${YELLOW}[1/3] Starting all containers...${NC}"
docker compose down 2>/dev/null
docker compose up -d --build

echo -e "${YELLOW}[2/3] Waiting for app to be ready...${NC}"
for i in {1..20}; do
  if curl -sf http://localhost:5000/health > /dev/null 2>&1; then
    echo -e "${GREEN}      App: READY${NC}"
    break
  fi
  echo -n "."
  sleep 3
done

echo -e "${YELLOW}[3/3] Making scripts executable...${NC}"
chmod +x scripts/attack.sh

echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║              BANKBREAKER RUNNING                        ║${NC}"
echo -e "${CYAN}╠══════════════════════════════════════════════════════════╣${NC}"
echo -e "${CYAN}║  Dashboard:   http://localhost:8080                     ║${NC}"
echo -e "${CYAN}║  API:         http://localhost:5000                     ║${NC}"
echo -e "${CYAN}╠══════════════════════════════════════════════════════════╣${NC}"
echo -e "${CYAN}║  Test users:                                            ║${NC}"
echo -e "${CYAN}║    john_doe / password123                               ║${NC}"
echo -e "${CYAN}║    admin / admin123                                     ║${NC}"
echo -e "${CYAN}╠══════════════════════════════════════════════════════════╣${NC}"
echo -e "${CYAN}║  Run VAPT attacks:  bash scripts/attack.sh              ║${NC}"
echo -e "${CYAN}╚══════════════════════════════════════════════════════════╝${NC}"
