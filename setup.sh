#!/bin/bash
# Video Automation - Setup Script
# Run this script once to set up the development environment

set -e

echo "🎬 Video Automation - Setup"
echo "=========================="

# Check Python version
PYTHON_CMD=""
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "❌ Python não encontrado. Instale Python 3.10+ primeiro."
    exit 1
fi

PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "✅ Python encontrado: $PYTHON_VERSION"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "📦 Criando ambiente virtual..."
    $PYTHON_CMD -m venv .venv
else
    echo "✅ Ambiente virtual já existe"
fi

# Activate virtual environment
echo "🔄 Ativando ambiente virtual..."
source .venv/bin/activate

# Install dependencies
echo "📥 Instalando dependências..."
pip install --upgrade pip
pip install -e .

# Create .env from example if not exists
if [ ! -f ".env" ]; then
    echo "📝 Criando arquivo .env..."
    cp .env.example .env
    echo "⚠️  IMPORTANTE: Edite o arquivo .env e adicione sua OPENAI_API_KEY"
else
    echo "✅ Arquivo .env já existe"
fi

# Create asset directories
echo "📁 Criando diretórios de assets..."
mkdir -p assets/music
mkdir -p assets/fonts
mkdir -p outputs

# Check for Redis
if command -v redis-server &> /dev/null; then
    echo "✅ Redis encontrado"
else
    echo "⚠️  Redis não encontrado. Instale com: sudo apt install redis-server"
fi

# Check for FFmpeg
if command -v ffmpeg &> /dev/null; then
    echo "✅ FFmpeg encontrado"
else
    echo "⚠️  FFmpeg não encontrado. Instale com: sudo apt install ffmpeg"
fi

echo ""
echo "✅ Setup concluído!"
echo ""
echo "📌 Próximos passos:"
echo "   1. Edite .env e adicione sua OPENAI_API_KEY"
echo "   2. Adicione músicas em assets/music/ (opcional)"
echo "   3. Adicione fontes em assets/fonts/ (opcional)"
echo "   4. Execute: ./run.sh"
