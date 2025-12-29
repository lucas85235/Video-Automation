#!/bin/bash
# Video Automation - Test Script
# Runs all tests with coverage report

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "🧪 Video Automation - Running Tests"
echo "===================================="

# Check if venv exists
if [ ! -d ".venv" ]; then
    echo "❌ Ambiente virtual não encontrado. Execute ./setup.sh primeiro."
    exit 1
fi

# Activate virtual environment
source .venv/bin/activate

# Install test dependencies
echo "📦 Instalando dependências de teste..."
pip install pytest pytest-asyncio pytest-cov -q

# Run tests
echo ""
echo "🔬 Executando testes..."
echo ""

python -m pytest tests/ -v --tb=short --cov=src --cov-report=term-missing

echo ""
echo "✅ Testes concluídos!"
