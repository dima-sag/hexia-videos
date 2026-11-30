# Plantilla de marca

Copia esta carpeta como `brands/<slug>/` para una marca nueva, y luego:

1. Rellena `config/brand.yaml` (quién es, a quién habla, tono) y `canales` (qué redes tiene).
2. Rellena `config/production.yaml` (voz de ElevenLabs, colores, hashtags).
3. Rellena `config/platforms.yaml` (handles e IDs; las credenciales van en `.env` o `secrets/`, nunca aquí).
4. Mete propuestas en `ideas/ideas.yaml`. Las aprobadas pasan a `piezas/<id>/pieza.yaml`
   (`scripts/pieza.py nueva <marca> <id> --formato explica --titulo "…"`).

```
brands/<marca>/
  config/          identidad, estilo, canales
  ideas/ideas.yaml propuestas (propuesta | aprobada | descartada)
  piezas/<id>/     pieza.yaml (formato + ficha de estado + guion), ilustraciones/, salida/ (vídeos, fuera de git)
  investigacion/   datos y fuentes de cada tanda
  archivo/         lo antiguo que ya no se usa
```
