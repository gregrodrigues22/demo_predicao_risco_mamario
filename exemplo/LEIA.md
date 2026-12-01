# Dados de exemplo

Só dados sintéticos ou públicos, com a mesma estrutura dos reais (mesmas colunas e tipos). É com eles que o Claude testa o código.
Este projeto não usa dados reais.

## Neste projeto
`casos_sinteticos.csv`: 200 pacientes fictícios gerados por `scripts/gerar_exemplo.py` (semente 20261201). Colunas: `caso_id`, `idade` (0–100), `sexo` (Feminino/Masculino), os 18 fatores (0/1, mesmos nomes do modelo) e `limiar` (um dos 4 rótulos da tela, só informativo: os testes rodam cada caso com os 4 limiares). Inclui extremos (nenhum fator, todos os fatores), idades de borda (0, 1, 49, 50, 97, 100), um fator por vez e combinações aleatórias.
