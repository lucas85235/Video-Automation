#!/bin/bash
# Video Automation - Run Script
# Starts all required services (Redis, Web Server, Celery Worker)

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🎬 Video Automation - Starting Services${NC}"
echo "========================================"

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ Arquivo .env não encontrado. Execute ./setup.sh primeiro.${NC}"
    exit 1
fi

# Check if venv exists
if [ ! -d ".venv" ]; then
    echo -e "${RED}❌ Ambiente virtual não encontrado. Execute ./setup.sh primeiro.${NC}"
    exit 1
fi

# Activate virtual environment
source .venv/bin/activate

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}🛑 Parando serviços...${NC}"
    
    # Kill Redis if we started it
    if [ ! -z "$REDIS_PID" ]; then
        kill $REDIS_PID 2>/dev/null || true
    fi
    
    # Kill Celery workers
    pkill -f "celery.*video_automation" 2>/dev/null || true
    
    # Kill Uvicorn
    pkill -f "uvicorn.*src.api.app" 2>/dev/null || true
    
    echo -e "${GREEN}✅ Serviços parados.${NC}"
    exit 0
}

trap cleanup SIGINT SIGTERM

# Check if Redis is running
if ! pgrep -x "redis-server" > /dev/null; then
    echo -e "${YELLOW}📦 Iniciando Redis...${NC}"
    redis-server --daemonize yes
    sleep 1
    REDIS_PID=$(pgrep -x "redis-server")
    echo -e "${GREEN}✅ Redis iniciado (PID: $REDIS_PID)${NC}"
else
    echo -e "${GREEN}✅ Redis já está rodando${NC}"
fi

# Start Celery worker in background
echo -e "${YELLOW}👷 Iniciando Celery Worker...${NC}"
python -m src.main worker &
CELERY_PID=$!
sleep 2

if ps -p $CELERY_PID > /dev/null; then
    echo -e "${GREEN}✅ Celery Worker iniciado (PID: $CELERY_PID)${NC}"
else
    echo -e "${RED}❌ Falha ao iniciar Celery Worker${NC}"
    cleanup
fi

# Start web server
echo -e "${YELLOW}🌐 Iniciando Web Server...${NC}"
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  🚀 Aplicação disponível em: http://localhost:8000${NC}"
echo -e "${GREEN}  📚 Documentação API: http://localhost:8000/docs  ${NC}"
echo -e "${GREEN}  ⏹️  Pressione CTRL+C para parar                  ${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════${NC}"
echo ""

python -m src.main server

# This line is reached when the server is stopped
cleanup
