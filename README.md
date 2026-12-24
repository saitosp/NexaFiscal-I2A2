<div align="center">

<img src="attached_assets/generated_images/NexaFiscal_AI_logo_design_2a3bf643.png" alt="NexaFiscal Logo" width="200"/>

# 📄 NexaFiscal

> **Extração inteligente, análise instantânea**

Sistema autônomo de agentes de IA para processamento e análise de documentos fiscais brasileiros (NFe, NFCe, SAT, CTe, NFSe).

</div>

---

> **Aviso de Segurança e Escopo (Protótipo Acadêmico — I2A2):**
> - **Autenticação da API:** todos os endpoints `/api/*` exigem o cabeçalho `X-API-Key` configurado via `NEXAFISCAL_API_KEY` (copie `.env.example` para `.env`).
> - **Provedor de IA ativo:** o código utiliza **Groq** (`meta-llama/llama-4-scout-17b-16e-instruct`) para documentos PDF/imagem e chat; arquivos XML são processados localmente sem precisar de `GROQ_API_KEY`.
> - **Integração SEFAZ:** o armazenamento criptografado (AES-256-GCM com salt único por registro + PBKDF2 600k iterações) e a validação de certificados A1 estão implementados; a sincronização SOAP/manifestação com web services da SEFAZ permanece como *stub* em desenvolvimento.
> - **Instalação local:** utilize `uv sync` (as dependências são gerenciadas via `pyproject.toml` e `uv.lock`).

## 📜 Licença

