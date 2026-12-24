<div align="center">

<img src="attached_assets/generated_images/NexaFiscal_AI_logo_design_2a3bf643.png" alt="NexaFiscal Logo" width="200"/>

# 📄 NexaFiscal

> **Extração inteligente, análise instantânea**

Sistema autônomo de agentes de IA para processamento e análise de documentos fiscais brasileiros (NFe, NFCe, SAT, CTe, NFSe).

</div>

---

> **Aviso de Segurança e Escopo (Protótipo Acadêmico — I2A2):**
> - **Autenticação da API:** todos os endpoints `/api/*` exigem o cabeçalho `X-API-Key` configurado via `NEXAFISCAL_API_KEY` (copie `.env.example` para `.env`).
> - **Provedor de IA ativo:** PDF, imagem e chat usam **Groq** ou **OpenRouter**, com a chave de cada usuário; arquivos XML são processados localmente, sem chave.
> - **Integração SEFAZ:** o armazenamento criptografado (AES-256-GCM com salt único por registro + PBKDF2 600k iterações) e a validação de certificados A1 estão implementados; a sincronização SOAP/manifestação com web services da SEFAZ permanece como *stub* em desenvolvimento.
> - **Instalação local:** utilize `uv sync` (as dependências são gerenciadas via `pyproject.toml` e `uv.lock`).

## 📜 Licença

