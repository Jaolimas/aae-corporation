# Controle de qualidade

Testes automáticos em `build.py`. Falha crítica marca a experiência como reprovada e impede a publicação.

| Teste | Crítico |
|---|---|
| Pavimentos e ambientes iguais aos da origem | sim |
| Área dos ambientes com desvio de até 0,5% | sim |
| GLB abre e contém todos os nós citados | sim |
| Todo destino fica em área caminhável | sim |
| Ambientes internos ligados entre si | não: vira aviso com a lista |
| Controles correspondem a elementos da origem | sim |
| Cinco estilos presentes | sim |
| Metas de desempenho | não: vira aviso |

Antes de aprovar, QA-01 percorre a experiência em computador e celular e verifica o console do navegador.
