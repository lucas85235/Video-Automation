# Video Automation 🎬

Aplicação de automação para geração de vídeos curtos (YouTube Shorts e TikTok) usando IA.

## Funcionalidades

- **Geração de Roteiros**: GPT-4 cria roteiros otimizados para vídeos virais
- **Geração de Imagens**: DALL-E 3 gera imagens verticais (9:16) de alta qualidade
- **Edição Automática**: MoviePy compõe vídeos com texto, música e transições
- **Orquestração**: Celery + Redis para processamento em fila
- **Interface Web**: Dashboard simples para criar e acompanhar projetos

## Instalação

### Requisitos
- Python 3.11+
- Redis
- FFmpeg

### Setup Local

```bash
# Clonar e entrar no diretório
cd Video-Automation

# Criar ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou: .venv\Scripts\activate  # Windows

# Instalar dependências
pip install -e .

# Configurar variáveis de ambiente
cp .env.example .env
# Editar .env e adicionar sua OPENAI_API_KEY
```

### Adicionar Assets (Opcional)

```bash
# Adicionar músicas de fundo
cp sua-musica.mp3 assets/music/

# Adicionar fontes
cp sua-fonte.ttf assets/fonts/
```

## Uso

### Via Interface Web

```bash
# Iniciar Redis (em outro terminal)
redis-server

# Iniciar servidor web
python -m src.main server

# Iniciar worker Celery (em outro terminal)
python -m src.main worker

# Acessar http://localhost:8000
```

### Via CLI (Modo Síncrono)

```bash
python -m src.main generate "5 curiosidades sobre o espaço" --duration 30
```

### Via Docker

```bash
# Subir todos os serviços
docker-compose up -d

# Acessar http://localhost:8000
```

## Estrutura do Projeto

```
Video-Automation/
├── src/
│   ├── api/              # FastAPI endpoints
│   ├── models/           # Pydantic models
│   ├── services/         # AI e video services
│   ├── workers/          # Celery tasks
│   ├── config.py         # Configurações
│   └── main.py           # CLI entry point
├── assets/
│   ├── music/            # Músicas de fundo
│   └── fonts/            # Fontes para texto
├── outputs/              # Vídeos gerados
├── templates/            # HTML templates
├── docker-compose.yml
└── pyproject.toml
```

## API Endpoints

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/api/projects` | Criar novo projeto |
| GET | `/api/projects` | Listar projetos |
| GET | `/api/projects/{id}` | Status do projeto |
| POST | `/api/projects/{id}/generate` | Iniciar geração |
| GET | `/api/projects/{id}/download` | Download do vídeo |

## Configuração

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `OPENAI_API_KEY` | Chave da API OpenAI | (obrigatório) |
| `REDIS_URL` | URL do Redis | `redis://localhost:6379/0` |
| `OUTPUT_DIR` | Diretório de saída | `./outputs` |
| `DEFAULT_VIDEO_DURATION` | Duração padrão | `30` |

## Licença

MIT