**Este projeto está licenciado sob a [Licença MIT](LICENSE)** - permitindo uso livre, modificação e distribuição.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50+-FF4B4B.svg)](https://streamlit.io)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-00C9A7.svg)](https://github.com/langchain-ai/langgraph)

---

## ⚙️ Configuração Rápida (Teste em 2 Minutos)

O NexaFiscal carrega automaticamente o arquivo `.env` na raiz do projeto (Linux, macOS e Windows) e cria o banco de dados **SQLite** automaticamente na primeira execução.

### Variáveis de Ambiente (`.env`)

Copie `.env.example` para `.env` e configure:

| Variável de Ambiente | Obrigatória? | Observações |
|---------------------|--------------|-------------|
| `DATABASE_URL` | ✅ Padrão já pronto | Já vem configurado como `sqlite:///nexafiscal.db` no `.env.example` (para produção, use PostgreSQL) |
| `NEXAFISCAL_API_KEY` | ✅ Para API FastAPI | Defina uma chave aleatória forte (enviada automaticamente pelo frontend Streamlit no cabeçalho `X-API-Key`) |
| `GROQ_API_KEY` ou `OPENROUTER_API_KEY` | 🔄 Apenas PDF/imagem/chat | Preencha **uma** delas (veja abaixo). **Arquivos XML funcionam 100% offline sem chave!** |
| `AI_PROVIDER` | 🔄 Opcional | `groq` ou `openrouter`, se as duas chaves estiverem preenchidas (padrão: `groq`) |
| `GROQ_MODEL` / `OPENROUTER_MODEL` | 🔄 Opcional | Troca o modelo padrão; precisa aceitar imagem. No OpenRouter, separe por vírgula para definir reservas |
| `NEXAFISCAL_API_URL` | 🔄 Opcional | URL do backend FastAPI usada pelo Streamlit (padrão: `http://localhost:8000`) |
| `NEXAFISCAL_CORS_ORIGINS` | 🔄 Opcional | Origens permitidas separadas por vírgula (padrão: `http://localhost:5000,http://localhost:8501`) |
| `SEFAZ_CERT_MASTER_KEY` | 🔄 Opcional | Necessária apenas para cadastrar certificados A1 na aba SEFAZ (mín. 32 caracteres aleatórios) |

### Obter uma Chave de IA Gratuita *(opcional — somente para PDF, imagens e chat)*

Cada usuário usa a própria chave. Escolha **um** dos serviços:

| | Groq | OpenRouter |
|---|---|---|
| Onde criar a chave | [console.groq.com/keys](https://console.groq.com/keys) | [openrouter.ai/keys](https://openrouter.ai/keys) |
| Variável no `.env` | `GROQ_API_KEY` | `OPENROUTER_API_KEY` |
| Modelo padrão | `qwen/qwen3.8-27b` | `google/gemma-4-31b-it:free` (reserva: `google/gemma-4-26b-a4b-it:free`) |
| Limites gratuitos (dez/2026) | [8 mil tokens por minuto](https://console.groq.com/docs/rate-limits) | [50 chamadas por dia](https://openrouter.ai/pricing) |

Cada PDF ou imagem usa duas chamadas à IA. Depois de editar o `.env`, reinicie a aplicação.

> ⚠️ **Use somente notas fictícias.** O texto e a imagem são enviados ao serviço escolhido, e provedores de modelos gratuitos podem armazenar os dados ou usá-los em treinamento. No OpenRouter, pode ser preciso liberar os modelos gratuitos em [Privacy](https://openrouter.ai/settings/privacy).

**O modelo saiu do ar?** Os serviços desativam modelos de tempos em tempos. A mensagem de erro indica a variável a ajustar: escolha um modelo que aceite imagem ([Groq](https://console.groq.com/docs/vision) ou [OpenRouter](https://openrouter.ai/models?input_modalities=image)) e informe em `GROQ_MODEL` ou `OPENROUTER_MODEL`.

### 🧪 Arquivos de Teste Prontos
O repositório inclui uma nota fiscal XML 100% fictícia em `examples/nfe_exemplo_ficticio.xml` para você testar upload, extração, validação e dashboard imediatamente — **sem precisar de nota fiscal real nem de chave de IA**.

Para testar PDF e imagem (exige chave de IA), use `examples/nota_exemplo_ficticia.pdf` e `examples/nota_exemplo_ficticia.jpg`, também fictícios. A imagem exige ainda o Tesseract com o idioma português.

### 🚨 Solução de Problemas Comuns

| Problema | Solução |
|----------|---------|
| Erro `401` ou `503` nas abas Chat / Lote / SEFAZ | Confirme que `NEXAFISCAL_API_KEY` está preenchida no `.env` e que **ambos** os servidores (FastAPI e Streamlit) foram reiniciados |
| Erro `GROQ_API_KEY ou OPENROUTER_API_KEY não configurada` | Preencha uma das chaves no `.env` (ou teste com `examples/nfe_exemplo_ficticio.xml`, que não usa IA externa) |
| Erro `O modelo ... não está disponível` | Informe outro modelo em `GROQ_MODEL` ou `OPENROUTER_MODEL` no `.env` |
| Erro de conexão com `localhost:8000` | Verifique se o Terminal 1 (FastAPI/Uvicorn) está em execução |
| Erro de conexão com PostgreSQL | Deixe `DATABASE_URL=sqlite:///nexafiscal.db` no `.env` para testes locais sem precisar instalar PostgreSQL |

---

## 🎓 Projeto Acadêmico - I2A2

**NexaFiscal** é o projeto de conclusão do curso **I2A2 - Agentes Autônomos com Redes Generativas**, desenvolvido para demonstrar a aplicação prática de agentes autônomos de IA em um contexto real de negócios.

### 🎯 Alinhamento com os Temas do Curso

O projeto implementa os seguintes temas abordados no curso:

#### ✅ **Extração de Dados**
- Processamento de documentos fiscais em múltiplos formatos (XML, PDF, imagens)
- OCR avançado com **pytesseract** para reconhecimento de texto em documentos visuais
- NLP com modelos multimodais (**Groq ou OpenRouter**) para extração inteligente
- Extração automática de: emitente, destinatário, itens, valores e todos os impostos brasileiros
- Sistema configurável que se **adapta automaticamente a mudanças legais** (ex: implementação futura do IVA)

#### ✅ **Validação e Auditoria**
- Validação de CNPJ, CPF e chaves de acesso de NFe
- Verificação de consistência de dados fiscais
- Detecção de anomalias e inconsistências em valores
- Relatórios automáticos de compliance fiscal

#### ✅ **Classificação e Categorização**
- Agente de classificação que identifica automaticamente o tipo de documento
- Suporte a NFe, NFCe, SAT, CTe e NFSe
- Organização inteligente de documentos por tipo e período
- Sistema de batches para rastreamento de grupos de documentos

#### ✅ **Adaptação a Mudanças Legais**
- **Sistema de configuração dinâmica de impostos** (`config/tax_config.json`)
- Interface visual para adicionar novos impostos **sem modificar código**
- Preparado para implementação futura do IVA (CBS/IBS)
- Extração automática de CST (Código de Situação Tributária) para todos os impostos

#### ✅ **Ferramentas Gerenciais**
- Dashboard interativo com **Plotly** para visualização de dados
- Análise de impostos, tendências e compliance
- Relatórios personalizados por período e tipo de documento
- Chat inteligente com padrão Supervisor + Crítico para consultas em linguagem natural

---

## 🚀 Funcionalidades Principais

### 📤 **Upload e Processamento**
- Upload de documentos individuais ou em lote
- Suporte a XML, PDF, JPG, JPEG, PNG
- Processamento assíncrono com rastreamento de progresso
- Importação de tabelas (CSV/XLSX) com mapeamento inteligente de colunas via IA

### 🤖 **Sistema Modular de Agentes**
- **Agente de Classificação**: Identifica automaticamente o tipo de documento
- **Agente de Extração**: Extrai dados estruturados de XML e documentos visuais
- **Agente de Validação**: Valida CNPJ, CPF, chaves de acesso e consistência
- **Agente de Análise**: Gera insights fiscais e detecta anomalias
- **Agente de Integração**: Sincroniza com SEFAZ para manifestação e download de XMLs

### 📊 **Dashboard e Análises**
- Visão geral de documentos processados
- Análise detalhada de impostos (ICMS, IPI, PIS, COFINS, ISS)
- Gráficos interativos de tendências temporais
- Análise de itens mais frequentes
- Indicadores de compliance fiscal
- Filtros por lote, período e tipo de documento

### 🔐 **Integração SEFAZ**
- Gerenciamento seguro de certificados digitais A1
- Criptografia AES-256-GCM para certificados no banco de dados
- Consulta de documentos pendentes (NSU)
- Manifestação automática (Ciência da Operação, Confirmação, Desconhecimento, Operação não Realizada)
- Download automático de XMLs do portal

### ⚙️ **Configuração Dinâmica de Impostos**
- Interface visual para adicionar/editar impostos
- Sistema preparado para IVA e outras mudanças tributárias
- Extração automática de CST para compliance
- Backup automático de configurações

### 💬 **Chat Inteligente**
- Conversação em linguagem natural
- Padrão Supervisor + Crítico para validação de respostas
- Consultas sobre documentos, análises e sistema
- Escopo restrito ao contexto fiscal do projeto

### 📦 **Processamento em Lote**
- Upload e processamento de múltiplos documentos simultaneamente
- Sistema de filas com priorização
- Rastreamento detalhado de batches
- Análise comparativa entre lotes

---

## 🛠️ Tecnologias Utilizadas

### **Backend & Orquestração**
- **LangGraph**: Orquestração de workflows de agentes
- **FastAPI**: API REST para comunicação entre frontend e agentes
- **PostgreSQL**: Banco de dados relacional para persistência
- **SQLAlchemy**: ORM para gerenciamento de dados

### **Frontend & Visualização**
- **Streamlit**: Interface web interativa
- **Plotly**: Gráficos e visualizações interativas
- **Pandas**: Manipulação e análise de dados tabulares

### **IA & Orquestração**
- **Groq ou OpenRouter**: Modelos multimodais para documentos PDF/imagem e chat (arquivos XML funcionam offline, sem chave)
- **LangGraph**: Orquestração de fluxos de agentes

### **Processamento de Documentos**
- **xmltodict + defusedxml**: Parsing seguro de arquivos XML fiscais com proteção contra XXE
- **pdfplumber / pypdfium2 / pdf2image**: Leitura e renderização de PDFs
- **pytesseract + Pillow**: OCR para extração de texto de imagens e PDFs escaneados

### **Fiscal & Compliance**
- **pycpfcnpj**: Validação de CNPJ, CPF e chaves de acesso brasileiras
- **cryptography**: Criptografia AES-256-GCM e PBKDF2-HMAC-SHA256 para certificados digitais A1
- **zeep**: Cliente SOAP base para futura integração completa com webservices SEFAZ *(atualmente em stub)*

---

## 📦 Instalação e Execução

### **Pré-requisitos**
- **Python 3.11+** (recomendado usar [uv](https://docs.astral.sh/uv/getting-started/installation/), ou `pip` padrão)
- **SQLite** (já embutido no Python — pronto para uso local) ou **PostgreSQL** (recomendado para produção)
- **Tesseract OCR** *(opcional — necessário apenas para PDFs escaneados e imagens; arquivos XML não exigem)*

### **1. Clone o Repositório**
```bash
git clone https://github.com/saitosp/NexaFiscal-I2A2.git
cd NexaFiscal-I2A2
```

### **2. Instale as Dependências**

**Opção A — com `uv` (recomendado):**
```bash
uv sync --extra dev
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1
```

**Opção B — com `pip` padrão:**
```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
# Necessário apenas para os testes automatizados (passo 5):
pip install pytest httpx
```

### **3. Crie o Arquivo `.env`**
Copie o modelo `.env.example` para `.env`:
```bash
# Linux / macOS:
cp .env.example .env
# Windows (PowerShell):
# Copy-Item .env.example .env
```

Abra o `.env` e preencha pelo menos `NEXAFISCAL_API_KEY` (com qualquer texto aleatório forte). O `DATABASE_URL` já vem configurado para SQLite local (`sqlite:///nexafiscal.db`) e o banco de dados é criado automaticamente na primeira execução:

```dotenv
DATABASE_URL=sqlite:///nexafiscal.db
NEXAFISCAL_API_KEY=troque-por-uma-chave-aleatoria-forte
# Opcional se for testar apenas arquivos XML; preencha uma das duas:
GROQ_API_KEY=
OPENROUTER_API_KEY=
```

### **4. Execute a Aplicação (em 2 terminais com a `.venv` ativada)**

**Terminal 1 — Backend (FastAPI):**
```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend (Streamlit):**
```bash
streamlit run app.py --server.port 5000
```

**Acesse no navegador:**
- **Interface Web (Streamlit):** http://localhost:5000
  - Para testar em segundos, envie o arquivo fictício `examples/nfe_exemplo_ficticio.xml` na aba **Upload** (ou em **Processamento em Lote**).
- **Documentação da API (Swagger):** http://localhost:8000/docs *(use o cabeçalho `X-API-Key` definido no `.env`)*

### **5. Executar Testes Automatizados**
```bash
# Linux / macOS:
DATABASE_URL="sqlite:///:memory:" pytest -v
# Windows (PowerShell):
# $env:DATABASE_URL="sqlite:///:memory:"; pytest -v
```

### **6. Testes de PDF e Imagem: Resultados e Pendências**

Os testes automatizados cobrem falhas de OCR, notas longas e a escolha do serviço, com a IA simulada. Além deles, as notas fictícias de `examples/` foram processadas de ponta a ponta com a IA real da **Groq** (`qwen/qwen3.8-27b`) em 24/12/2026:

| Arquivo | Execuções | Campos corretos |
|---|---|---|
| `nota_exemplo_ficticia.pdf` | 4 | 16 de 16 em todas |
| `nota_exemplo_ficticia.jpg` (inclinada e com ruído) | 1 | 16 de 16 |

Campos conferidos: tipo do documento, emitente, destinatário, CNPJs, chave de acesso, número, série, data, itens, impostos e total.

> ⚠️ São notas simples, de uma coluna; o resultado não garante o mesmo acerto em um DANFE real. No plano gratuito da Groq, uma nota pode levar cerca de 30 segundos por causa do limite de tokens por minuto.

**Pré-requisitos para testar:**
- `GROQ_API_KEY` ou `OPENROUTER_API_KEY` preenchida no `.env` (classificação e extração por IA).
- Tesseract OCR com o idioma português (`por`), para imagens e PDFs escaneados. No Debian/Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-por`.
- Poppler *(opcional)*: usado apenas como alternativa quando os outros métodos de leitura de PDF falham.

**Situação dos testes:**
- [x] Leitura de PDF com texto, PDF escaneado, PDF de 2 páginas e imagens JPG/PNG (teste manual com notas fictícias, sem IA)
- [x] Mensagens de erro sem chave de IA e sem Tesseract ou o idioma `por`
- [x] Arquivos fictícios de PDF e imagem em `examples/`
- [x] Classificação e extração com a IA real da Groq
- [ ] Classificação e extração com a IA real do OpenRouter
- [ ] Chat com IA real
- [ ] DANFE com layout completo, em tabelas e letras pequenas
- [ ] PDF acima do limite de 50 páginas lidas

Use somente documentos fictícios: o texto e a imagem da nota são enviados ao serviço de IA.

---

## 🏗️ Arquitetura do Sistema

### **Fluxo de Processamento de Documentos**

```
┌─────────────────────────────────────────────────────────────────┐
│                         UPLOAD DE DOCUMENTO                      │
│                    (XML, PDF, Imagem, Lote)                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   AGENTE DE CLASSIFICAÇÃO                        │
│           Identifica tipo: NFe, NFCe, SAT, CTe, NFSe            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AGENTE DE EXTRAÇÃO                            │
│   • XML: Parse seguro com defusedxml + xmltodict                │
│   • PDF/Imagem: OCR + Visão (Groq ou OpenRouter)                │
│   • Extrai: Emitente, Destinatário, Itens, Impostos, CST        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AGENTE DE VALIDAÇÃO                           │
│   • Valida CNPJ, CPF, Chaves de Acesso                          │
│   • Verifica consistência de valores                            │
│   • Detecta anomalias                                           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     AGENTE DE ANÁLISE                            │
│   • Gera insights fiscais                                       │
│   • Calcula totais e métricas                                   │
│   • Identifica padrões e tendências                             │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   PERSISTÊNCIA NO BANCO                          │
│          SQLite / PostgreSQL + Dashboard + Exportação            │
└─────────────────────────────────────────────────────────────────┘
```

### **Arquitetura de Agentes**

- **LangGraph Workflow**: Orquestração do fluxo entre agentes
- **Padrão Supervisor + Crítico**: Chat inteligente com validação de escopo
- **Modularidade**: Cada agente é independente e plugável

---

## 📁 Estrutura do Repositório

```
NexaFiscal-I2A2/
│
├── examples/                      # 🧪 Arquivos fictícios para teste rápido
│   ├── nfe_exemplo_ficticio.xml   # NFe sintética (sem valor fiscal)
│   ├── nota_exemplo_ficticia.pdf  # Nota fictícia em PDF (exige chave de IA)
│   └── nota_exemplo_ficticia.jpg  # Nota fictícia em imagem (exige chave de IA e Tesseract)
│
├── agents/                        # 🤖 Agentes de IA
│   ├── classification_agent.py    # Classificação de documentos
│   ├── extraction_agent.py        # Extração de dados
│   ├── validation_agent.py        # Validação fiscal
│   ├── analysis_agent.py          # Análise e insights
│   ├── integration_agent.py       # Integração SEFAZ
│   ├── orchestrator_agent.py      # Orquestrador do chat
│   └── critic_agent.py            # Crítico de respostas do chat
│
├── api/                           # 🌐 FastAPI Backend
│   ├── main.py                    # Aplicação principal e rotas REST
│   ├── security.py                # Autenticação X-API-Key, CORS e sanitização de uploads
│   └── schemas.py                 # Modelos Pydantic de entrada/saída
│
├── pages/                         # 📄 Páginas Streamlit
│   ├── dashboard.py               # Dashboard de análises
│   ├── batch_processing.py        # Processamento em lote
│   ├── tax_config.py              # Configuração de impostos
│   ├── sefaz_integration.py       # Integração SEFAZ
│   ├── chat.py                    # Chat inteligente
│   └── table_upload.py            # Importação de tabelas
│
├── services/                      # 🛠️ Serviços de Negócio
│   ├── document_service.py        # Gerenciamento de documentos
│   ├── analysis_service.py        # Análises fiscais
│   ├── batch_service.py           # Gerenciamento de lotes
│   └── sefaz_service.py           # Certificados A1 (AES-256-GCM) e stub SEFAZ
│
├── database/                      # 💾 Camada de Dados
│   ├── models.py                  # Modelos SQLAlchemy
│   ├── repository.py              # Repositório de dados
│   └── session.py                 # Engine SQLite/PostgreSQL e init_db()
│
├── utils/                         # 🔧 Utilitários
│   ├── ai_client.py               # Acesso à IA (escolhe Groq ou OpenRouter)
│   ├── api_client.py              # Helper compartilhado (URL + X-API-Key)
│   ├── file_processor.py          # Leitura segura de XML/PDF/imagem
│   ├── tax_config_loader.py       # Carregador de configuração de impostos
│   ├── table_processor.py         # Processamento de tabelas
│   └── validators.py              # Validadores fiscais (CNPJ, CPF, chave NFe)
│
├── config/                        # ⚙️ Configurações
│   └── tax_config.json            # Configuração dinâmica de impostos
│
├── tests/                         # ✅ Testes Automatizados
│   ├── test_security_and_core.py  # Segurança, XML e API
│   ├── test_ai_provider_selection.py       # Escolha entre Groq e OpenRouter
│   ├── test_extraction_long_documents.py   # Notas longas
│   ├── test_image_ocr.py          # Falhas de OCR
│   └── utils/test_validators.py   # CNPJ, CPF e chave de NF-e
│
├── workflow_graph.py              # 🔄 LangGraph Workflow
├── app.py                         # 🎨 Interface Streamlit Principal
├── .env.example                   # 🔐 Modelo de variáveis de ambiente
├── pyproject.toml                 # 📦 Configuração do projeto e dependências (uv)
├── uv.lock                        # 🔒 Lockfile reproduzível
├── requirements.txt               # 📋 Dependências para instalação com pip
├── LICENSE                        # 📜 Licença MIT
└── README.md                      # 📖 Este arquivo
```

---

## 🎨 Screenshots

> **Nota**: Screenshots disponíveis na apresentação final do projeto.

- Dashboard com análise de impostos e gráficos interativos
- Interface de upload e processamento em lote
- Configuração visual de impostos (preparado para IVA)
- Chat inteligente com agentes especializados
- Integração SEFAZ com gerenciamento de certificados

---

## 🧪 Como Adicionar Novos Impostos (Exemplo: IVA)

O NexaFiscal foi projetado para se adaptar a mudanças legais **sem necessidade de programação**:

### **Opção 1: Interface Visual** (Recomendado)
1. Acesse **⚙️ Configuração de Impostos** no menu lateral
2. Preencha o formulário:
   - **ID**: `iva`
   - **Nome**: `IVA`
   - **Nome Completo**: `Imposto sobre Valor Agregado`
   - **Cor**: Escolha uma cor no seletor
   - **Escopo**: Federal
   - **Campos XML**: `vIVA` (ou conforme legislação)
   - **Documentos**: NFe, NFCe, SAT
3. Clique em **Adicionar Imposto**

### **Opção 2: Edição Manual**
Edite `config/tax_config.json`:
```json
{
  "id": "iva",
  "name": "IVA",
  "full_name": "Imposto sobre Valor Agregado",
  "enabled": true,
  "xml_fields": ["vIVA"],
  "color": "#9C27B0",
  "scope": "federal",
  "applies_to": ["NFe", "NFCe", "SAT"]
}
```

**Resultado**: O sistema automaticamente extrai, analisa e visualiza o novo imposto em todos os dashboards!

---

## 📚 Documentação Adicional

- **replit.md**: Documentação técnica detalhada do projeto
- **API Docs**: Acesse `/docs` no servidor FastAPI (http://localhost:8000/docs)
- **Tax Config Guide**: Instruções detalhadas em `config/tax_config.json`

---

## 🤝 Contribuindo

Este é um projeto acadêmico desenvolvido para o curso I2A2. Sugestões e feedback são bem-vindos!

---

## 👥 Autor

Projeto desenvolvido como conclusão do curso **I2A2 - Agentes Autônomos com Redes Generativas**.

---

## 📞 Contato & Suporte

Para dúvidas sobre o projeto acadêmico, entre em contato através do repositório GitHub.

---

## 🙏 Agradecimentos

- **I2A2 Academy** pelo excelente curso sobre agentes autônomos
- Comunidade **LangChain/LangGraph** pelas ferramentas de orquestração
- Comunidade **Streamlit** pela plataforma de visualização
- **Groq** e **OpenRouter** pelo acesso a modelos multimodais de alta performance

---

**NexaFiscal** - *Extração inteligente, análise instantânea* 🚀

Licenciado sob a [Licença MIT](LICENSE) | Projeto Acadêmico I2A2 - 2025
