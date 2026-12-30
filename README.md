# Preço de Telas (consulta da loja)
Site estático. `index.html` lê `dados.json` (compras de tela, cotações do gerente e regras de preço).
Atualizar: exportar o banco do app e rodar `node gen.js <pasta-do-banco>`; fazer push (a publicação é automática).
Cotações cadastradas no site ficam só no aparelho de quem cadastrou.

## Teste do Gemini (branch `teste-gemini`, não oficial)
- `teste-ia.html`:
  - **Consulta avulsa**: digita o modelo e a IA devolve uma tabela com OLED, Premium, Diamond, Vivid e Incell: custo de compra (faixa), preço ao cliente (faixa, pela regra de margem do app v5), aviso ⚠ e referências dos modelos anterior e seguinte com os custos reais do `dados.json`. Tem Cancelar e Ocultar custo.
  - **Teste automático**: compara o Gemini com a regra de vizinhos usando custos reais como gabarito.
- `api/estimar.js`: função da Vercel que pergunta ao Gemini. Sem `qualidade` no pedido devolve a tabela das 5 qualidades numa chamada; com `qualidade` devolve uma faixa só (usado no teste automático). iPhone até o 8 Plus só tem Incell; do X em diante, OLED, Diamond e Vivid (decidido no código). Se o navegador cancela, a chamada ao Google é interrompida.
- Variáveis na Vercel (ambiente **Preview**, definidas por você, nunca no código nem no chat): `GEMINI_API_KEY` (chave do Google AI Studio), `ACESSO_TESTE` (senha de 8+ caracteres, digitada na página) e, se precisar, `GEMINI_MODEL`.
- `npm test` roda os testes do endpoint com o Gemini simulado.
- O site publicado no GitHub Pages não muda: o workflow só copia `index.html` e `dados.json` da `main`.
