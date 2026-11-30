"""Biblioteca de efectos de sonido (ElevenLabs, sound-generation) para el motor de escenas.

Cada efecto se genera una vez y queda en brands/_shared/sfx/<nombre>.mp3; el motor los pone solos según la
animación (ver SONIDO_POR_EFECTO en engine/production/formats/explica.py). Libres de derechos (ElevenLabs).
uso:
    scripts\\python-gpu.cmd scripts\\generar_sfx.py            # genera los que falten
    scripts\\python-gpu.cmd scripts\\generar_sfx.py --rehacer pop marcador
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(__file__).resolve().parents[1]
DEST = REPO / "brands" / "_shared" / "sfx"

# nombre: (prompt, segundos)
CATALOGO = {
    "pop": ("Soft bubbly UI pop, short and clean, satisfying, no reverb, social media video sound effect", 0.5),
    "whoosh": ("Quick soft whoosh swipe transition, airy and light, short, modern video editing sound", 0.6),
    "entra": ("Very short subtle swoosh of an object sliding in, light and soft", 0.5),
    "rotulador": ("Felt-tip marker quickly striking a line through text on paper, short scribble", 0.7),
    "marcador": ("Highlighter pen sliding smoothly across paper, soft squeak, short", 0.9),
    "sello": ("Loud close-up rubber stamp slammed onto a paper document on a wooden desk, one clear punchy thump", 0.8),
    "monedas": ("A few euro coins clinking and dropping on a wooden table, short and crisp", 0.8),
    "contador": ("Fast digital counter ticking up quickly, ending with a soft bright ding", 1.2),
    "papel": ("A sheet of paper sliding and settling on a desk, short", 0.6),
    "tick": ("Crisp mouse click sound, clear and audible, single click", 0.5),
    # Mascota tipo libro: efectos de dibujos animados para sus gestos
    "libro_abre": ("Cartoon hardcover book flipping open quickly, papery flap with a light page flutter, playful", 0.8),
    "libro_cierra": ("Cartoon hardcover book snapping shut with a soft papery thud", 0.5),
    "hojea": ("Rapid riffle of the pages of a thick book flipping fast, short", 1.0),
    "boing": ("Cartoon spring boing for a funny jump, bouncy, short", 0.6),
    "aterriza": ("Cartoon soft bouncy landing thump, short", 0.5),
    "pasos": ("Cartoon tiptoe footsteps, four quick light playful boops", 1.2),
    "vapor": ("Cartoon angry steam whistle from a boiling kettle, comedic, short", 1.2),
    "asombro": ("Cartoon surprise sting, quick rising slide whistle ending in a pop, comedic", 0.8),
    "rascar": ("Vinyl record scratch stop, comedic freeze-frame moment", 0.7),
    "mazo": ("Wooden judge gavel striking the sound block twice in a courtroom, crisp and clear", 0.9),
    "idea": ("Bright cheerful cartoon ding of a lightbulb idea", 0.6),
    "desmayo": ("Cartoon faint: descending slide whistle followed by a soft comedic thud", 1.3),
    "aplauso": ("Small playful cartoon applause, a few quick claps", 1.0),
    "guino": ("Cartoon wink twinkle sparkle, very short bright ting", 0.5),
    "error": ("Game show wrong answer buzzer, short and comedic", 0.7),
    "correcto": ("Game show correct answer chime, short and bright", 0.7),
    "trombon": ("Cartoon sad trombone, wah wah wah waaah, comedic fail", 1.8),
    "zas": ("Cartoon facepalm slap on a forehead, comedic smack, short", 0.5),
    "duda": ("Cartoon curious questioning boop, two rising notes, short", 0.5),
    # Mascota tipo animal: cada gesto con su sonido (regla del autor: ninguno mudo)
    "escupe": ("Cartoon spit: a quick comedic 'ptuh' spit followed by a tiny wet splat, short", 0.8),
    "obturador": ("Smartphone camera shutter click with a quick bright flash pop, short and crisp", 0.6),
    "gafas": ("Cool cartoon sunglasses sliding on: quick swoosh ending in a bright sparkle shing, short", 0.9),
    "tachan": ("Short cheerful cartoon ta-da reveal sting with a bright brass flourish", 1.2),
    "mapa": ("Large paper road map unfolding with a crinkly rustle, short", 1.0),
    "saludo": ("Friendly cheerful cartoon hello sting, two bright marimba notes going up, short", 0.7),
    "kaching": ("Cash register ka-ching with a coin bell, short, bright and comedic", 0.9),
    "notificacion": ("Short bright smartphone notification ping, friendly, single", 0.6),
    "tiembla": ("Cartoon teeth chattering and knees trembling with fear, quick wooden rattle, short", 1.0),
    "asco": ("Cartoon disgust sound, short squishy goo squelch, comedic, no voice", 0.8),
    "sigilo": ("Sneaky cartoon tiptoe pizzicato plucks, three soft secretive notes, short", 1.0),
    "enfado": ("Cartoon angry grumble, short low bassoon growl, comedic", 1.0),
    "llanto": ("Cartoon crying wail: comedic descending slide whistle sob, short, no voice", 1.5),
    "lupa": ("Cartoon magnifying glass zoom-in: quick rising whoosh with a tiny sparkle, short", 0.7),
    "veredicto": ("Smug cartoon sting: two short confident low pizzicato notes, final", 0.7),
    "encoge": ("Cartoon shrug sting: two quick uncertain wobbly notes, comedic 'meh', short", 0.6),
    # Mascota tipo hucha: los gags de hucha (antes iban con el más parecido de la biblioteca)
    "clin": ("A single coin dropping into a ceramic piggy bank slot: bright metallic clink with a short hollow ring", 0.6),
    "moneda_sale": ("Cartoon coin shooting out of a slot: springy 'ptoing' launch followed by a metallic ricochet ting",
                    0.8),
    "hucha_sacude": ("Ceramic piggy bank being shaken: a few coins rattling and clinking inside, short and crisp", 1.0),
    "grillos": ("Crickets chirping in an awkward empty silence, comedic 'nothing here' moment, short", 1.5),
    "moneda_sola": ("One lonely small coin falling on a table with a thin sad ting and a tiny wobble, comedic", 0.8),
    "alas": ("Cartoon banknote with little wings flapping away fast, light papery flutter fading out, short", 1.0),
    # cartas (24-oct-2026): la mezcla americana, una carta que se pone y el gag de la hucha que lanza cartas por la
    # ranura (expresión `cartas`)
    "barajar": ("Close-up riffle shuffle of a deck of playing cards: the two halves riffled together in one fast crisp "
                "flutter, then squared with a soft tap, no music", 1.2),
    "carta": ("A single playing card flicked and snapped down onto a wooden table, crisp short slap, close-up", 0.5),
    "cartas_salen": ("Cartoon burst of playing cards springing out of a deck into the air: quick papery card flutter "
                     "whoosh ending in a tiny bright sparkle, comedic, short", 0.9),
    # libro de leyes (una marca de derecho), gestos de acción (26-oct-2026; `saluda` usa saludo y `salta` boing, que ya estaban)
    "celebra": ("Party popper burst with a shower of confetti followed by a short cheerful cartoon brass fanfare, "
                "celebratory, no voice", 1.2),
    "corre": ("Cartoon character running in place very fast: rapid scrambling little footsteps winding up, comedic, "
              "short, no voice", 1.0),
    "empuja": ("Cartoon heavy shove: a quick effortful push with a whoosh and a short scrape of something sliding "
               "away, comedic, no voice", 0.8),
    "multa": ("Ballpoint pen scribbling very fast on a small paper ticket pad, frantic and comedic, ending with a "
              "quick pen tap, close-up, no voice", 1.2),
    "firma": ("Pen signing a paper contract with a fast elegant flourish swoosh on paper, ending with a tiny bright "
              "ding, close-up, no voice", 1.0),
    "silbato": ("Referee whistle, two short sharp loud blasts, tweet tweet, clear and close, no voice", 0.9),
    "escudo": ("Cartoon shield raised: bright metallic shing with a short shimmering protective magic hum, "
               "no voice", 1.0),
    "reloj": ("Cartoon clock ticking fast, tick tock tick tock, urgent and playful, crisp and clear, no voice", 1.2),
    "lee": ("Fingertip sliding quickly across a paper book page with a soft papery swish, then a light tap on the "
            "page, close-up, no voice", 0.8),
    "megafono": ("Megaphone bullhorn switching on: short electronic feedback squeal and a quick attention siren "
                 "whoop, no voice", 0.9),
    # el dado gigante del tablero (una marca de finanzas f17, 28-oct-2026)
    "dado": ("A single big wooden board game die thrown onto a wooden table: it tumbles and rolls three or four quick "
             "clacks and settles with a final knock, close-up, no voice", 1.2),
}

# ---- ampliación del 26-oct-2026 ------------------------------------------------------------------------------------
# Un tercer valor opcional son parámetros extra de la API (aquí `loop`: el ambiente empalma consigo mismo, sin corte).
# Ambientes de 6-10 s para poner DEBAJO de una escena entera (animación con `sonido: <nombre>` y `sonido_db: -6`…; la
# capa de efectos los lleva todos al mismo volumen medio que un clic, así que bajarlos es cosa de `sonido_db`).
_BUCLE = {"loop": True}
CATALOGO.update({
    "autovia": ("Highway traffic ambience: a steady rush of cars and trucks passing at speed on a motorway, continuous "
                "road noise and tyre hiss, no music, no voices", 8, _BUCLE),
    "atasco": ("Traffic jam ambience: many car engines idling at low rpm, slow stop-and-go creeping, an occasional "
               "distant car horn beep, city background, no music, no voices", 8, _BUCLE),
    "sirena_ambulancia": ("Ambulance siren approaching from far away and passing by, European two-tone nee-naw siren "
                          "getting louder with Doppler effect, city street, no voices", 8),
    "sirena_policia": ("Police car siren wailing as it speeds past on a city street, European two-tone siren, Doppler "
                       "effect fading away, no voices", 6),
    "oficina": ("Busy open-plan office ambience: soft keyboard typing, a distant phone ringing now and then, quiet "
                "murmur of colleagues, air conditioning hum, no music", 8, _BUCLE),
    "juzgado": ("Courthouse corridor ambience: low echoing murmur of people talking, footsteps on a marble floor, doors "
                "in the distance, large reverberant hall, no intelligible words", 8, _BUCLE),
    "bar_madrid": ("Lively Spanish tapas bar ambience: chatter of customers, clinking glasses and plates, coffee machine "
                   "hiss, no music, no intelligible words", 8, _BUCLE),
    "calle_madrid": ("Busy downtown Madrid street ambience: city traffic in the background, footsteps of passers-by, a "
                     "scooter passing, faint chatter, no music", 8, _BUCLE),
    "metro": ("Subway station ambience: a metro train arriving with brakes squealing, doors opening with a beep chime, "
              "crowd murmur and footsteps, no spoken announcements", 8),
    "aeropuerto": ("Airport terminal ambience: big echoing hall, a soft announcement chime, rolling suitcases, crowd "
                   "murmur, no intelligible words, no music", 8, _BUCLE),
    "avion_despega": ("Passenger jet airplane taking off: engines spooling up and roaring along the runway, then lifting "
                      "into the air, powerful rising jet noise, exterior view", 10),
    "olas": ("Gentle ocean waves rolling and washing onto a sandy beach, foamy hiss of surf, a few seagulls far away, "
             "calm and relaxing", 8, _BUCLE),
    "lluvia": ("Steady rain falling on a city street, soft constant patter on pavement and cars, calm, no thunder", 8,
               _BUCLE),
    "viento": ("Wind blowing steadily through trees and an open field, soft gusts and rustling leaves, outdoors", 8,
               _BUCLE),
    "multitud": ("Large crowd ambience in a city square: constant murmur of many people talking, laughing and moving, "
                 "indistinct voices, no music", 8, _BUCLE),
    "obra": ("Construction site ambience: a jackhammer in bursts, hammering on metal, distant machinery and a truck "
             "reversing beep, no music", 8, _BUCLE),
    "supermercado": ("Supermarket ambience: shopping carts rolling, barcode scanners beeping at the checkout, soft crowd "
                     "murmur, refrigerator hum, no music", 8, _BUCLE),
    "colegio": ("School playground ambience: many children playing and shouting in the distance, then a school bell "
                "ringing, no intelligible words", 8),
    "tren": ("Train travelling on railway tracks, rhythmic clickety-clack of wheels on rails, interior rumble, steady",
             8, _BUCLE),
    "cocina": ("Busy restaurant kitchen ambience: food sizzling in a hot pan, knife chopping, pots and pans clanking, "
               "extractor fan hum, no music, no voices", 8, _BUCLE),
    "restaurante": ("Restaurant dining room ambience: a steady continuous soft murmur of diners with very faint cutlery in "
                    "the background, smooth and even, no loud clinks, no music, no intelligible words", 8, _BUCLE),
    "hospital": ("Hospital corridor ambience: a patient monitor beeping softly, distant footsteps and a rolling trolley, "
                 "muted murmur, a soft chime, no voices", 8, _BUCLE),
    "pajaros": ("Morning birdsong in a park: various birds chirping and tweeting, soft breeze, peaceful", 8, _BUCLE),
    "tormenta": ("Thunderstorm ambience: heavy rain with deep rolling thunder rumbles, dramatic but not too loud", 8),
    "estadio": ("Football stadium crowd ambience: thousands of fans chanting indistinctly with drums, a rising cheer and "
                "roar, no intelligible words", 8),
    "mercado": ("Open-air street market ambience: vendors calling in the distance, murmur of shoppers, plastic bags "
                "rustling and coins, no intelligible words", 8, _BUCLE),
    "cafeteria": ("Cafe ambience: espresso machine steaming and grinding beans, cups and saucers clinking, soft murmur, "
                  "no music", 8, _BUCLE),
    "calle_noche": ("Quiet city street at night: distant traffic hum, crickets, an occasional car passing, a far-off dog "
                    "bark, calm", 8, _BUCLE),
    "biblioteca": ("Library ambience: steady quiet room tone with a soft hush and a faint occasional page rustle, smooth and "
                   "even, no loud sounds", 8, _BUCLE),
    "claxon": ("Car horn: two short honks, urban, a bit impatient, no voices", 1.5),
    "frenazo": ("Car tyres screeching in a hard emergency brake on asphalt, skidding to a halt, no crash", 2.0),
    # oficina
    "caja_registradora": ("Old-fashioned cash register: the key press, bell ring and drawer sliding open, crisp "
                          "close-up", 1.5),
    "maquina_escribir": ("Vintage mechanical typewriter typing a line of text rapidly, ending with the carriage return "
                         "bell ding, close-up", 2.5),
    "teclado": ("Computer keyboard typing quickly, soft mechanical keys, close-up, steady fast typing", 2.5),
    "impresora": ("Office inkjet printer printing a page: motor whirring and paper feeding through, close-up", 3),
    "grapadora": ("Office stapler: a single firm staple punch, close-up", 0.6),
    "calculadora": ("Desk calculator keys pressed quickly in sequence, small plastic key clicks, ending with a beep", 1.5),
    "datafono": ("Card payment terminal: contactless tap beep followed by a short approval chime, close-up", 1.2),
    # casa y calle
    "telefono": ("Classic office telephone ringing, two ring cycles, clear bell ring", 3),
    "puerta_abre": ("Wooden door opening with a short creak and a latch click, close-up", 1.5),
    "puerta_cierra": ("Wooden door closing with a solid thud and a latch click", 1.0),
    "cerrojo": ("Metal door deadbolt lock turning with a firm clunk, close-up", 1.0),
    # a19 (7-nov-2026): el vestuario del turno de noche
    "taquilla": ("Metal locker door swung open hard: a loud sheet-metal bang and a short tinny rattle of the thin steel "
                 "door, close-up, gym changing room", 1.0),
    "reloj_fichar": ("Mechanical time clock punching a paper time card: a sharp heavy mechanical clack-chunk with a "
                     "tiny bell ding, close-up", 0.8),
    "timbre": ("Doorbell ding-dong, two-tone chime, friendly", 1.5),
    "llaves": ("Bunch of metal keys jingling and rattling in a hand, close-up", 1.5),
    "pasos_rapidos": ("Quick hurried footsteps on pavement, leather shoes, someone hurrying, about eight steps", 2.0),
    "ascensor": ("Elevator arriving: a soft ding chime and the doors sliding open", 1.5),
    "coche_pasa": ("A single car passing by quickly on a road from left to right, whoosh with a Doppler engine effect",
                   2.5),
    "coche_arranca": ("Car engine starting: key turn, starter cranking and the engine catching, then idling", 3),
    "maleta": ("Suitcase on wheels rolling quickly across a tiled floor, travel", 2.5),
    "esposas": ("Metal handcuffs closing with a ratchet clicking sound, close-up", 1.0),
    "cristal": ("Shop window glass shattering: one loud sharp crash right at the very start and shards of glass "
                "tinkling down onto the pavement, close-up, no voices", 1.5),
    "copas": ("Clinking two wine glasses together, a loud clear glass clink ting, close-up, bright", 1.2),
    "cubiertos": ("Knife and fork cutlery clinking on a ceramic plate, a few quick scrapes, close-up", 1.5),
    # dinero y papeles
    "monedas_hucha": ("A handful of coins dropping one after another into a ceramic piggy bank, clink clink clink with "
                      "a hollow ring, close-up", 1.5),
    "billetes": ("Counting a stack of paper banknotes quickly with the fingers, crisp paper riffle, close-up", 1.5),
    "papel_arruga": ("A sheet of paper being crumpled into a ball in a hand, crisp crinkle, close-up", 1.0),
    "tijeras": ("Scissors snipping through paper, two quick clean cuts, close-up", 1.0),
    "cremallera": ("Zipper being zipped up fast on a bag, close-up", 1.0),
    # gesto `sello` de la mascota (el brazo con el sello en alto): más suave que `sello`, que es el golpe del sello de veredicto
    "sello_goma": ("Rubber stamp tapped on an ink pad then pressed on paper, two clear soft thuds, close-up", 0.8),
    # interfaz
    "cronometro": ("Stopwatch: a mechanical click to start, then fast steady ticking for two seconds, then a final click "
                   "to stop, silence after the stop click, close-up", 3),
    "alarma": ("Alarm clock ringing, short rapid bell rattle, playful, ends abruptly after a few rings", 2),
    "campana_acierto": ("Bright cheerful success bell ding, a single clear bell chime with a short shimmering tail, UI "
                        "sound", 1.0),
    "zumbido_error": ("Soft electronic error buzz, two short low buzzes, UI error sound, not harsh", 0.8),
    "notif_mensaje": ("Smartphone message received: a soft double pop and a gentle bubble ping, friendly, UI sound", 0.8),
    "notif_alerta": ("Smartphone alert notification: urgent but pleasant rising two-note chime, UI sound", 0.8),
    "notif_campana": ("Soft glassy bell chime notification, a single airy ding, UI sound", 1.0),
    # efectos de movimiento de explica (mapeados en SONIDO_POR_EFECTO): rellena, ruta, mueve
    "bloque_clic": ("Six soft rounded wooden marimba blips in a quick even rhythm, each the same volume, gentle and warm with "
                    "a short soft decay, like blocks clicking into place one after another, cartoon progress sound", 1.2),
    "barrido": ("Long smooth airy sweep whoosh, gradually rising then fading away, like a vehicle gliding along a curved "
                "path, soft and gentle", 2.0),
    "desliza": ("Short soft slide, a quick gentle swish of an object sliding a short distance and settling, light and "
                "subtle", 0.5),
    # b41 (barcelona, 20-nov-2026): la persiana metálica de una tienda que sube al abrir
    "persiana": ("Metal roller shutter of a small shop being rolled up quickly, rattling corrugated steel slats, "
                 "short, close-up, no voices", 1.2),
    # variantes de los que más se repiten en un vídeo (`<nombre>_2`, `<nombre>_3`): escenas.capa_sfx alterna entre
    # el base y sus variantes según el segundo del efecto
    "pop_2": ("Soft bubbly UI pop, slightly higher pitch, short and clean, no reverb, social media video sound effect",
              0.5),
    "pop_3": ("Soft rounded water-drop style UI pop, slightly lower pitch, clear and audible, short and clean, no reverb", 0.5),
    "whoosh_2": ("Quick soft whoosh swipe transition, airy, rising in pitch, short, modern video editing sound", 0.6),
    "whoosh_3": ("Quick light whoosh swipe, falling in pitch, subtle, short, modern video editing sound", 0.6),
    "entra_2": ("Very short subtle swoosh of an object sliding in from the side, light and soft, a bit lower", 0.5),
    "entra_3": ("Very short subtle airy swoosh of an object sliding in with a tiny whistle, light and soft", 0.5),
    "tick_2": ("Crisp mouse click, a single clear sharp click right at the start, slightly softer", 0.5),
    "tick_3": ("Crisp keyboard key tap click, short and clean, single", 0.5),
    "contador_2": ("Fast digital counter ticking up quickly, then a soft chime ringing out and fading to silence, "
                   "slightly higher pitched", 1.8),
    "contador_3": ("Quick electronic number counter rolling up with many tiny ticks, then a soft ding that rings out "
                   "and fades to silence", 1.8),
    "sello_2": ("Rubber stamp slammed onto a paper document on a wooden desk, one punchy thump right at the very start, "
                "slightly lighter", 0.8),
    "sello_3": ("Loud heavy rubber stamp banging down on a stack of paper, powerful single thud, close-up", 0.8),
})

# ---- ampliación del 27-oct-2026 ------------------------------------------------------------------------------------
# Ambientes para los mundos nuevos (ESCENAS_SKILL.md, «Cada vídeo, su mundo»): mismas reglas que los del 26-oct (8 s,
# empalman consigo mismos, debajo de una escena con `sonido: <nombre>` y `sonido_db` negativo).
CATALOGO.update({
    "nieve_viento": ("Snowy mountain ambience: cold wind gusting and whistling over fresh snow, light snow hiss, "
                     "lonely and wintry, no music, no voices", 8, _BUCLE),
    "bosque": ("Forest ambience: leaves rustling in a soft breeze, a few woodland birds, a distant woodpecker, a "
               "twig snapping now and then, peaceful, no music, no voices", 8, _BUCLE),
    "montana": ("High mountain ambience: wide open air with a steady soft wind, distant cowbells on an alpine meadow, a "
                "far-off bird of prey call, calm and spacious, no music, no voices", 8, _BUCLE),
    "fabrica": ("Factory floor ambience: rhythmic industrial machines stamping and clanking, a conveyor belt rolling, "
                "hissing pneumatic air, a large reverberant hall, no music, no voices", 8, _BUCLE),
    "campanas_iglesia": ("Church bells ringing in a town square: several large bronze bells pealing in a steady "
                         "rhythm with a long resonant ring, birds and a quiet square below, no music, no voices", 8,
                         _BUCLE),
    "museo": ("Museum gallery ambience: quiet large reverberant hall, soft slow footsteps on a wooden floor, a faint "
              "distant murmur of visitors, a soft cough far away, calm, no intelligible words, no music", 8, _BUCLE),
    "piscina": ("Public swimming pool ambience: water splashing, swimmers paddling, a lifeguard whistle far away, "
                "echoing indoor pool hall with children playing in the distance, no intelligible words, no music", 8,
                _BUCLE),
    "gimnasio": ("Gym ambience: weights and dumbbells clanking, treadmill belts running, a rowing machine whooshing, "
                 "faint grunts of effort, no music, no intelligible words", 8, _BUCLE),
    "discoteca_lejos": ("A nightclub heard from the street outside: muffled thumping four-on-the-floor bass coming "
                        "through the walls, faint crowd murmur at the door, night street air, no clear melody, no "
                        "intelligible words", 8, _BUCLE),
    "puerto": ("Seaport harbour ambience: water lapping against the docks, seagulls crying, ropes creaking on moored "
               "boats, a distant ship horn, light wind, no music, no voices", 8, _BUCLE),
    "cabina_avion": ("Airplane cabin ambience during a flight: steady low engine drone and air hiss, a soft seatbelt "
                     "chime now and then, quiet passengers, no announcements, no intelligible words", 8, _BUCLE),
    "estacion_autobuses": ("Bus station ambience: big diesel buses idling and pulling out with an air brake hiss, "
                           "doors folding open, rolling suitcases, crowd murmur, no spoken announcements, no "
                           "intelligible words", 8, _BUCLE),
    "feria": ("Funfair ambience at a town fair: a carousel and rides whirring, a fairground organ far in the background, "
              "children laughing and shouting, crowd murmur, a ride bell ringing, no intelligible words", 8, _BUCLE),
    "pueblo": ("Spanish village morning ambience: a rooster crowing in the distance, dogs barking far away, a few "
               "birds, a church bell tolling once very far, a quiet street, calm, no music, no voices", 8, _BUCLE),
    "parque_ninos": ("Children's playground in a city park: kids laughing and playing, a squeaky swing, a slide, "
                     "parents murmuring, birds in the trees, no intelligible words, no music", 8, _BUCLE),
    "sala_espera": ("Waiting room ambience at a public office: quiet murmur, a chair creaking, a page turning, and the "
                    "two-tone electronic ding of the turn number display calling the next ticket, no spoken words, no "
                    "music", 8, _BUCLE),
    "comisaria": ("Police station front desk ambience: telephones ringing, a radio crackling with indistinct chatter, "
                  "keyboard typing, a heavy door buzzing open, murmur, no intelligible words, no music", 8, _BUCLE),
    "fluorescente": ("Empty staff changing room at night: the steady low electrical hum and faint buzz of old fluorescent "
                     "tube lights, an occasional tiny flicker tick, a distant ventilation drone, no voices, no music", 8,
                     _BUCLE),
    "chimenea": ("Cozy fireplace ambience: a wood fire crackling and popping steadily, logs shifting softly, warm and "
                 "calm, close-up, no music, no voices", 8, _BUCLE),
    "lluvia_ventana": ("Rain on a window heard from inside a quiet room: raindrops tapping and running down the glass, "
                       "a soft steady patter, cozy, no thunder, no music", 8, _BUCLE),
    "mercadillo_navidad": ("Christmas market ambience at night: festive crowd murmur, little bells jingling on the "
                           "stalls, mugs clinking, a distant carousel, cheerful and cozy, no recognizable song, no "
                           "intelligible words", 8, _BUCLE),
    "centro_comercial": ("Shopping mall ambience: large echoing indoor space, crowd murmur, footsteps, shopping bags "
                         "rustling, an escalator humming, no music, no announcements, no intelligible words", 8, _BUCLE),
    "chiringuito": ("Beach bar ambience: sea waves in the background, ice clinking in glasses, a blender whirring "
                    "briefly, relaxed chatter and laughter, seagulls, no music, no intelligible words", 8, _BUCLE),
    "terraza_bar": ("Outdoor cafe terrace on a city square in the evening: relaxed chatter, cutlery and glasses "
                    "clinking on metal tables, a waiter placing plates, distant traffic, no music, no intelligible "
                    "words", 8, _BUCLE),
    "trafico_lluvia": ("City traffic in the rain: cars driving through wet streets with tyre splash and hiss, rain "
                       "falling steadily, a windscreen wiper rhythm, a far car horn, no music, no voices", 8, _BUCLE),
    # notaria: con «very calm and silent» salió muda (27-oct); ahora el reloj y el papel, claros
    "notaria": ("Formal notary office ambience: a wall clock ticking clearly, papers being shuffled and stacked, a "
                "fountain pen scratching on paper, a soft air conditioning hum, calm, no voices, no music", 8, _BUCLE),
    "aula": ("Classroom ambience: chalk writing on a blackboard, students' chairs scraping, pages turning, quiet "
             "murmur of pupils, a pencil tapping, no intelligible words, no music", 8, _BUCLE),
    # golpes y transiciones para el gancho y los datos
    "riser": ("Cinematic tension riser: a whooshing rising swell with ascending pitch building up fast and stopping "
              "abruptly at the peak, modern trailer sound effect, no music", 2.5),
    "impacto_grave": ("Deep cinematic boom impact: a single heavy low hit with a sub bass rumble tail, trailer sound "
                      "effect, powerful but short", 1.5),
    "revelacion": ("Shimmering reveal sting: a short reverse cymbal swell ending in a bright sparkling chime hit, magical "
                   "discovery moment, no voice", 1.5),
    "glitch": ("Digital glitch stutter: short distorted data corruption bursts and electronic buzz clicks, modern video "
               "glitch transition", 0.8),
    "disco_raya": ("A vinyl record needle dragged across a spinning record with a long harsh scrape, then the turntable "
                   "winding down to a dead stop like a tape stop slowdown, the moment a myth falls apart", 1.5),
    "drone_suspense": ("Low dark suspense drone: a steady ominous low hum with a faint high eerie tone on top, slow "
                       "subtle movement, no melody, no beat", 8, _BUCLE),
    "latido": ("Heartbeat: a steady tense human heartbeat, deep double thump lub-dub at about 80 beats per minute, "
               "close and clear, no music", 4, _BUCLE),
    "cuenta_atras": ("Countdown timer: three short electronic beeps one second apart followed by one longer higher "
                     "beep, clean digital sound", 3.5),
    "camara_vertical": ("Fast vertical camera swoosh: a smooth airy whoosh sweeping by as if the camera pans quickly up "
                        "or down, with a soft low rumble, modern transition", 1.2),
    "sello_pasaporte": ("Passport control stamp: an ink stamp thunked firmly onto a passport page at a border desk, "
                        "then the passport snapping shut, close-up", 0.8),
    "escaner": ("Scanning beam: an electronic scanner light sweeping across a document with a rising and falling hum, "
                "ending with a soft confirming beep", 1.5),
    # rec_movil: con «one short beep» (0,6 y 0,8 s) salió mudo dos veces (27-oct); pedido como dos tonos, más largo
    "rec_movil": ("Phone camera record button pressed: a bright two-tone electronic chirp, bip-bip, followed by a soft "
                  "mechanical click, clearly audible, modern smartphone UI sound effect", 1.0),
    "like": ("Social media like notification: a soft bubbly pop with a tiny sparkling heart chime, bright and "
             "satisfying, UI sound", 0.6),
    "caja_fuerte": ("Safe opening: the combination dial clicking as it turns, a heavy metal lock releasing with a clunk "
                    "and the thick steel door swinging open with a low creak, close-up", 2.5),
    "timbre_bici": ("Bicycle bell: two quick bright metallic rings, ring ring, close and clear", 1.2),
    "papel_rasga": ("A sheet of paper being torn in half quickly, one crisp ripping tear, close-up", 1.0),
    # a21 (7-nov-2026): la campana de ronda del combate en el hangar
    "campana_ring": ("Boxing ring bell: three fast loud metallic dings of a boxing round bell, ding ding ding, bright brass "
                     "ring with a short ringing tail, close-up, no crowd", 1.5),
    # clip comentado (16-nov-2026, engine/production/clip_comentado.py): el vídeo ajeno se para y vuelve a sonar
    "pausa_clip": ("Video paused: a firm plastic remote control button click immediately followed by a short descending "
                   "tape-stop sound as playback halts, clean and clear, modern video editing effect", 0.9),
    "play_clip": ("Video resumes: a crisp plastic play button click followed by a quick rising tape-start whir as "
                  "playback speeds back up, clean and clear, modern video editing effect", 0.8),
})


def generar(nombre: str, prompt: str, seg: float, clave: str, extra: dict | None = None) -> Path:
    for intento in range(8):   # 429 = demasiadas a la vez (las voces de otra sesión también cuentan): espera y repite
        r = requests.post("https://api.elevenlabs.io/v1/sound-generation",
                          headers={"xi-api-key": clave, "Content-Type": "application/json"},
                          json={"text": prompt, "duration_seconds": seg, "prompt_influence": 0.6, **(extra or {})},
                          timeout=180)
        if r.status_code != 429 or intento == 7:
            break
        time.sleep(10)
    if r.status_code != 200:
        raise RuntimeError(f"{nombre}: {r.status_code} {r.text[:200]}")
    dest = DEST / f"{nombre}.mp3"
    dest.write_bytes(r.content)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehacer", nargs="*", default=[])
    ap.add_argument("--solo", nargs="*", default=[], help="genera solo estos (los que falten, o los de --rehacer)")
    a = ap.parse_args()
    load_dotenv(REPO / ".env", override=True)
    clave = os.environ.get("ELEVENLABS_API_KEY")
    if not clave:
        print("Falta ELEVENLABS_API_KEY en .env")
        return 1
    DEST.mkdir(parents=True, exist_ok=True)
    pendientes = [(n, *v) for n, v in CATALOGO.items()
                  if (not a.solo or n in a.solo) and (not (DEST / f"{n}.mp3").exists() or n in a.rehacer)]

    def uno(p):
        nombre, prompt, seg, *extra = p
        try:
            return f"ok {generar(nombre, prompt, seg, clave, extra[0] if extra else None).name}"
        except Exception as e:  # noqa: BLE001 (uno que falla no tira los demás)
            return f"FALLO {nombre}: {e}"
    # 27-oct-2026: la API respondió 429 «máximo 2 peticiones a la vez» con 3 (en música); de 2 en 2 y, si aun así
    # salta, generar() espera y repite
    with ThreadPoolExecutor(max_workers=2) as pool:
        resultados = list(pool.map(uno, pendientes))
    print("\n".join(resultados))
    return 1 if any(r.startswith("FALLO") for r in resultados) else 0


if __name__ == "__main__":
    raise SystemExit(main())
