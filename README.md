# Central de Geradores Educacionais (Google Cloud Run)

Projeto unificado em **4 abas**:
1. **Provas BNCC (6º ao 9º Ano)** — 8 disciplinas PNLD 2024
2. **Simulados SAEB (5º e 9º Ano)** — Língua Portuguesa e Matemática
3. **Atividades Adaptadas (Inclusão)** — DI, TEA, TDAH, Deficiência Múltipla e Geral
4. **Avaliação Adaptada (1 Folha A4)** — Layout compacto em frente única com cabeçalho de nota, valor por questão e aviso automático se coube em 1 folha

## Deploy rápido no Google Cloud Run

```bash
gcloud run deploy central-geradores \
  --source . \
  --region southamerica-east1 \
  --memory 2Gi \
  --cpu 2 \
  --timeout 180 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY="SUA_CHAVE_AQUI"
```
