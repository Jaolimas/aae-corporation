# Geração de cenas

O pipeline em `backend/aae/vis` lê a origem e produz `scene.json` e `model.glb`.

1. **Leitura.** IFC por `ifc.py`; JSON `aae.residence/1` por `model.py`.
2. **Normalização.** Tudo vira a mesma estrutura: pavimentos, ambientes, malhas por categoria, portas, janelas, escadas, dispositivos.
3. **Agrupamento.** Malhas são unidas por pavimento e categoria, para reduzir chamadas de desenho. Portas ficam separadas, porque se movem.
4. **Pontos de chegada.** Cada ambiente recebe um ponto dentro da área caminhável, o mais distante possível das paredes.

A geometria nunca é editada depois de gerada. Para corrigir, altere o arquivo de origem e gere nova versão.
