"""engine.production — Producción end-to-end de vídeo desde script Markdown.

Sub-módulos:
- voice: síntesis voz IA (ElevenLabs)
- stock: descarga stock (Pexels + Pixabay)
- video_gen: generación con Sora 2 (Azure)
- text_overlay: overlays de texto on-screen (Pillow)
- captions: captions sincronizados (FFmpeg Whisper)
- assembler: ensamblaje final con FFmpeg
- pipeline: orquestador end-to-end
"""
