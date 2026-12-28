# Pipeline de arquivos

Entradas aceitas: `.ifc` (IFC2X3 e IFC4) e `.json` no formato `aae.residence/1`.

Saídas em `visualization/architectural-experience/`:

- `source-models/`: cópia da origem usada
- `scenes/`: `scene.json`
- `3d-models/`: `model.glb`
- `floorplans/`: um SVG por pavimento
- `reports/`: `report.json`

Tudo é versionado. GLB enviado sozinho serve como referência visual, mas não gera experiência: não contém ambientes nem pavimentos.

RVT e DWG exigem exportação para IFC. Draco e KTX2 não são usados hoje: as malhas são pequenas e os materiais são gerados no navegador.
