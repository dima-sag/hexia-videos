# Plantilla de marca

La copia **/marca** a `brands/<slug>/` y la rellena contigo. No hace falta tocarla a mano:

```
brands/<marca>/
  config/brand.yaml        quién es: tema, público, tono, temas sí y no, reglas propias
  config/production.yaml   cómo se ve y suena: voz, paleta (estilos_explica) y lo que lleva cada pieza (pieza_base)
  ideas/ideas.yaml         ideas de vídeo (propuesta | aprobada | descartada)
  marca/                   paletas, bocetos de la mascota…
  musica/                  su música propia, si la genera (scripts/generar_musica.py; necesita plan de pago)
  piezas/<id>/             cada vídeo: pieza.yaml, ilustraciones/, fuentes/ y salida/ (donde sale el MP4)
```
