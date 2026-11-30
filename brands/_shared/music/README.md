# Biblioteca de música compartida

El pipeline elige automáticamente una pista de `music/<mood>/` (determinista por
script_id) y la mezcla con ducking sidechain + loudnorm. Carpetas = moods
(`chill/`, `upbeat/`, ...; el default por brand está en su `production.yaml`
→ `music.default_mood`).

## De dónde sacar pistas (licencia OK para monetizar)

1. **YouTube Audio Library** (studio.youtube.com → Biblioteca de audio): gratis,
   monetizable, sin atribución en la mayoría. La fuente más segura.
2. **ACE-Step 1.5 local** (fase V3 del plan, licencia MIT): generar pistas
   propias por mood en la RTX 5060 Ti — coste cero y cero claims.
3. NO usar: música de reels/TikTok ajenos (la licencia no se hereda),
   "no copyright music" de YouTube sin verificar la licencia real, MusicGen
   (pesos CC-BY-NC, no monetizable).

Guarda los archivos como `.mp3`/`.wav` normales. Cada pista lleva al lado su
`.attribution.txt` — si existe, el pipeline AÑADE esa línea automáticamente al
publish pack del vídeo (obligatoria en CC-BY; pégala tal cual en la descripción).

| Archivo | Fuente | Licencia |
|---|---|---|
| chill/deliberate-thought.mp3 | Kevin MacLeod (incompetech.com) | CC-BY 4.0 (atribución en descripción) |
| chill/airport-lounge.mp3 | Kevin MacLeod (incompetech.com) | CC-BY 4.0 (atribución en descripción) |
| chill/wallpaper.mp3 | Kevin MacLeod (incompetech.com) | CC-BY 4.0 (atribución en descripción) |
| upbeat/carefree.mp3 | Kevin MacLeod (incompetech.com) | CC-BY 4.0 (atribución en descripción) |
| upbeat/cheery-monday.mp3 | Kevin MacLeod (incompetech.com) | CC-BY 4.0 (atribución en descripción) |
| upbeat/inspired.mp3 | Kevin MacLeod (incompetech.com) | CC-BY 4.0 (atribución en descripción) |
