# Radar Impeerium INPI

**Sistema de Análise de Anterioridade Marcária**  
**v1.0 - Production Ready**

---

## Visão Geral

O Radar Impeerium INPI é um sistema profissional de análise de anterioridade marcária desenvolvido para auxiliar profissionais de propriedade intelectual na avaliação de viabilidade de registro de marcas no Brasil.

Baseado em metodologia prática do INPI, o sistema oferece busca avançada, análise de risco estruturada, parecer preliminar automatizado e relatórios profissionais em PDF.

---

## Problema Resolvido

A análise de anterioridade marcária tradicional é manual, demorada e propensa a erros. Profissionais precisam consultar milhões de registros no INPI, cruzar informações por similaridade, fonética e classes, e gerar pareceres complexos.

O Radar Impeerium INPI automatiza esse processo, oferecendo:

- Busca instantânea em 6.4+ milhões de marcas
- Análise de risco baseada em metodologia INPI
- Parecer preliminar automatizado
- Relatórios profissionais confidenciais
- Monitoramento contínuo de processos

---

## Arquitetura

O sistema opera localmente, sem dependência de cloud, garantindo privacidade e conformidade com requisitos de confidencialidade.

**Componentes Principais:**
- **Motor de Busca:** Busca textual, fonética e similaridade
- **Motor de Risco:** 7 etapas de análise INPI
- **Gerador de Parecer:** Opinião preliminar automatizada
- **Gerador de PDF:** Relatórios profissionais em landscape A4
- **Dashboard:** Visão executiva em tempo real
- **Monitoramento:** Alertas automáticos e timeline jurídica

**Tecnologias:**
- Python 3.11+ / FastAPI
- SQLite (6.4M+ registros)
- ReportLab (PDF)
- Metaphone PT-BR (fonética)
- Levenshtein + Jaccard (similaridade)

---

## Funcionalidades

### Busca e Análise
- Busca textual exata
- Busca fonética PT-BR
- Similaridade marcária configurável
- Filtro por Classes Nice
- Filtro por status (ativos/pendentes)
- Histórico completo de processos

### Análise de Risco (Metodologia INPI)
1. **Identidade Absoluta:** CRÍTICO MÁXIMO (score 100)
2. **Núcleo Distintivo:** 80% distintivo / 20% genérico
3. **Similaridade do Núcleo:** Cálculo ponderado
4. **Fonética do Núcleo:** Apenas termos distintivos
5. **Classe Nice:** +25 (mesma) / +15 (relacionada) / +5 (distante)
6. **Status:** +20 (vigor) / +15 (pendente) / +10 (oposição) / +2 (arquivado) / +1 (indeferido)
7. **Força Marcária:** Placeholder para marcas notórias

### Parecer Preliminar
- Resumo executivo
- Risco jurídico
- Principais conflitos
- Pontos favoráveis
- Pontos desfavoráveis
- Conclusão
- Recomendação

### PDF Profissional
- Formato landscape A4
- Resumo executivo em linguagem de cliente
- Tabela com 20 resultados mais relevantes
- Marca d'água CONFIDENCIAL
- Rodapé confidencial centralizado
- Logo oficial
- Número de consulta único (UUID)

### Monitoramento
- Processos (timeline jurídica)
- Colisões (conflitos automáticos)
- Concorrentes (acompanhamento de mercado)
- Marcas (monitoramento próprio)
- Alertas automáticos

### Dashboard
- Visão executiva
- Métricas em tempo real
- Gráficos interativos
- Timeline jurídica

---

## Escala

- **6.477.434** marcas indexadas
- **2.602.000** titulares
- Busca em < 1 segundo
- PDF gerado em < 3 segundos
- Operação local (sem cloud)

---

## Auditoria

**Production Audit:** PASS 7/7  
**Warnings:** 0  
**Fails:** 0

### Checklist de Hardening
- [x] Validação de entrada
- [x] Tratamento de erros
- [x] SQL Injection protection
- [x] XSS protection
- [x] CSRF protection
- [x] Rate limiting
- [x] Logging estruturado

### Auditoria Jurídica
- [x] Metodologia INPI implementada
- [x] Categorização de conflitos
- [x] Audit trail completo
- [x] Linguagem consultiva (não alarmista)
- [x] Disclaimer de responsabilidade
- [x] Confidencialidade no PDF

---

## Classificação de Risco

- **0-19:** BAIXO
- **20-39:** MODERADO
- **40-59:** ATENÇÃO
- **60-79:** ALTO
- **80-100:** RISCO MUITO ELEVADO

---

## Status

**Production Ready**  
**Release:** v1.0  
**Data:** 2026-05-30

---

## Autora

**Éricka Cahstro**  
Radar Impeerium INPI v1.0  
2026

---

## Licença

Uso restrito ao contratante.  
Documento confidencial.

---

## Documentação

- [Arquitetura](docs/ARCHITECTURE.md)
- [Funcionalidades](docs/FEATURES.md)
- [Auditoria de Produção](docs/PRODUCTION_AUDIT.md)
