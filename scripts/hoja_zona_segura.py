"""Hoja de fotogramas de un vídeo con las zonas que tapa la interfaz de Reels/TikTok/Shorts pintadas encima
(rojo translúcido): abajo la descripción/nombre/audio, a la derecha los botones, arriba las pestañas.
Uso: zona_segura.py <video.mp4> <hoja.png> t1 t2 …"""
import os
import subprocess
import sys
from io import BytesIO

from PIL import Image, ImageDraw

FF = os.environ.get("FFMPEG_PATH", "ffmpeg")
video, hoja = sys.argv[1:3]
ts = [float(x) for x in sys.argv[3:]]
ZONAS = [(0, 1450, 1080, 1920), (950, 850, 1080, 1700), (0, 0, 1080, 200)]
fotos = []
for t in ts:
    r = subprocess.run([FF, "-v", "error", "-ss", f"{t}", "-i", video, "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                       capture_output=True, stdin=subprocess.DEVNULL)
    im = Image.open(BytesIO(r.stdout)).convert("RGBA")
    capa = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(capa)
    for z in ZONAS:
        d.rectangle(z, fill=(255, 0, 0, 70), outline=(255, 0, 0, 200), width=4)
    fotos.append(Image.alpha_composite(im, capa).convert("RGB").resize((270, 480)))
out = Image.new("RGB", (270 * len(fotos), 480), "white")
for i, f in enumerate(fotos):
    out.paste(f, (i * 270, 0))
out.save(hoja)
