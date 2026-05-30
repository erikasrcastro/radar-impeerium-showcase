# Arquitetura do Radar Impeerium INPI

## Visão Geral

O Radar Impeerium INPI é uma aplicação web local desenvolvida em Python/FastAPI que opera sobre uma base de dados SQLite contendo 6.4+ milhões de marcas do INPI.

## Componentes

### 1. Motor de Busca
- **Busca Textual:** Matching exato e parcial
- **Busca Fonética:** Algoritmo Metaphone PT-BR
- **Similaridade:** Levenshtein + Jaccard
- **Filtros:** Classes Nice, status, threshold

### 2. Motor de Risco
Implementa metodologia INPI em 7 etapas:
1. Identidade Absoluta
2. Núcleo Distintivo (80%/20%)
3. Similaridade do Núcleo
4. Fonética do Núcleo
5. Classe Nice (+25/+15/+5)
6. Status (+20/+15/+10/+2/+1)
7. Força Marcária (placeholder)

### 3. Gerador de Parecer
- Análise de conflitos (Relevantes, Secundários, Descritivos)
- Geração de narrativa consultiva
- Pontos favoráveis e desfavoráveis
- Conclusão e recomendação

### 4. Gerador de PDF
- ReportLab (landscape A4)
- Resumo executivo
- Tabela de resultados
- Marca d'água CONFIDENCIAL
- Rodapé confidencial

### 5. Monitoramento
- Processos (timeline)
- Colisões (automático)
- Concorrentes (mercado)
- Marcas (próprio)
- Alertas

### 6. Dashboard
- Métricas em tempo real
- Gráficos interativos
- Timeline jurídica

## Estrutura de Código

```
app/
├── analysis/
│   ├── distinctive_tokens.py    # Análise de núcleo distintivo
│   ├── registration_risk.py     # Motor de risco INPI
│   └── opinion_builder.py       # Gerador de parecer
├── db/
│   ├── schema.py                # Modelo de dados
│   └── database.py              # Conexão SQLite
├── reports/
│   └── pdf_report.py            # Gerador de PDF
├── search/
│   ├── phonetic.py              # Metaphone PT-BR
│   ├── similarity.py            # Levenshtein + Jaccard
│   └── search_engine.py         # Motor de busca
├── web/
│   ├── routes.py                # Rotas FastAPI
│   └── templates/               # Templates HTML
└── main.py                      # Entry point
```

## Fluxo de Dados

1. **Usuário** → Busca (query, filtros)
2. **Motor de Busca** → Resultados (SQLite)
3. **Motor de Risco** → Análise (score, nível, razões)
4. **Gerador de Parecer** → Opinião preliminar
5. **Gerador de PDF** → Relatório profissional
6. **Dashboard** → Visualização executiva

## Tecnologias

- **Backend:** Python 3.11+, FastAPI
- **Banco de Dados:** SQLite
- **Frontend:** HTML5, CSS3, JavaScript
- **PDF:** ReportLab
- **Fonética:** Metaphone PT-BR
- **Similaridade:** Levenshtein, Jaccard

## Performance

- Busca: < 1 segundo
- PDF: < 3 segundos
- Indexação: 6.4M+ registros
- Operação: Local (sem cloud)

## Segurança

- Validação de entrada
- SQL Injection protection
- XSS protection
- CSRF protection
- Rate limiting
- Logging estruturado

## Privacidade

- Operação local
- Sem cloud obrigatória
- Dados não saem do ambiente
- PDF com marca d'água CONFIDENCIAL
