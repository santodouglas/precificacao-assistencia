# Preço de Telas (consulta da loja)
Site estático. `index.html` lê `dados.json` (compras de tela, cotações do gerente e regras de preço).
Atualizar: exportar o banco do app e rodar `node gen.js <pasta-do-banco>`; fazer push (a publicação é automática).
Cotações cadastradas no site ficam só no aparelho de quem cadastrou.

## Teste do Gemini (branch `teste-gemini`, não oficial)
- `teste-ia.html`: compara a estimativa do Gemini com a regra de vizinhos, usando os custos reais do `dados.json` como gabarito.
- `api/estimar.js`: função da Vercel que pergunta ao Gemini. Só recebe modelo e qualidade.
- Variáveis na Vercel (ambiente **Preview**, definidas por você, nunca no código nem no chat): `GEMINI_API_KEY` (chave do Google AI Studio), `ACESSO_TESTE` (senha de 8+ caracteres, digitada na página) e, se precisar, `GEMINI_MODEL`.
- `npm test` roda os testes do endpoint com o Gemini simulado.
- O site publicado no GitHub Pages não muda: o workflow só copia `index.html` e `dados.json` da `main`.
