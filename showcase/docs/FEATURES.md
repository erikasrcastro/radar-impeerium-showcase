# Funcionalidades do Radar Impeerium INPI

## Busca e Análise

### Busca Textual
- Matching exato e parcial
- Busca insensível a maiúsculas/minúsculas
- Normalização de acentos e caracteres especiais
- Threshold de similaridade configurável

### Busca Fonética
- Algoritmo Metaphone PT-BR
- Fonetização de nomes em português brasileiro
- Matching fonético independente de grafia
- Útil para nomes com variações ortográficas

### Similaridade Marcária
- Algoritmo Levenshtein (distância de edição)
- Algoritmo Jaccard (similaridade de conjuntos)
- Combinação ponderada de ambos
- Score de 0 a 100

### Filtros
- Classes Nice (filtro individual ou múltiplo)
- Status (ativos, pendentes, todos)
- Threshold de similaridade
- Limite de resultados

### Histórico de Processos
- Timeline completa do processo
- Status ao longo do tempo
- Despachos e publicações
- Visualização cronológica

---

## Análise de Risco

### Metodologia INPI (7 Etapas)

#### 1. Identidade Absoluta
- Marca idêntica normalizada → CRÍTICO MÁXIMO (score 100)
- Independente de similaridade, fonética ou classe

#### 2. Núcleo Distintivo
- Separação de termos distintivos e genéricos
- Peso: 80% distintivo / 20% genérico
- Baseado em lista de termos genéricos (ARQUITETURA, DIGITAL, etc.)

#### 3. Similaridade do Núcleo
- Cálculo de similaridade apenas do núcleo distintivo
- Score base = similaridade distintiva × 0.8

#### 4. Fonética do Núcleo
- Fonética calculada apenas do núcleo distintivo
- Não usa termos genéricos como base

#### 5. Classe Nice
- Mesma classe: +25 pontos
- Classe relacionada: +15 pontos
- Classe distante: +5 pontos (nunca zera o risco)

#### 6. Status
- Registro em vigor: +20 pontos
- Pedido pendente: +15 pontos
- Oposição: +10 pontos
- Arquivado: +2 pontos
- Indeferido: +1 ponto

#### 7. Força Marcária
- Placeholder para marcas notórias (MERCADO LIVRE, ITAÚ, etc.)
- Futura implementação com tabela de marcas especiais

### Categorização de Conflitos
- **Relevantes:** Núcleo distintivo ≥90%
- **Secundários:** Núcleo distintivo 50-80%
- **Descritivos:** Apenas termos genéricos

### Audit Trail
- Cada decisão é rastreada
- Explicação detalhada de pesos
- Ex: "Similaridade distintiva (95.0%): +76.0", "Mesma classe: +25"

---

## Parecer Preliminar

### Componentes
- **Resumo:** Narrativa do cenário geral
- **Risco Jurídico:** Avaliação do risco de oposição/indeferimento
- **Principais Conflitos:** Lista de conflitos relevantes
- **Pontos Favoráveis:** Aspectos que fortalecem o registro
- **Pontos Desfavoráveis:** Aspectos que enfraquecem o registro
- **Conclusão:** Síntese da viabilidade
- **Recomendação:** Próximos passos sugeridos

### Linguagem Consultiva
- Não alarmista
- Baseada em evidências
- Com disclaimer de responsabilidade
- Em linguagem de cliente (não técnica)

---

## PDF Profissional

### Formato
- Landscape A4
- Header com logo oficial
- Rodapé confidencial centralizado
- Marca d'água CONFIDENCIAL

### Seções
1. **Resumo Executivo**
   - Marca analisada
   - Data da análise
   - Número da consulta (UUID)
   - Avaliação geral em linguagem de cliente
   - Nível de risco com cor
   - Principais observações
   - Recomendação

2. **Resultados Encontrados**
   - Tabela com 20 resultados mais relevantes
   - Colunas: Marca, Classe, Titular, Status, Score, Risco
   - Células com quebra automática de linha
   - Truncamento de textos longos
   - Cabeçalho repetido em páginas subsequentes

3. **Parecer Preliminar**
   - Resumo
   - Risco jurídico
   - Principais conflitos
   - Pontos favoráveis
   - Pontos desfavoráveis
   - Conclusão
   - Recomendação

### Confidencialidade
- Marca d'água CONFIDENCIAL em diagonal
- Rodapé com aviso de confidencialidade
- Disclaimer de não constituir parecer jurídico definitivo
- Uso restrito ao contratante

---

## Monitoramento

### Monitoramento de Processos
- Acompanhamento de processos específicos
- Timeline jurídica
- Alertas de mudanças de status
- Despachos e publicações

### Monitoramento de Colisões
- Detecção automática de conflitos
- Alertas quando marcas similares são depositadas
- Análise de oponentes em potencial

### Monitoramento de Concorrentes
- Acompanhamento de marcas de concorrentes
- Alertas de novos depósitos
- Análise de estratégia de portfólio

### Monitoramento de Marcas Próprias
- Acompanhamento do próprio portfólio
- Alertas de prazos e renovações
- Gestão de portfolio

### Alertas Automáticos
- Notificações por mudanças de status
- Alertas de novos conflitos
- Lembretes de prazos
- Dashboard de alertas

---

## Dashboard

### Visão Executiva
- Métricas em tempo real
- Resumo de buscas recentes
- Alertas pendentes
- Monitoramentos ativos

### Gráficos Interativos
- Distribuição por classe Nice
- Distribuição por status
- Timeline de depósitos
- Análise de risco

### Timeline Jurídica
- Visualização cronológica de processos
- Marcadores de eventos importantes
- Filtros por período e tipo

---

## Classificação de Risco

### Níveis
- **0-19:** BAIXO
- **20-39:** MODERADO
- **40-59:** ATENÇÃO
- **60-79:** ALTO
- **80-100:** RISCO MUITO ELEVADO

### Cores
- BAIXO: Verde (#22c55e)
- MODERADO: Amarelo (#eab308)
- ATENÇÃO: Laranja (#f59e0b)
- ALTO: Laranja escuro (#f97316)
- RISCO MUITO ELEVADO: Vermelho (#ef4444)

---

## Configurações

### Thresholds
- Threshold de similaridade padrão: 80
- Limite de resultados padrão: 50
- Configurável por usuário

### Classes Nice
- 45 classes disponíveis
- Filtro individual ou múltiplo
- Seleção por grupo (ex: serviços, produtos)

### Status
- Ativos (registrados em vigor)
- Pendentes (em análise)
- Todos (inclui arquivados, indeferidos)
