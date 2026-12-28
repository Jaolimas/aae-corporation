# Geração de plantas

A planta é um corte horizontal do modelo a 1,00 m do piso.

- Paredes vêm do corte, com vãos de porta abertos.
- Janelas e portas usam posição e largura da origem.
- A área de cada ambiente é calculada pelo polígono do ambiente, não digitada.
- Um arquivo SVG por pavimento é salvo junto da experiência, na escala de 1 unidade para 1 centímetro.

Ambiente sem polígono na origem não recebe área nem contorno: entra na lista de dados ausentes.
