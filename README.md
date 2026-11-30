# HexIA Vídeos: vídeos cortos con mascota, hechos con IA

Haz Reels, Shorts y TikToks con una **mascota animada que habla**, ilustraciones que se mueven al ritmo de la voz,
subtítulos, música y efectos, **hablando con Claude Code** (o con Gemini en Antigravity). Le das una idea, o el enlace
de un vídeo que ha funcionado, y te prepara el guion, comprueba los datos, dibuja y renderiza. El resultado es un MP4
en tu ordenador; lo subes tú a tus redes.

## Instalación en una frase
Abre Claude Code (o Antigravity) en tu carpeta de Documentos y pega esto:

> Clona https://github.com/dima-sag/hexia-videos en mi carpeta de Documentos, entra en ella y sigue las instrucciones de .claude/skills/empezar/SKILL.md

`/empezar` comprueba qué tienes y, con tu permiso, instala Python 3.12, FFmpeg y lo demás, te ayuda a sacar la clave de
ElevenLabs (sin que pase por el chat) y renderiza el vídeo de prueba de **Pip**, la mascota de ejemplo. Tarda unos
15-20 minutos la primera vez. Al acabar te pregunta: «¿me das una idea o la URL de un reel/short?».

## Qué necesitas
- **Windows 10 u 11** (probado). En **Mac** debería funcionar, pero no está probado: necesitas Homebrew.
- **Claude Code** con tu suscripción de Claude (Pro o superior), o **Antigravity** con tu cuenta de Google.
  Ojo: cada vídeo, y sobre todo cada réplica de un vídeo de otro, gasta bastante plan.
- Recomendado: una cuenta de **ElevenLabs** (elevenlabs.io) para la voz buena. La gratis vale para probar: unos 10
  minutos de voz al mes, sin uso comercial; para publicar en una cuenta que gane dinero, el plan Starter. **Sin ella
  también funciona:** el kit usa una voz gratuita de prueba (Microsoft Edge), peor pero suficiente para practicar.
- 5 GB libres y conexión a internet.

## Qué puedes pedirle
- `/video` y una idea: «un vídeo de 3 trucos para ahorrar en el súper».
- `/video` y una URL: «replica este reel: https://www.instagram.com/reel/…». Lo baja, lo mide (gancho, ritmo,
  pausas, audio), escribe por qué funcionó y hace una versión tuya mejor, con tus datos comprobados.
- `/mascota`: crea con él tu propia mascota (concepto, bocetos para elegir, animación 2.5D, voz).
- «Hazme una marca para mi cuenta de <tema>»: crea `brands/<tu-marca>/` con tu tono, público y voz.

## Estructura
```
engine/                el motor: formatos, render por escenas, voz, mascotas (rig 2.5D)
scripts/               órdenes: pieza.py (crear, previa, render), analizar_referencia.py, voz, comprobar_kit.py…
brands/ejemplo/        marca de prueba con la pieza e01_puentes-2027
brands/_plantilla/     plantilla para tu marca
brands/_shared/        fuentes, efectos de sonido y música CC BY
AGENTS.md / CLAUDE.md  instrucciones para la IA (la receta de una pieza y las reglas)
MASCOTAS.md            cómo funcionan y cómo se crean las mascotas
```

## Licencias de lo que trae
- Fuentes de `brands/_shared/fonts/`: Google Fonts (licencia OFL).
- Música de `brands/_shared/music/`: Kevin MacLeod (incompetech.com), CC BY 4.0. El crédito es obligatorio: ponlo en
  el texto del post.
- Efectos de `brands/_shared/sfx/`: generados con ElevenLabs para este kit; úsalos en tus vídeos.