**Este projeto está licenciado sob a [Licença MIT](LICENSE)** - permitindo uso livre, modificação e distribuição.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50+-FF4B4B.svg)](https://streamlit.io)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-00C9A7.svg)](https://github.com/langchain-ai/langgraph)

---

## ⚙️ Configuração Rápida

### Variáveis de Ambiente (`.env` ou Secrets)

Copie `.env.example` para `.env` e configure:

| Variável de Ambiente | Obrigatória? | Observações |
|---------------------|--------------|-------------|
| `GROQ_API_KEY` | ✅ Para PDF/imagem/chat | Obtida em [console.groq.com](https://console.groq.com) (XML funciona offline sem chave) |
| `NEXAFISCAL_API_KEY` | ✅ Para API FastAPI | Chave secreta exigida no cabeçalho `X-API-Key` em todas as rotas `/api/*` |
| `DATABASE_URL` | ✅ Para persistência | URL PostgreSQL |
| `SEFAZ_CERT_MASTER_KEY` | 🔄 Opcional | Obrigatória apenas para cadastrar certificados A1 (mín. 32 caracteres aleatórios) |
| `NEXAFISCAL_CORS_ORIGINS` | 🔄 Opcional | Origens permitidas separadas por vírgula (padrão: `http://localhost:5000,http://localhost:8501`) |

### **Passo 3: Como Adicionar uma Secret**

1. No painel de Secrets, clique em **"+ New Secret"**
2. Em **"Key"**, digite o nome da variável (ex: `GROQ_API_KEY`)
3. Em **"Value"**, cole a chave que você obteve no site
4. Clique em **"Add Secret"**
5. Repita para outras API keys, se necessário

### **Passo 4: Obter a API Key da Groq (Gratuita)**

1. Acesse [console.groq.com](https://console.groq.com)
2. Faça login ou crie uma conta (gratuita)
3. No menu lateral, clique em **"API Keys"**
4. Clique em **"Create API Key"**
5. Copie a chave gerada
6. Cole no painel de Secrets do Replit como `GROQ_API_KEY`

### **Passo 5: Reiniciar o Servidor**

Após adicionar as API keys:

1. No Replit, vá para a aba **"Tools"** → **"Stop"** (ou pressione o botão Stop ⏹️)
2. Clique em **"Run"** (▶️) novamente para reiniciar com as novas configurações
3. Aguarde o servidor iniciar (aparecerá "You can now view your Streamlit app in your browser")

### **Passo 6: Testar o Sistema**

1. Acesse a aplicação (o Replit abrirá automaticamente em uma nova aba)
2. Faça upload de uma nota fiscal de teste (XML, PDF ou imagem)
3. Clique em **"🚀 Processar"**
4. Se aparecer a extração de dados, está funcionando! ✅

### **🚨 Solução de Problemas**

| Problema | Solução |
|----------|---------|
| Erro "API key not found" | Verifique se adicionou `GROQ_API_KEY` corretamente nas Secrets |
| Servidor não inicia | Reinicie completamente: Stop → Run |
| Extração não funciona | Confirme que a API key está válida no [console.groq.com](https://console.groq.com) |
| Erro de banco de dados | O PostgreSQL será criado automaticamente na primeira execução |

### **💡 Dicas para Avaliação**

- **Upload de Teste**: Use arquivos XML de NFe, NFCe ou SAT para melhor resultado
- **Dashboard**: Acesse "📈 Dashboard de Análise" para ver gráficos e estatísticas
- **Chat**: Experimente o "💬 Chat Inteligente" para fazer perguntas sobre documentos
- **Configuração de Impostos**: Teste adicionar um novo imposto em "⚙️ Configuração de Impostos"
- **Processamento em Lote**: Envie múltiplos arquivos em "📦 Processamento em Lote"

### **📞 Suporte**

Se encontrar dificuldades técnicas durante a avaliação, verifique:
1. Se todas as secrets foram adicionadas corretamente
2. Se o servidor foi reiniciado após adicionar as secrets
3. Se a API key da Groq ainda está válida (elas não expiram, mas podem ser revogadas)

---

## 🎓 Projeto Acadêmico - I2A2

**NexaFiscal** é o projeto de conclusão do curso **I2A2 - Agentes Autônomos com Redes Generativas**, desenvolvido para demonstrar a aplicação prática de agentes autônomos de IA em um contexto real de negócios.

### 🎯 Alinhamento com os Temas do Curso

O projeto implementa os seguintes temas abordados no curso:

#### ✅ **Extração de Dados**
- Processamento de documentos fiscais em múltiplos formatos (XML, PDF, imagens)
- OCR avançado com **pytesseract** para reconhecimento de texto em documentos visuais
- NLP com modelos multimodais (**Groq API - Llama Vision**) para extração inteligente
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
- **Groq API**: Modelos multimodais (`meta-llama/llama-4-scout-17b-16e-instruct`) para documentos PDF/imagem e chat (arquivos XML funcionam offline sem `GROQ_API_KEY`)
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
- **Python 3.11+** (recomendado usar [uv](https://docs.astral.sh/uv/getting-started/installation/))
- **SQLite** (já embutido no Python — ideal para testes rápidos locais) ou **PostgreSQL** (recomendado para produção)
- **Tesseract OCR** *(opcional — necessário apenas para PDFs escaneados e imagens; arquivos XML não exigem)*

### **1. Clone o Repositório**
```bash
git clone https://github.com/saitosp/NexaFiscal-I2A2.git
cd NexaFiscal-I2A2
```

### **2. Instale as Dependências**
```bash
uv sync
source .venv/bin/activate
# Alternativa sem uv:
# pip install .
```

### **3. Configure as Variáveis de Ambiente**
Copie o modelo `.env.example` para `.env` e exporte as variáveis no terminal:

```bash
cp .env.example .env
```

Exemplo mínimo para teste rápido local (com SQLite):
```bash
export DATABASE_URL="sqlite:///nexafiscal.db"
export NEXAFISCAL_API_KEY="troque-por-uma-chave-aleatoria-forte"
export GROQ_API_KEY="sua_chave_groq"  # opcional se for processar apenas XML
export NEXAFISCAL_CORS_ORIGINS="http://localhost:5000,http://localhost:8501"
# Opcional (apenas se for cadastrar certificados A1 na aba SEFAZ):
export SEFAZ_CERT_MASTER_KEY="chave-aleatoria-com-pelo-menos-32-caracteres"
```

### **4. Inicialize o Banco de Dados**
```bash
python -c "from database.session import init_db; init_db()"
```

### **5. Execute a Aplicação (em 2 terminais)**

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
- **Documentação da API (Swagger):** http://localhost:8000/docs *(use o cabeçalho `X-API-Key` configurado em `NEXAFISCAL_API_KEY`)*

### **6. Executar Testes Automatizados**
```bash
DATABASE_URL="sqlite:///:memory:" pytest -v
```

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
│   • XML: Parse direto com xmltodict                             │
│   • PDF/Imagem: OCR + Visão Computacional (Groq)                │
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
│              PostgreSQL + Dashboard + Exportação                 │
└─────────────────────────────────────────────────────────────────┘
```

### **Arquitetura de Agentes**

- **LangGraph Workflow**: Orquestração do fluxo entre agentes
- **Checkpoints SQLite**: Persistência de estado do workflow
- **Padrão Supervisor + Crítico**: Chat inteligente com validação de escopo
- **Modularidade**: Cada agente é independente e plugável

---

## 📁 Estrutura do Repositório

```
nexafiscal/
│
├── Projeto Final - Artefatos/     # 🎓 Artefatos de Entrega Acadêmica
│   ├── README.md                  # Instruções de entrega
│   └── .gitkeep                   # Mantém a pasta vazia no Git
│
├── agents/                        # 🤖 Agentes de IA
│   ├── classification_agent.py    # Classificação de documentos
│   ├── extraction_agent.py        # Extração de dados
│   ├── validation_agent.py        # Validação fiscal
│   ├── analysis_agent.py          # Análise e insights
│   └── integration_agent.py       # Integração SEFAZ
│
├── api/                           # 🌐 FastAPI Backend
│   ├── main.py                    # Aplicação principal
│   └── routes/                    # Rotas da API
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
│   └── sefaz_service.py           # Comunicação SEFAZ
│
├── database/                      # 💾 Camada de Dados
│   ├── models.py                  # Modelos SQLAlchemy
│   ├── repository.py              # Repositório de dados
│   └── connection.py              # Conexão PostgreSQL
│
├── utils/                         # 🔧 Utilitários
│   ├── tax_config_loader.py       # Carregador de configuração de impostos
│   ├── table_processor.py         # Processamento de tabelas
│   └── validators.py              # Validadores fiscais
│
├── config/                        # ⚙️ Configurações
│   └── tax_config.json            # Configuração dinâmica de impostos
│
├── workflow_graph.py              # 🔄 LangGraph Workflow
├── app.py                         # 🎨 Interface Streamlit Principal
├── requirements.txt               # 📋 Dependências Python
├── LICENSE                        # 📜 Licença MIT
├── README.md                      # 📖 Este arquivo
└── replit.md                      # 🔧 Documentação técnica do projeto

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
- **Groq** pelos modelos multimodais de alta performance

---

**NexaFiscal** - *Extração inteligente, análise instantânea* 🚀

Licenciado sob a [Licença MIT](LICENSE) | Projeto Acadêmico I2A2 - 2025
