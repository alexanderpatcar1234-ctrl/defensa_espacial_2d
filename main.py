# main.py
# DEFENSA ESPACIAL 2D
# Soporta 1P Local, 2P Mismo Teclado (J2 con Flechas + Clic Izq/Der) y 2P en Red Local (LAN Host/Cliente).

import asyncio
import array
import json
import math
from pathlib import Path
import random
import pygame

from config import (
    ANCHO,
    ALTO,
    FPS,
    NEGRO_ESPACIO,
    BLANCO,
    CELESTE,
    CELESTE_OSCURO,
    AZUL_HUD,
    ROJO,
    AMARILLO,
    VERDE,
    GRIS,
    MORADO,
    DORADO,
    VIDAS_INICIALES,
    VIDAS_MAXIMAS,
    INVULNERABILIDAD_MS,
    DURACION_ESCUDO_MS,
    INTERVALO_DISPARO,
    DURACION_LASER_MS,
    ENFRIAMIENTO_LASER_MS,
    MAX_MISILES,
    MISILES_INICIALES,
    INTERVALO_MISIL,
    PROB_RECOMPENSA_METEORITO,
    PROB_RECOMPENSA_ENEMIGO,
    PUNTOS_METEORITO,
    PUNTOS_ENEMIGO,
    PUNTOS_ENEMIGO_RESISTENTE,
    PUNTOS_RECOMPENSA,
    PUNTOS_JEFE_BASE,
    BONO_NIVEL,
    BONO_VIDA_FINAL,
    MEJORAS_NAVE,
    MODELOS_NAVE,
    NIVELES,
    USUARIOS_PREDEFINIDOS,
    JEFES_TIPOS,
)

from entidades import (
    Nave,
    Disparo,
    RayoLaser,
    MisilSeguidor,
    Meteorito,
    Enemigo,
    JefeFinal,
    DisparoEnemigo,
    Recompensa,
    Explosion,
    cargar_imagen,
)

from red_lan import ServidorLAN, ClienteLAN, obtener_ip_local, PUERTO_LAN

BASE = Path(__file__).resolve().parent
RUTA_SONIDOS = BASE / "assets" / "sonidos"
RUTA_PUNTAJES = BASE / "puntajes.json"


def cargar_ranking():
    if RUTA_PUNTAJES.exists():
        try:
            with open(RUTA_PUNTAJES, "r", encoding="utf-8") as f:
                datos = json.load(f)
                if isinstance(datos, dict) and "CAMPAÑA" in datos and "INFINITO" in datos:
                    return datos
        except (OSError, json.JSONDecodeError):
            pass
    return {"CAMPAÑA": [], "INFINITO": []}


def guardar_puntaje(modo, usuario, puntos, ronda):
    if puntos <= 0:
        return
    ranking = cargar_ranking()
    lista = ranking.get(modo, [])
    lista.append({"usuario": usuario.strip() or "PILOTO", "puntos": int(puntos), "ronda": int(ronda)})
    lista.sort(key=lambda item: item["puntos"], reverse=True)
    ranking[modo] = lista[:5]
    try:
        with open(RUTA_PUNTAJES, "w", encoding="utf-8") as f:
            json.dump(ranking, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def obtener_config_ronda(modo, indice_ronda, factor_cantidad=1.0):
    if modo == "CAMPAÑA":
        base = dict(NIVELES[min(indice_ronda, len(NIVELES) - 1)])
        base["objetivo"] = int(base["objetivo"] * factor_cantidad)
        return base

    ronda = indice_ronda + 1
    return {
        "nombre": f"RONDA {ronda}",
        "objetivo": int((12 + ronda * 3) * factor_cantidad),
        "intervalo_meteorito": max(260, int((820 - ronda * 32) / factor_cantidad)),
        "velocidad_meteorito": min(2.4, 1.05 + ronda * 0.06),
        "intervalo_enemigo": max(650, int((1500 - ronda * 45) / factor_cantidad)) if ronda >= 2 else 0,
        "velocidad_enemigo": min(230, 110 + ronda * 6),
        "resistencia_enemigo": 1 if ronda < 3 else (2 if ronda < 7 else 3),
        "disparos_enemigos": ronda >= 3,
    }


def cargar_sonidos():
    sonidos = {}
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    except pygame.error:
        return sonidos

    archivos = {
        "disparo": "disparo.wav",
        "laser": "laser.wav",
        "misil_lanzar": "misil.wav",
        "explosion": "explosion.wav",
        "explosion_misil": "explosion_misil.wav",
        "dano": "dano.wav",
        "recompensa": "recompensa.wav",
        "nivel": "nivel.wav",
    }

    for clave, nombre_archivo in archivos.items():
        ruta = RUTA_SONIDOS / nombre_archivo
        if ruta.exists():
            try:
                sonidos[clave] = pygame.mixer.Sound(str(ruta))
            except pygame.error:
                pass

    frecuencia = 22050

    def _respaldo_grave(duracion_s, freq_ini, freq_fin, ganancia=0.55):
        n = max(1, int(frecuencia * duracion_s))
        buf = array.array("h")
        fase = 0.0
        lp = 0.0
        for i in range(n):
            t = i / n
            freq = freq_ini * ((freq_fin / max(1.0, freq_ini)) ** t)
            fase += (2.0 * math.pi * freq) / frecuencia
            pulso = math.sin(fase) + 0.45 * math.sin(2.0 * fase)
            ruido = random.uniform(-1.0, 1.0)
            lp = lp + 0.14 * (ruido - lp)
            env = (1.0 - t) ** 1.6
            val = math.tanh((pulso * 0.7 + lp * 1.8) * env * ganancia)
            buf.append(max(-32767, min(32767, int(val * 32767))))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    respaldos = {
        "disparo": _respaldo_grave(0.11, 210.0, 68.0, 0.50),
        "laser": _respaldo_grave(0.38, 260.0, 72.0, 0.65),
        "misil_lanzar": _respaldo_grave(0.24, 190.0, 65.0, 0.60),
        "explosion": _respaldo_grave(0.55, 110.0, 28.0, 0.85),
        "explosion_misil": _respaldo_grave(0.80, 125.0, 24.0, 1.0),
        "dano": _respaldo_grave(0.45, 130.0, 32.0, 0.85),
        "recompensa": _respaldo_grave(0.18, 320.0, 640.0, 0.45),
        "nivel": _respaldo_grave(0.35, 280.0, 560.0, 0.50),
    }

    for clave, snd in respaldos.items():
        sonidos.setdefault(clave, snd)

    return sonidos


async def main():
    pygame.init()
    pantalla_completa = True
    pantalla = pygame.display.set_mode((ANCHO, ALTO), pygame.FULLSCREEN | pygame.SCALED)
    pygame.display.set_caption("Defensa Espacial 2D")
    reloj = pygame.time.Clock()
    sonidos = cargar_sonidos()

    def alternar_pantalla_completa():
        nonlocal pantalla, pantalla_completa
        pantalla_completa = not pantalla_completa
        if pantalla_completa:
            pantalla = pygame.display.set_mode((ANCHO, ALTO), pygame.FULLSCREEN | pygame.SCALED)
        else:
            pantalla = pygame.display.set_mode((ANCHO, ALTO))

    def reproducir(nombre):
        snd = sonidos.get(nombre)
        if snd is not None:
            snd.play()

    fuente = pygame.font.Font(None, 32)
    fuente_grande = pygame.font.Font(None, 66)
    fuente_titulo = pygame.font.Font(None, 74)
    fuente_mediana = pygame.font.Font(None, 36)
    fuente_pequena = pygame.font.Font(None, 22)

    previews_j1 = [cargar_imagen(f"nave_{m['id']}_lvl2.png", (76, 76)) for m in MODELOS_NAVE]
    previews_j2 = [cargar_imagen(f"nave2_{m['id']}_lvl2.png", (76, 76)) for m in MODELOS_NAVE]
    iconos_vida_j1 = [cargar_imagen(f"nave_{m['id']}_lvl1.png", (20, 20)) for m in MODELOS_NAVE]
    iconos_vida_j2 = [cargar_imagen(f"nave2_{m['id']}_lvl1.png", (20, 20)) for m in MODELOS_NAVE]

    sprites_naves_cache = {}
    for jug_num, pref in ((1, "nave"), (2, "nave2")):
        for m_idx, mod in enumerate(MODELOS_NAVE):
            for lvl in (1, 2, 3):
                sprites_naves_cache[(jug_num, m_idx, lvl)] = cargar_imagen(
                    f"{pref}_{mod['id']}_lvl{lvl}.png", MEJORAS_NAVE[lvl - 1]["tamano"]
                )

    sprite_meteorito_base = cargar_imagen("meteorito.png")
    sprite_enemigo_normal = cargar_imagen("enemigo.png", (74, 64))
    sprite_enemigo_res = cargar_imagen("enemigo_resistente.png", (88, 76))
    sprites_jefes_cache = {}
    for j_idx, j_data in enumerate(JEFES_TIPOS):
        sprites_jefes_cache[(j_idx, True)] = cargar_imagen(j_data["imagen"], (280, 170))
        sprites_jefes_cache[(j_idx, False)] = cargar_imagen(j_data["imagen"], (int(280 * 0.78), int(170 * 0.78)))

    img_bala_j1_base = pygame.Surface((16, 38), pygame.SRCALPHA)
    pygame.draw.ellipse(img_bala_j1_base, (30, 170, 255, 110), (0, 0, 16, 38))
    pygame.draw.ellipse(img_bala_j1_base, CELESTE, (3, 3, 10, 32))
    pygame.draw.ellipse(img_bala_j1_base, BLANCO, (6, 7, 4, 24))

    img_bala_j2_base = pygame.Surface((16, 38), pygame.SRCALPHA)
    pygame.draw.ellipse(img_bala_j2_base, (20, 175, 95, 110), (0, 0, 16, 38))
    pygame.draw.ellipse(img_bala_j2_base, (110, 255, 170), (3, 3, 10, 32))
    pygame.draw.ellipse(img_bala_j2_base, BLANCO, (6, 7, 4, 24))

    img_bala_enemiga_base = pygame.Surface((12, 26), pygame.SRCALPHA)
    pygame.draw.ellipse(img_bala_enemiga_base, (*ROJO, 130), (0, 0, 12, 26))
    pygame.draw.ellipse(img_bala_enemiga_base, ROJO, (2, 2, 8, 22))
    pygame.draw.ellipse(img_bala_enemiga_base, (255, 210, 190), (4, 5, 4, 16))

    img_misil_base = pygame.Surface((28, 44), pygame.SRCALPHA)
    pygame.draw.polygon(img_misil_base, (220, 60, 60), [(14, 2), (21, 13), (21, 32), (7, 32), (7, 13)])
    pygame.draw.polygon(img_misil_base, (255, 190, 120), [(14, 2), (19, 12), (9, 12)])
    pygame.draw.polygon(img_misil_base, (150, 35, 45), [(7, 22), (1, 34), (7, 32)])
    pygame.draw.polygon(img_misil_base, (150, 35, 45), [(21, 22), (27, 34), (21, 32)])
    pygame.draw.polygon(img_misil_base, (255, 115, 20), [(9, 32), (14, 43), (19, 32)])
    pygame.draw.polygon(img_misil_base, AMARILLO, [(11, 32), (14, 39), (17, 32)])

    icono_misil = pygame.Surface((16, 24), pygame.SRCALPHA)
    pygame.draw.polygon(icono_misil, ROJO, [(8, 2), (13, 9), (13, 19), (3, 19), (3, 9)])
    pygame.draw.polygon(icono_misil, AMARILLO, [(5, 19), (8, 23), (11, 19)])
    icono_misil = pygame.transform.rotate(icono_misil, -25)

    estrellas = [
        [
            float(random.randint(0, ANCHO - 1)),
            float(random.randint(0, ALTO - 1)),
            random.randint(18, 95),
            random.choice([1, 1, 1, 2]),
            random.choice([(255, 255, 255), (190, 225, 255), (220, 200, 255)]),
        ]
        for _ in range(180)
    ]

    estado = "MENU"
    indice_usuario_j1 = 0
    indice_usuario_j2 = 1 if len(USUARIOS_PREDEFINIDOS) > 1 else 0
    nombre_j1 = USUARIOS_PREDEFINIDOS[indice_usuario_j1]
    nombre_j2 = USUARIOS_PREDEFINIDOS[indice_usuario_j2]
    editando_campo = ""

    modelo_j1_idx = 0
    modelo_j2_idx = 1

    modo_juego = "CAMPAÑA"
    modalidad = "2P_HOST"
    ip_host_input = obtener_ip_local()
    mi_ip_local = obtener_ip_local()
    mensaje_red = ""

    servidor_lan = None
    cliente_lan = None
    sonidos_cola_lan = []
    pendiente_laser_cli = False
    pendiente_misil_cli = False

    ranking_cache = cargar_ranking()
    ui_rects = {}
    arenas = []
    jugadores = {}
    puntaje_guardado = False

    def registrar_sonido(nombre):
        reproducir(nombre)
        if modalidad == "2P_HOST" and servidor_lan is not None and servidor_lan.conectado:
            sonidos_cola_lan.append(nombre)

    async def cerrar_red():
        nonlocal servidor_lan, cliente_lan
        if servidor_lan is not None:
            await servidor_lan.cerrar()
            servidor_lan = None
        if cliente_lan is not None:
            await cliente_lan.cerrar()
            cliente_lan = None

    def confirmar_edicion():
        nonlocal editando_campo, nombre_j1, nombre_j2, ip_host_input
        if editando_campo == "j1" and not nombre_j1.strip():
            nombre_j1 = USUARIOS_PREDEFINIDOS[indice_usuario_j1]
        elif editando_campo == "j2" and not nombre_j2.strip():
            nombre_j2 = USUARIOS_PREDEFINIDOS[indice_usuario_j2]
        elif editando_campo == "ip" and not ip_host_input.strip():
            ip_host_input = mi_ip_local
        editando_campo = ""

    def iniciar_edicion(campo):
        nonlocal editando_campo, nombre_j1, nombre_j2, ip_host_input
        if editando_campo and editando_campo != campo:
            confirmar_edicion()
        editando_campo = campo
        if campo == "j1":
            nombre_j1 = ""
        elif campo == "j2":
            nombre_j2 = ""
        elif campo == "ip":
            ip_host_input = ""

    def es_dos_jugadores():
        return modalidad in ("2P_LOCAL", "2P_HOST", "2P_CLIENT")

    def es_pantalla_dividida():
        return es_dos_jugadores() and modo_juego == "INFINITO"

    def crear_arena(arena_id, x_min, x_max, ids_jugadores):
        return {
            "id": arena_id,
            "x_min": x_min,
            "x_max": x_max,
            "jugadores_ids": ids_jugadores,
            "disparos": pygame.sprite.Group(),
            "misiles": pygame.sprite.Group(),
            "meteoritos": pygame.sprite.Group(),
            "enemigos": pygame.sprite.Group(),
            "disparos_enemigos": pygame.sprite.Group(),
            "recompensas": pygame.sprite.Group(),
            "explosiones": pygame.sprite.Group(),
            "jefe_final": None,
            "puntuacion": 0,
            "nivel_actual": 0,
            "eliminados_nivel": 0,
            "jefes_derrotados": 0,
            "ultimo_meteorito": 0,
            "ultimo_enemigo": 0,
            "aviso_texto": "",
            "aviso_hasta": 0,
        }

    def mostrar_aviso_arena(arena, texto, duracion_ms=1500):
        arena["aviso_texto"] = texto
        arena["aviso_hasta"] = pygame.time.get_ticks() + duracion_ms

    def limpiar_arena(arena):
        arena["disparos"].empty()
        arena["misiles"].empty()
        arena["meteoritos"].empty()
        arena["enemigos"].empty()
        arena["disparos_enemigos"].empty()
        arena["recompensas"].empty()
        arena["explosiones"].empty()
        arena["jefe_final"] = None
        for j_id in arena["jugadores_ids"]:
            jugadores[j_id]["rayo_laser"] = None

    def iniciar_ronda_arena(arena, numero):
        arena["nivel_actual"] = numero
        arena["eliminados_nivel"] = 0
        limpiar_arena(arena)

        ahora = pygame.time.get_ticks()
        for j_id in arena["jugadores_ids"]:
            jdata = jugadores[j_id]
            if not es_pantalla_dividida() and es_dos_jugadores() and jdata["vidas"] <= 0:
                jdata["vidas"] = 1
                mostrar_aviso_arena(arena, f"¡{jdata['nombre']} RESCATADO!", 1800)

            if jdata["vidas"] > 0:
                jdata["nave"].reiniciar_posicion()
                jdata["ultimo_disparo"] = ahora - INTERVALO_DISPARO
                jdata["ultimo_misil"] = ahora - INTERVALO_MISIL
                jdata["ultimo_laser"] = ahora - ENFRIAMIENTO_LASER_MS
                jdata["invulnerable_hasta"] = ahora + 900

        arena["ultimo_meteorito"] = ahora
        arena["ultimo_enemigo"] = ahora

    def iniciar_nueva_partida():
        nonlocal arenas, jugadores, estado, puntaje_guardado, nombre_j1, nombre_j2
        confirmar_edicion()
        n1 = nombre_j1.strip() or "JUGADOR 1"
        if modalidad == "2P_HOST" and servidor_lan is not None:
            n2 = servidor_lan.ultimo_input_j2.get("nombre", "").strip() or "JUGADOR 2"
            m2 = int(servidor_lan.ultimo_input_j2.get("modelo_idx", modelo_j2_idx)) % len(MODELOS_NAVE)
        else:
            n2 = nombre_j2.strip() or "JUGADOR 2"
            m2 = modelo_j2_idx

        nombre_j1, nombre_j2 = n1, n2
        puntaje_guardado = False
        arenas = []
        jugadores = {}
        dos_p = es_dos_jugadores()

        if es_pantalla_dividida():
            mitad = ANCHO // 2
            a1 = crear_arena(0, 0, mitad - 3, [1])
            a2 = crear_arena(1, mitad + 3, ANCHO, [2])
            arenas = [a1, a2]

            jugadores[1] = {
                "nombre": n1,
                "modelo_idx": modelo_j1_idx,
                "arena": a1,
                "nave": Nave(jugador=1, multijugador=True, x_min=0, x_max=mitad - 3, modelo_idx=modelo_j1_idx),
                "vidas": VIDAS_INICIALES,
                "misiles": MISILES_INICIALES,
                "escudo_hasta": 0,
                "invulnerable_hasta": 0,
                "ultimo_disparo": 0,
                "ultimo_misil": 0,
                "ultimo_laser": -ENFRIAMIENTO_LASER_MS,
                "rayo_laser": None,
            }
            jugadores[2] = {
                "nombre": n2,
                "modelo_idx": m2,
                "arena": a2,
                "nave": Nave(jugador=2, multijugador=True, x_min=mitad + 3, x_max=ANCHO, modelo_idx=m2),
                "vidas": VIDAS_INICIALES,
                "misiles": MISILES_INICIALES,
                "escudo_hasta": 0,
                "invulnerable_hasta": 0,
                "ultimo_disparo": 0,
                "ultimo_misil": 0,
                "ultimo_laser": -ENFRIAMIENTO_LASER_MS,
                "rayo_laser": None,
            }
        else:
            ids = [1, 2] if dos_p else [1]
            a_unica = crear_arena(0, 0, ANCHO, ids)
            arenas = [a_unica]

            for j_id in ids:
                m_idx = modelo_j1_idx if j_id == 1 else m2
                jugadores[j_id] = {
                    "nombre": n1 if j_id == 1 else n2,
                    "modelo_idx": m_idx,
                    "arena": a_unica,
                    "nave": Nave(jugador=j_id, multijugador=dos_p, x_min=0, x_max=ANCHO, modelo_idx=m_idx),
                    "vidas": VIDAS_INICIALES,
                    "misiles": MISILES_INICIALES,
                    "escudo_hasta": 0,
                    "invulnerable_hasta": 0,
                    "ultimo_disparo": 0,
                    "ultimo_misil": 0,
                    "ultimo_laser": -ENFRIAMIENTO_LASER_MS,
                    "rayo_laser": None,
                }

        for arena in arenas:
            iniciar_ronda_arena(arena, 0)
        estado = "JUGANDO"

    async def iniciar_flujo_jugar():
        nonlocal estado, servidor_lan, cliente_lan, mensaje_red
        confirmar_edicion()
        mensaje_red = ""

        if modalidad in ("1P", "2P_LOCAL"):
            await cerrar_red()
            iniciar_nueva_partida()
        elif modalidad == "2P_HOST":
            await cerrar_red()
            servidor_lan = ServidorLAN(PUERTO_LAN)
            ok = await servidor_lan.iniciar()
            if ok:
                estado = "ESPERANDO_LAN"
            else:
                mensaje_red = servidor_lan.error
                servidor_lan = None
        elif modalidad == "2P_CLIENT":
            await cerrar_red()
            cliente_lan = ClienteLAN(ip_host_input, PUERTO_LAN)
            estado = "CONECTANDO_LAN"
            ok = await cliente_lan.conectar()
            if ok:
                estado = "CLIENTE_ACTIVO"
            else:
                mensaje_red = cliente_lan.error
                cliente_lan = None
                estado = "MENU"

    def registrar_fin_partida(nuevo_estado):
        nonlocal estado, puntaje_guardado, ranking_cache
        estado = nuevo_estado
        if not puntaje_guardado:
            if es_pantalla_dividida():
                guardar_puntaje("INFINITO", f"{nombre_j1} (VS)", arenas[0]["puntuacion"], arenas[0]["nivel_actual"] + 1)
                guardar_puntaje("INFINITO", f"{nombre_j2} (VS)", arenas[1]["puntuacion"], arenas[1]["nivel_actual"] + 1)
            else:
                etiq = f"{nombre_j1} & {nombre_j2}" if es_dos_jugadores() else nombre_j1
                guardar_puntaje(modo_juego, etiq, arenas[0]["puntuacion"], arenas[0]["nivel_actual"] + 1)
            puntaje_guardado = True
            ranking_cache = cargar_ranking()

    def sumar_puntos_arena(arena, puntos):
        arena["puntuacion"] += puntos
        pts = arena["puntuacion"]
        subio = False
        nombre_m = ""
        for j_id in arena["jugadores_ids"]:
            if jugadores[j_id]["nave"].aplicar_mejora(pts):
                subio = True
                nombre_m = jugadores[j_id]["nave"].nombre_mejora
        if subio:
            registrar_sonido("nivel")
            mostrar_aviso_arena(arena, f"¡MEJORA: {nombre_m.upper()}!", 2000)

    def soltar_recompensa_arena(arena, posicion, prob):
        if random.random() <= prob:
            tipo = random.choices(["vida", "escudo", "misil"], weights=[0.35, 0.40, 0.25], k=1)[0]
            arena["recompensas"].add(Recompensa(posicion, tipo))

    def dibujar_texto(texto, fuente_usada, color, x, y):
        imagen_texto = fuente_usada.render(texto, True, color)
        pantalla.blit(imagen_texto, (x, y))

    def dibujar_centrado_en(texto, fuente_usada, color, x_min, x_max, y):
        imagen_texto = fuente_usada.render(texto, True, color)
        cx = int((x_min + x_max - imagen_texto.get_width()) // 2)
        pantalla.blit(imagen_texto, (cx, y))

    def serializar_estado_lan(tiempo_actual):
        nonlocal sonidos_cola_lan
        split = es_pantalla_dividida()
        factor_cant = 0.65 if split else 1.35

        jugs_ser = {}
        for j_id, jd in jugadores.items():
            nave = jd["nave"]
            laser = jd["rayo_laser"]
            laser_data = None
            if laser is not None and laser.activo(tiempo_actual):
                restante = max(0.0, (laser.fin_tiempo - tiempo_actual) / laser.duracion_ms)
                laser_data = {
                    "x": int(laser.x),
                    "y": int(laser.y_inicio),
                    "mej": laser.mejorado,
                    "rest": round(restante, 2),
                }
            esc_rest = max(0, jd["escudo_hasta"] - tiempo_actual)
            pct_esc = int((esc_rest / DURACION_ESCUDO_MS) * 100) if esc_rest > 0 else 0
            visible = tiempo_actual >= jd["invulnerable_hasta"] or (tiempo_actual // 100) % 2 == 0

            jugs_ser[str(j_id)] = {
                "nombre": jd["nombre"],
                "modelo_idx": jd["modelo_idx"],
                "nivel_mejora": nave.nivel_mejora,
                "modelo_nombre": nave.modelo_nombre,
                "nombre_mejora": nave.nombre_mejora,
                "cx": nave.rect.centerx,
                "cy": nave.rect.centery,
                "w": nave.rect.width,
                "h": nave.rect.height,
                "vidas": jd["vidas"],
                "misiles": jd["misiles"],
                "pct_esc": pct_esc,
                "esc_act": tiempo_actual < jd["escudo_hasta"],
                "laser_ok": (tiempo_actual - jd["ultimo_laser"]) >= ENFRIAMIENTO_LASER_MS,
                "visible": visible,
                "laser": laser_data,
            }

        arenas_ser = []
        for ar in arenas:
            cfg = obtener_config_ronda(modo_juego, ar["nivel_actual"], factor_cant)
            jefe = ar["jefe_final"]
            jefe_ser = None
            if jefe is not None:
                jefe_ser = {
                    "tipo_idx": jefe.tipo_idx,
                    "nombre": jefe.nombre,
                    "color": list(jefe.color_barra),
                    "cx": jefe.rect.centerx,
                    "cy": jefe.rect.centery,
                    "vida": jefe.vida,
                    "vida_max": jefe.vida_maxima,
                    "enfurecido": jefe.enfurecido,
                    "grande": (ar["x_max"] - ar["x_min"]) >= ANCHO,
                }

            aviso = ar["aviso_texto"] if tiempo_actual < ar["aviso_hasta"] else ""
            arenas_ser.append(
                {
                    "x_min": ar["x_min"],
                    "x_max": ar["x_max"],
                    "jugadores_ids": ar["jugadores_ids"],
                    "puntuacion": ar["puntuacion"],
                    "nivel_actual": ar["nivel_actual"],
                    "eliminados": ar["eliminados_nivel"],
                    "objetivo": cfg["objetivo"],
                    "aviso": aviso,
                    "jefe": jefe_ser,
                    "meteoritos": [
                        [m.rect.centerx, m.rect.centery, m.tamano, round(m.angulo, 1)]
                        for m in ar["meteoritos"]
                    ],
                    "enemigos": [
                        [e.rect.centerx, e.rect.centery, e.resistencia_inicial > 1]
                        for e in ar["enemigos"]
                    ],
                    "disparos": [
                        [d.rect.centerx, d.rect.centery, round(d.grados, 1), d.jugador]
                        for d in ar["disparos"]
                    ],
                    "misiles": [
                        [ms.rect.centerx, ms.rect.centery, round(ms.grados, 1)]
                        for ms in ar["misiles"]
                    ],
                    "disparos_enemigos": [
                        [de.rect.centerx, de.rect.centery, round(de.grados, 1)]
                        for de in ar["disparos_enemigos"]
                    ],
                    "recompensas": [
                        [r.rect.centerx, r.rect.centery, r.tipo]
                        for r in ar["recompensas"]
                    ],
                    "explosiones": [
                        [
                            ex.rect.centerx,
                            ex.rect.centery,
                            round(ex.tiempo / max(0.01, ex.duracion), 2),
                            ex.es_misil,
                            ex.escala,
                        ]
                        for ex in ar["explosiones"]
                    ],
                }
            )

        sonidos_enviar = list(sonidos_cola_lan)
        sonidos_cola_lan.clear()

        return {
            "tipo": "estado",
            "estado": estado,
            "modo_juego": modo_juego,
            "split": split,
            "jugadores": jugs_ser,
            "arenas": arenas_ser,
            "sonidos": sonidos_enviar,
        }

    def renderizar_desde_estado_lan(paquete):
        for snd_nombre in paquete.get("sonidos", []):
            reproducir(snd_nombre)

        est_remoto = paquete.get("estado", "JUGANDO")
        modo_rem = paquete.get("modo_juego", "CAMPAÑA")
        split_rem = paquete.get("split", False)
        jugs_rem = paquete.get("jugadores", {})
        arenas_rem = paquete.get("arenas", [])

        for ar in arenas_rem:
            x_min = ar["x_min"]
            x_max = ar["x_max"]
            pantalla.set_clip(pygame.Rect(x_min, 0, x_max - x_min, ALTO))

            for j_id in ar["jugadores_ids"]:
                jd = jugs_rem.get(str(j_id))
                if jd and jd.get("laser"):
                    lz = jd["laser"]
                    rayo_tmp = RayoLaser(lz["x"], lz["y"], DURACION_LASER_MS, mejorado=lz["mej"], jugador=j_id)
                    rayo_tmp.dibujar(pantalla, 0, restante_forzado=lz["rest"])

            for cx, cy, tam, ang in ar["meteoritos"]:
                img_m = pygame.transform.smoothscale(sprite_meteorito_base, (tam, tam))
                img_rot = pygame.transform.rotate(img_m, ang)
                pantalla.blit(img_rot, img_rot.get_rect(center=(cx, cy)))

            for cx, cy, es_res in ar["enemigos"]:
                img_e = sprite_enemigo_res if es_res else sprite_enemigo_normal
                pantalla.blit(img_e, img_e.get_rect(center=(cx, cy)))

            jefe = ar.get("jefe")
            if jefe is not None:
                img_j = sprites_jefes_cache[(jefe["tipo_idx"], jefe["grande"])]
                pantalla.blit(img_j, img_j.get_rect(center=(jefe["cx"], jefe["cy"])))

            for cx, cy, grados, jug_d in ar["disparos"]:
                base_d = img_bala_j1_base if jug_d == 1 else img_bala_j2_base
                img_d = pygame.transform.rotate(base_d, grados)
                pantalla.blit(img_d, img_d.get_rect(center=(cx, cy)))

            for cx, cy, grados in ar["misiles"]:
                img_ms = pygame.transform.rotate(img_misil_base, grados)
                pantalla.blit(img_ms, img_ms.get_rect(center=(cx, cy)))

            for cx, cy, grados in ar["disparos_enemigos"]:
                img_de = pygame.transform.rotate(img_bala_enemiga_base, grados)
                pantalla.blit(img_de, img_de.get_rect(center=(cx, cy)))

            for cx, cy, tipo_r in ar["recompensas"]:
                rec_tmp = Recompensa((cx, cy), tipo_r)
                pantalla.blit(rec_tmp.image, rec_tmp.rect)

            for cx, cy, prog, es_mis, esc in ar["explosiones"]:
                opacidad = max(0, min(255, int(255 * (1.0 - prog))))
                radio_onda = int((10 + prog * (56 if es_mis else 38)) * esc)
                pygame.draw.circle(pantalla, (255, 115, 20, opacidad), (cx, cy), radio_onda, width=max(2, int(5 * (1.0 - prog))))
                radio_fuego = int((8 + prog * (40 if es_mis else 28)) * esc)
                pygame.draw.circle(pantalla, (255, 110, 25), (cx, cy), radio_fuego)
                pygame.draw.circle(pantalla, AMARILLO, (cx, cy), max(4, radio_fuego // 2))

            for j_id in ar["jugadores_ids"]:
                jd = jugs_rem.get(str(j_id))
                if not jd or jd["vidas"] <= 0 or not jd["visible"]:
                    continue
                img_n = sprites_naves_cache[(j_id, jd["modelo_idx"], jd["nivel_mejora"])]
                rect_n = img_n.get_rect(center=(jd["cx"], jd["cy"]))
                pantalla.blit(img_n, rect_n)
                if jd["esc_act"]:
                    radio_esc = max(jd["w"], jd["h"]) // 2 + 8
                    pygame.draw.circle(pantalla, CELESTE if j_id == 1 else VERDE, (jd["cx"], jd["cy"]), radio_esc, width=2)

            if split_rem:
                j_id = ar["jugadores_ids"][0]
                jd = jugs_rem[str(j_id)]
                color_j = CELESTE if j_id == 1 else VERDE
                icono_v = iconos_vida_j1[jd["modelo_idx"]] if j_id == 1 else iconos_vida_j2[jd["modelo_idx"]]

                capa_hud = pygame.Surface((x_max - x_min, 112), pygame.SRCALPHA)
                pygame.draw.rect(capa_hud, (*AZUL_HUD, 210), (0, 0, x_max - x_min, 112))
                pygame.draw.line(capa_hud, color_j, (0, 110), (x_max - x_min, 110), 2)
                pantalla.blit(capa_hud, (x_min, 0))

                dibujar_texto(f"J{j_id}: {jd['nombre'][:11]} | VIDAS: {jd['vidas']}", fuente_pequena, color_j, x_min + 12, 8)
                for i in range(max(0, jd["vidas"])):
                    pantalla.blit(icono_v, (x_min + 12 + i * 24, 30))

                pct = jd["pct_esc"]
                dibujar_texto(f"ESCUDO: {pct}%", fuente_pequena, CELESTE, x_min + 12, 56)
                for b in range(10):
                    cb = CELESTE if b < math.ceil(pct / 10) else (20, 45, 85)
                    pygame.draw.rect(pantalla, cb, (x_min + 12 + b * 16, 76, 13, 7), border_radius=2)

                dibujar_texto(
                    f"LASER[F]: {'OK' if jd['laser_ok'] else '...'} | MIS[E]: {jd['misiles']}",
                    fuente_pequena,
                    VERDE if jd["laser_ok"] else GRIS,
                    x_min + 12,
                    90,
                )

                txt_pts = fuente.render(f"{ar['puntuacion']} PTS", True, AMARILLO)
                pantalla.blit(txt_pts, (x_max - txt_pts.get_width() - 12, 8))
                txt_ronda = fuente_pequena.render(f"RONDA {ar['nivel_actual'] + 1}", True, MORADO)
                pantalla.blit(txt_ronda, (x_max - txt_ronda.get_width() - 12, 38))

                if jefe is not None:
                    suf = " [FURIA]" if jefe["enfurecido"] else ""
                    txt_j = fuente_pequena.render(f"JEFE: {jefe['nombre']}{suf}", True, tuple(jefe["color"]))
                    pantalla.blit(txt_j, (x_max - txt_j.get_width() - 12, 60))
                    ancho_b = 180
                    bx = x_max - ancho_b - 12
                    by = 82
                    frac = max(0.0, jefe["vida"] / max(1, jefe["vida_max"]))
                    pygame.draw.rect(pantalla, (35, 16, 30), (bx, by, ancho_b, 12), border_radius=4)
                    pygame.draw.rect(pantalla, tuple(jefe["color"]), (bx, by, int(ancho_b * frac), 12), border_radius=4)
                    pygame.draw.rect(pantalla, BLANCO, (bx, by, ancho_b, 12), width=1, border_radius=4)
                else:
                    obj = ar["objetivo"]
                    txt_obj = fuente_pequena.render(f"OBJ: {min(ar['eliminados'], obj)}/{obj}", True, BLANCO)
                    pantalla.blit(txt_obj, (x_max - txt_obj.get_width() - 12, 60))
                    txt_m = fuente_pequena.render(f"{jd['modelo_nombre']} ({jd['nombre_mejora']})", True, (195, 235, 255))
                    pantalla.blit(txt_m, (x_max - txt_m.get_width() - 12, 84))

                if jd["vidas"] <= 0:
                    capa_caido = pygame.Surface((x_max - x_min, ALTO - 112), pygame.SRCALPHA)
                    capa_caido.fill((10, 5, 20, 165))
                    pantalla.blit(capa_caido, (x_min, 112))
                    dibujar_centrado_en(f"{jd['nombre'].upper()} CAÍDO", fuente_mediana, ROJO, x_min, x_max, ALTO // 2 - 40)
                    dibujar_centrado_en(f"Puntaje Final: {ar['puntuacion']}", fuente, AMARILLO, x_min, x_max, ALTO // 2 + 15)
            else:
                capa_hud = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
                pygame.draw.polygon(capa_hud, (*AZUL_HUD, 200), [(0, 0), (395, 0), (365, 118), (0, 118)])
                pygame.draw.lines(capa_hud, CELESTE, False, [(395, 0), (365, 118), (0, 118)], 2)
                pygame.draw.polygon(capa_hud, (*AZUL_HUD, 215), [(420, 0), (780, 0), (750, 74), (450, 74)])
                pygame.draw.lines(capa_hud, CELESTE, False, [(420, 0), (450, 74), (750, 74), (780, 0)], 2)
                pygame.draw.polygon(capa_hud, (*AZUL_HUD, 200), [(805, 0), (ANCHO, 0), (ANCHO, 118), (835, 118)])
                pygame.draw.lines(capa_hud, CELESTE, False, [(805, 0), (835, 118), (ANCHO, 118)], 2)
                pantalla.blit(capa_hud, (0, 0))

                j1 = jugs_rem["1"]
                ic_v1 = iconos_vida_j1[j1["modelo_idx"]]
                dibujar_texto(f"{j1['nombre'][:11]} VIDAS: {j1['vidas']}", fuente_pequena, CELESTE, 16, 10)
                for i in range(max(0, j1["vidas"])):
                    pantalla.blit(ic_v1, (16 + i * 26, 32))

                pct1 = j1["pct_esc"]
                dibujar_texto(f"ESCUDO J1: {pct1}%", fuente_pequena, CELESTE, 16, 62)
                for b in range(10):
                    color_b = CELESTE if b < math.ceil(pct1 / 10) else (20, 45, 85)
                    pygame.draw.rect(pantalla, color_b, (16 + b * 20, 82, 17, 8), border_radius=2)

                dibujar_texto(
                    f"LASER: {'OK' if j1['laser_ok'] else '...'} | MIS: {j1['misiles']}",
                    fuente_pequena,
                    VERDE if j1["laser_ok"] else GRIS,
                    16,
                    96,
                )

                if modo_rem == "CAMPAÑA":
                    dibujar_centrado_en(f"NIVEL: {ar['nivel_actual'] + 1}/10", fuente, CELESTE, 0, ANCHO, 10)
                else:
                    dibujar_centrado_en(f"INFINITO - RONDA {ar['nivel_actual'] + 1}", fuente, MORADO, 0, ANCHO, 10)

                if jefe is not None:
                    suf = " [ENFURECIDO]" if jefe["enfurecido"] else ""
                    dibujar_centrado_en(f"JEFE: {jefe['nombre']}{suf}", fuente_pequena, tuple(jefe["color"]), 0, ANCHO, 44)
                    ancho_barra = 340
                    alto_barra = 14
                    bx = (ANCHO - ancho_barra) // 2
                    by = 84
                    fraccion_vida = max(0.0, jefe["vida"] / max(1, jefe["vida_max"]))
                    pygame.draw.rect(pantalla, (35, 16, 30), (bx, by, ancho_barra, alto_barra), border_radius=4)
                    pygame.draw.rect(pantalla, tuple(jefe["color"]), (bx, by, int(ancho_barra * fraccion_vida), alto_barra), border_radius=4)
                    pygame.draw.rect(pantalla, BLANCO, (bx, by, ancho_barra, alto_barra), width=1, border_radius=4)
                else:
                    obj = ar["objetivo"]
                    dibujar_centrado_en(f"OBJETIVOS: {min(ar['eliminados'], obj)}/{obj}", fuente_pequena, BLANCO, 0, ANCHO, 44)
                    dibujar_centrado_en(f"{j1['modelo_nombre']} ({j1['nombre_mejora']})", fuente_pequena, (195, 235, 255), 0, ANCHO, 84)

                texto_puntos = fuente.render(f"PUNTOS: {ar['puntuacion']}", True, AMARILLO)
                pantalla.blit(texto_puntos, (ANCHO - texto_puntos.get_width() - 16, 10))

                if "2" in jugs_rem:
                    j2 = jugs_rem["2"]
                    ic_v2 = iconos_vida_j2[j2["modelo_idx"]]
                    txt_v2 = fuente_pequena.render(f"{j2['nombre'][:11]} VIDAS: {j2['vidas']}", True, VERDE)
                    pantalla.blit(txt_v2, (ANCHO - txt_v2.get_width() - 16, 40))
                    for i in range(max(0, j2["vidas"])):
                        pantalla.blit(ic_v2, (ANCHO - 38 - i * 26, 60))

                    info_j2 = fuente_pequena.render(
                        f"LASER[F]: {'OK' if j2['laser_ok'] else '...'} | MIS[E]: {j2['misiles']}",
                        True,
                        VERDE if j2["laser_ok"] else GRIS,
                    )
                    pantalla.blit(info_j2, (ANCHO - info_j2.get_width() - 16, 92))

            if ar["aviso"]:
                f_aviso = fuente if split_rem else fuente_mediana
                dibujar_centrado_en(ar["aviso"], f_aviso, VERDE, x_min, x_max, 124)

        pantalla.set_clip(None)

        if split_rem:
            mitad = ANCHO // 2
            pygame.draw.rect(pantalla, (12, 32, 75), (mitad - 3, 0, 6, ALTO))
            pygame.draw.line(pantalla, CELESTE, (mitad - 3, 0), (mitad - 3, ALTO), 2)
            pygame.draw.line(pantalla, VERDE, (mitad + 3, 0), (mitad + 3, ALTO), 2)

        if est_remoto == "ENTRE_NIVELES":
            a0 = arenas_rem[0]
            dibujar_panel(
                "NIVEL COMPLETADO",
                VERDE,
                f"Nivel {a0['nivel_actual'] + 1}/10 superado",
                f"Esperando al Host (PC 1) para avanzar... | PUNTOS: {a0['puntuacion']}",
            )
        elif est_remoto == "DERROTA":
            if split_rem:
                pts1 = arenas_rem[0]["puntuacion"]
                pts2 = arenas_rem[1]["puntuacion"]
                j1_n = jugs_rem["1"]["nombre"]
                j2_n = jugs_rem["2"]["nombre"]
                ganador = f"¡GANA {j1_n.upper()}!" if pts1 > pts2 else (f"¡GANA {j2_n.upper()}!" if pts2 > pts1 else "¡EMPATE!")
                dibujar_panel(ganador, VERDE, f"{j1_n}: {pts1} pts   VS   {j2_n}: {pts2} pts", "Esperando al Host para reiniciar o ESC para salir")
            else:
                a0 = arenas_rem[0]
                dibujar_panel("GAME OVER", ROJO, f"PUNTOS: {a0['puntuacion']}", "Esperando al Host para reiniciar o ESC para salir")
        elif est_remoto == "VICTORIA":
            a0 = arenas_rem[0]
            dibujar_panel("VICTORIA", AMARILLO, "¡Completaron los 10 niveles juntos!", f"PUNTOS: {a0['puntuacion']} | ESC para salir")
        else:
            dibujar_centrado_en(
                "CLIENTE LAN (J2) | WASD/FLECHAS: MOVER | ESPACIO: DISPARAR | F: LASER | E: MISIL | ESC: SALIR",
                fuente_pequena,
                BLANCO,
                0,
                ANCHO,
                ALTO - 22,
            )

    def dibujar_selector_nave(rect, jugador_id, modelo_idx, color_borde, etiqueta_j):
        pygame.draw.rect(pantalla, (14, 32, 74), rect, border_radius=12)
        pygame.draw.rect(pantalla, color_borde, rect, width=2, border_radius=12)

        btn_izq = pygame.Rect(rect.x + 6, rect.centery - 18, 28, 36)
        btn_der = pygame.Rect(rect.right - 34, rect.centery - 18, 28, 36)
        pygame.draw.rect(pantalla, (25, 58, 120), btn_izq, border_radius=6)
        pygame.draw.rect(pantalla, (25, 58, 120), btn_der, border_radius=6)
        pantalla.blit(fuente_pequena.render("<", True, BLANCO), fuente_pequena.render("<", True, BLANCO).get_rect(center=btn_izq.center))
        pantalla.blit(fuente_pequena.render(">", True, BLANCO), fuente_pequena.render(">", True, BLANCO).get_rect(center=btn_der.center))

        sprite = previews_j1[modelo_idx] if jugador_id == 1 else previews_j2[modelo_idx]
        datos_m = MODELOS_NAVE[modelo_idx]

        if rect.width > 350:
            pantalla.blit(sprite, (rect.x + 56, rect.centery - 38))
            dibujar_texto(f"{etiqueta_j}: {datos_m['nombre']}", fuente, color_borde, rect.x + 150, rect.y + 16)
            dibujar_texto(f"Especialidad: {datos_m['desc']}", fuente_pequena, AMARILLO, rect.x + 150, rect.y + 46)
            dibujar_texto("Clic en < > o tecla [Q] para cambiar nave", fuente_pequena, GRIS, rect.x + 150, rect.y + 68)
        else:
            pantalla.blit(sprite, (rect.centerx - 38, rect.y + 4))
            t_nom = fuente_pequena.render(f"J{jugador_id}: {datos_m['nombre']}", True, color_borde)
            pantalla.blit(t_nom, t_nom.get_rect(center=(rect.centerx, rect.y + 80)))
            t_desc = fuente_pequena.render(datos_m["desc"], True, AMARILLO)
            pantalla.blit(t_desc, t_desc.get_rect(center=(rect.centerx, rect.y + 96)))

        return btn_izq, btn_der

    def dibujar_caja_nombre(rect, nombre, editando, color_borde, cursor_on, con_flechas=True):
        pygame.draw.rect(pantalla, (15, 38, 88), rect, border_radius=10)
        pygame.draw.rect(pantalla, VERDE if editando else color_borde, rect, width=3 if editando else 2, border_radius=10)

        btn_izq = None
        btn_der = None
        if con_flechas:
            btn_izq = pygame.Rect(rect.x + 4, rect.y + 4, 28, rect.height - 8)
            btn_der = pygame.Rect(rect.right - 32, rect.y + 4, 28, rect.height - 8)
            pygame.draw.rect(pantalla, (25, 58, 120), btn_izq, border_radius=6)
            pygame.draw.rect(pantalla, (25, 58, 120), btn_der, border_radius=6)
            pantalla.blit(fuente_pequena.render("<", True, BLANCO), fuente_pequena.render("<", True, BLANCO).get_rect(center=btn_izq.center))
            pantalla.blit(fuente_pequena.render(">", True, BLANCO), fuente_pequena.render(">", True, BLANCO).get_rect(center=btn_der.center))

        cursor = "_" if (editando and cursor_on) else ""
        texto_mostrar = f"{nombre}{cursor}"
        f_usar = fuente if rect.width < 320 else fuente_mediana
        img_u = f_usar.render(texto_mostrar, True, BLANCO)
        pantalla.blit(img_u, img_u.get_rect(center=rect.center))

        return btn_izq, btn_der

    def dibujar_menu_principal(tiempo_actual):
        ui_rects.clear()
        cursor_on = (tiempo_actual // 350) % 2 == 0

        dibujar_centrado_en("DEFENSA ESPACIAL 2D", fuente_titulo, CELESTE, 0, ANCHO, 14)
        dibujar_centrado_en(
            f"TU IP LAN: {mi_ip_local}  |  PUERTO: {PUERTO_LAN}  |  F11: PANTALLA COMPLETA",
            fuente_pequena,
            (180, 215, 255),
            0,
            ANCHO,
            72,
        )

        panel_izq = pygame.Rect(55, 98, 600, 540)
        pygame.draw.rect(pantalla, (*AZUL_HUD, 215), panel_izq, border_radius=16)
        pygame.draw.rect(pantalla, CELESTE, panel_izq, width=2, border_radius=16)

        if modalidad == "2P_LOCAL":
            box_nave1 = pygame.Rect(panel_izq.x + 22, panel_izq.y + 12, 268, 110)
            box_nave2 = pygame.Rect(panel_izq.x + 310, panel_izq.y + 12, 268, 110)
            ni1, nd1 = dibujar_selector_nave(box_nave1, 1, modelo_j1_idx, CELESTE, "J1")
            ni2, nd2 = dibujar_selector_nave(box_nave2, 2, modelo_j2_idx, VERDE, "J2")
            ui_rects["nave_izq_1"] = ni1
            ui_rects["nave_der_1"] = nd1
            ui_rects["nave_izq_2"] = ni2
            ui_rects["nave_der_2"] = nd2
        elif modalidad == "2P_CLIENT":
            box_nave2 = pygame.Rect(panel_izq.x + 22, panel_izq.y + 12, panel_izq.width - 44, 96)
            ni2, nd2 = dibujar_selector_nave(box_nave2, 2, modelo_j2_idx, VERDE, "TU NAVE (J2)")
            ui_rects["nave_izq_2"] = ni2
            ui_rects["nave_der_2"] = nd2
        else:
            etiq = "TU NAVE (J1 HOST)" if modalidad == "2P_HOST" else "TU NAVE"
            box_nave1 = pygame.Rect(panel_izq.x + 22, panel_izq.y + 12, panel_izq.width - 44, 96)
            ni1, nd1 = dibujar_selector_nave(box_nave1, 1, modelo_j1_idx, CELESTE, etiq)
            ui_rects["nave_izq_1"] = ni1
            ui_rects["nave_der_1"] = nd1

        if modalidad == "2P_LOCAL":
            dibujar_texto("NOMBRES (Clic en caja o [1] y [2]):", fuente_pequena, AMARILLO, panel_izq.x + 22, panel_izq.y + 128)
            caja_j1 = pygame.Rect(panel_izq.x + 22, panel_izq.y + 148, 268, 40)
            caja_j2 = pygame.Rect(panel_izq.x + 310, panel_izq.y + 148, 268, 40)
            izq1, der1 = dibujar_caja_nombre(caja_j1, nombre_j1, editando_campo == "j1", CELESTE, cursor_on)
            izq2, der2 = dibujar_caja_nombre(caja_j2, nombre_j2, editando_campo == "j2", VERDE, cursor_on)
            ui_rects.update({"caja_j1": caja_j1, "izq_j1": izq1, "der_j1": der1, "caja_j2": caja_j2, "izq_j2": izq2, "der_j2": der2})
        elif modalidad == "2P_CLIENT":
            dibujar_texto("TU NOMBRE (J2):", fuente_pequena, AMARILLO, panel_izq.x + 22, panel_izq.y + 114)
            dibujar_texto("IP DE LA PC HOST (Clic para escribir):", fuente_pequena, VERDE, panel_izq.x + 310, panel_izq.y + 114)
            caja_j2 = pygame.Rect(panel_izq.x + 22, panel_izq.y + 134, 268, 42)
            caja_ip = pygame.Rect(panel_izq.x + 310, panel_izq.y + 134, 268, 42)
            izq2, der2 = dibujar_caja_nombre(caja_j2, nombre_j2, editando_campo == "j2", VERDE, cursor_on)
            dibujar_caja_nombre(caja_ip, ip_host_input, editando_campo == "ip", AMARILLO, cursor_on, con_flechas=False)
            ui_rects.update({"caja_j2": caja_j2, "izq_j2": izq2, "der_j2": der2, "caja_ip": caja_ip})
        else:
            dibujar_texto("TU PILOTO (Clic o ENTER para escribir):", fuente_pequena, AMARILLO, panel_izq.x + 22, panel_izq.y + 114)
            caja_j1 = pygame.Rect(panel_izq.x + 22, panel_izq.y + 134, panel_izq.width - 44, 42)
            izq1, der1 = dibujar_caja_nombre(caja_j1, nombre_j1, editando_campo == "j1", CELESTE, cursor_on)
            ui_rects.update({"caja_j1": caja_j1, "izq_j1": izq1, "der_j1": der1})

        dibujar_texto("CONEXIÓN Y JUGADORES (Clic en una opción):", fuente_pequena, AMARILLO, panel_izq.x + 22, panel_izq.y + 188)
        opciones_mod = [
            ("1P", "1 JUGADOR", "Solo en esta PC", CELESTE),
            ("2P_LOCAL", "2P MISMA PC", "Un solo teclado", VERDE),
            ("2P_HOST", "2P LAN: CREAR", f"Host ({mi_ip_local})", MORADO),
            ("2P_CLIENT", "2P LAN: UNIRSE", "Conectar a PC Host", AMARILLO),
        ]
        ancho_op = 268
        alto_op = 56
        for idx_op, (clave_m, tit_m, sub_m, col_m) in enumerate(opciones_mod):
            col_i = idx_op % 2
            fil_i = idx_op // 2
            bx = panel_izq.x + 22 + col_i * 288
            by = panel_izq.y + 208 + fil_i * 64
            rect_op = pygame.Rect(bx, by, ancho_op, alto_op)
            ui_rects[f"mod_{clave_m}"] = rect_op
            activo_m = modalidad == clave_m
            pygame.draw.rect(pantalla, (22, 64, 128) if activo_m else (14, 30, 68), rect_op, border_radius=10)
            pygame.draw.rect(pantalla, col_m if activo_m else CELESTE_OSCURO, rect_op, width=3 if activo_m else 1, border_radius=10)
            t1 = fuente_pequena.render(tit_m, True, BLANCO if activo_m else GRIS)
            t2 = fuente_pequena.render(sub_m, True, col_m if activo_m else GRIS)
            pantalla.blit(t1, t1.get_rect(center=(rect_op.centerx, rect_op.y + 18)))
            pantalla.blit(t2, t2.get_rect(center=(rect_op.centerx, rect_op.y + 39)))

        dibujar_texto("MODO DE JUEGO:", fuente_pequena, AMARILLO, panel_izq.x + 22, panel_izq.y + 344)
        btn_campana = pygame.Rect(panel_izq.x + 22, panel_izq.y + 364, 268, 66)
        btn_infinito = pygame.Rect(panel_izq.x + 310, panel_izq.y + 364, 268, 66)
        ui_rects["btn_campana"] = btn_campana
        ui_rects["btn_infinito"] = btn_infinito

        activo_c = modo_juego == "CAMPAÑA"
        pygame.draw.rect(pantalla, (22, 65, 130) if activo_c else (14, 30, 68), btn_campana, border_radius=10)
        pygame.draw.rect(pantalla, VERDE if activo_c else CELESTE_OSCURO, btn_campana, width=3 if activo_c else 1, border_radius=10)
        pantalla.blit(fuente.render("10 NIVELES", True, BLANCO if activo_c else GRIS), fuente.render("10 NIVELES", True, BLANCO).get_rect(center=(btn_campana.centerx, btn_campana.y + 22)))
        pantalla.blit(fuente_pequena.render("Cooperativo + Jefe Final", True, CELESTE if activo_c else GRIS), fuente_pequena.render("Cooperativo + Jefe Final", True, CELESTE).get_rect(center=(btn_campana.centerx, btn_campana.y + 46)))

        activo_i = modo_juego == "INFINITO"
        pygame.draw.rect(pantalla, (58, 28, 105) if activo_i else (14, 30, 68), btn_infinito, border_radius=10)
        pygame.draw.rect(pantalla, MORADO if activo_i else CELESTE_OSCURO, btn_infinito, width=3 if activo_i else 1, border_radius=10)
        pantalla.blit(fuente.render("MODO INFINITO", True, BLANCO if activo_i else GRIS), fuente.render("MODO INFINITO", True, BLANCO).get_rect(center=(btn_infinito.centerx, btn_infinito.y + 22)))
        pantalla.blit(fuente_pequena.render("2P: VS Pantalla Dividida", True, (225, 175, 255) if activo_i else GRIS), fuente_pequena.render("2P: VS Pantalla Dividida", True, (225, 175, 255)).get_rect(center=(btn_infinito.centerx, btn_infinito.y + 46)))

        btn_jugar = pygame.Rect(panel_izq.x + 22, panel_izq.y + 446, panel_izq.width - 44, 54)
        ui_rects["btn_jugar"] = btn_jugar
        pygame.draw.rect(pantalla, (20, 145, 95), btn_jugar, border_radius=12)
        pygame.draw.rect(pantalla, VERDE, btn_jugar, width=2, border_radius=12)

        if editando_campo:
            txt_boton = "CONFIRMAR TEXTO [ENTER]"
        elif modalidad == "2P_HOST":
            txt_boton = "CREAR SALA LAN [ESPACIO]"
        elif modalidad == "2P_CLIENT":
            txt_boton = "CONECTAR AL HOST [ESPACIO]"
        else:
            txt_boton = "JUGAR AHORA [ESPACIO]"

        t_jugar = fuente_mediana.render(txt_boton, True, BLANCO)
        pantalla.blit(t_jugar, t_jugar.get_rect(center=btn_jugar.center))

        if mensaje_red:
            dibujar_centrado_en(mensaje_red, fuente_pequena, ROJO, panel_izq.x, panel_izq.right, panel_izq.y + 508)

        panel_der = pygame.Rect(680, 98, 465, 540)
        pygame.draw.rect(pantalla, (*AZUL_HUD, 215), panel_der, border_radius=16)
        pygame.draw.rect(pantalla, AMARILLO, panel_der, width=2, border_radius=16)

        titulo_rank = f"TOP 5 - MODO {modo_juego}"
        img_tr = fuente.render(titulo_rank, True, AMARILLO)
        pantalla.blit(img_tr, img_tr.get_rect(center=(panel_der.centerx, panel_der.y + 34)))
        pygame.draw.line(pantalla, CELESTE_OSCURO, (panel_der.x + 24, panel_der.y + 60), (panel_der.right - 24, panel_der.y + 60), 2)

        lista_top = ranking_cache.get(modo_juego, [])
        if not lista_top:
            vacio = fuente_pequena.render("Aún no hay récords en este modo.", True, GRIS)
            pantalla.blit(vacio, vacio.get_rect(center=(panel_der.centerx, panel_der.centery)))
        else:
            for idx, reg in enumerate(lista_top):
                ry = panel_der.y + 84 + idx * 82
                fila_rect = pygame.Rect(panel_der.x + 24, ry, panel_der.width - 48, 60)
                color_fila = (35, 58, 115) if idx == 0 else (18, 36, 78)
                pygame.draw.rect(pantalla, color_fila, fila_rect, border_radius=10)
                if idx == 0:
                    pygame.draw.rect(pantalla, DORADO, fila_rect, width=1, border_radius=10)

                color_pos = DORADO if idx == 0 else (CELESTE if idx == 1 else BLANCO)
                dibujar_texto(f"#{idx + 1}  {reg['usuario'][:18]}", fuente, color_pos, fila_rect.x + 14, fila_rect.y + 18)

                info_pts = f"{reg['puntos']} pts (R{reg['ronda']})"
                img_pts = fuente_pequena.render(info_pts, True, AMARILLO)
                pantalla.blit(img_pts, (fila_rect.right - img_pts.get_width() - 14, fila_rect.y + 21))

        dibujar_centrado_en(
            "PC 1: ELIGE '2P LAN: CREAR'  |  PC 2: ELIGE '2P LAN: UNIRSE', ESCRIBE LA IP DE PC 1 Y CONECTA",
            fuente_pequena,
            BLANCO,
            0,
            ANCHO,
            ALTO - 22,
        )

    def dibujar_hud_arena_dividida(arena, tiempo_actual, config_ronda):
        x_min = arena["x_min"]
        x_max = arena["x_max"]
        j_id = arena["jugadores_ids"][0]
        jdata = jugadores[j_id]
        color_j = CELESTE if j_id == 1 else VERDE
        icono_v = iconos_vida_j1[jdata["modelo_idx"]] if j_id == 1 else iconos_vida_j2[jdata["modelo_idx"]]

        capa_hud = pygame.Surface((x_max - x_min, 112), pygame.SRCALPHA)
        pygame.draw.rect(capa_hud, (*AZUL_HUD, 210), (0, 0, x_max - x_min, 112))
        pygame.draw.line(capa_hud, color_j, (0, 110), (x_max - x_min, 110), 2)
        pantalla.blit(capa_hud, (x_min, 0))

        etiqueta = f"J{j_id}: {jdata['nombre'][:11]}"
        dibujar_texto(f"{etiqueta} | VIDAS: {jdata['vidas']}", fuente_pequena, color_j, x_min + 12, 8)
        for i in range(max(0, jdata["vidas"])):
            pantalla.blit(icono_v, (x_min + 12 + i * 24, 30))

        esc = max(0, jdata["escudo_hasta"] - tiempo_actual)
        pct = int((esc / DURACION_ESCUDO_MS) * 100) if esc > 0 else 0
        dibujar_texto(f"ESCUDO: {pct}%", fuente_pequena, CELESTE, x_min + 12, 56)
        for b in range(10):
            cb = CELESTE if b < math.ceil(pct / 10) else (20, 45, 85)
            pygame.draw.rect(pantalla, cb, (x_min + 12 + b * 16, 76, 13, 7), border_radius=2)

        laser_ok = (tiempo_actual - jdata["ultimo_laser"]) >= ENFRIAMIENTO_LASER_MS
        tecla_l = "F" if (j_id == 1 or modalidad == "2P_HOST") else ("CLIC DER" if modalidad == "2P_LOCAL" else "L")
        tecla_m = "E" if (j_id == 1 or modalidad == "2P_HOST") else "K"
        dibujar_texto(
            f"LASER[{tecla_l}]: {'OK' if laser_ok else '...'} | MIS[{tecla_m}]: {jdata['misiles']}",
            fuente_pequena,
            VERDE if laser_ok else GRIS,
            x_min + 12,
            90,
        )

        txt_pts = fuente.render(f"{arena['puntuacion']} PTS", True, AMARILLO)
        pantalla.blit(txt_pts, (x_max - txt_pts.get_width() - 12, 8))

        txt_ronda = fuente_pequena.render(f"RONDA {arena['nivel_actual'] + 1}", True, MORADO)
        pantalla.blit(txt_ronda, (x_max - txt_ronda.get_width() - 12, 38))

        jefe = arena["jefe_final"]
        if jefe is not None:
            sufijo_furia = " [FURIA]" if jefe.enfurecido else ""
            txt_j = fuente_pequena.render(f"JEFE: {jefe.nombre}{sufijo_furia}", True, jefe.color_barra)
            pantalla.blit(txt_j, (x_max - txt_j.get_width() - 12, 60))
            ancho_b = 180
            bx = x_max - ancho_b - 12
            by = 82
            frac = max(0.0, jefe.vida / jefe.vida_maxima)
            pygame.draw.rect(pantalla, (35, 16, 30), (bx, by, ancho_b, 12), border_radius=4)
            pygame.draw.rect(pantalla, jefe.color_barra, (bx, by, int(ancho_b * frac), 12), border_radius=4)
            pygame.draw.rect(pantalla, BLANCO, (bx, by, ancho_b, 12), width=1, border_radius=4)
        else:
            obj = config_ronda["objetivo"]
            txt_obj = fuente_pequena.render(f"OBJ: {min(arena['eliminados_nivel'], obj)}/{obj}", True, BLANCO)
            pantalla.blit(txt_obj, (x_max - txt_obj.get_width() - 12, 60))
            txt_m = fuente_pequena.render(f"{jdata['nave'].modelo_nombre} ({jdata['nave'].nombre_mejora})", True, (195, 235, 255))
            pantalla.blit(txt_m, (x_max - txt_m.get_width() - 12, 84))

        if jdata["vidas"] <= 0:
            capa_caido = pygame.Surface((x_max - x_min, ALTO - 112), pygame.SRCALPHA)
            capa_caido.fill((10, 5, 20, 165))
            pantalla.blit(capa_caido, (x_min, 112))
            dibujar_centrado_en(f"{jdata['nombre'].upper()} CAÍDO", fuente_mediana, ROJO, x_min, x_max, ALTO // 2 - 40)
            dibujar_centrado_en(f"Puntaje Final: {arena['puntuacion']}", fuente, AMARILLO, x_min, x_max, ALTO // 2 + 15)
            dibujar_centrado_en("Esperando al rival...", fuente_pequena, BLANCO, x_min, x_max, ALTO // 2 + 55)

    def dibujar_hud_unico(arena, tiempo_actual, config_ronda):
        capa_hud = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)

        poly_izq = [(0, 0), (395, 0), (365, 118), (0, 118)]
        pygame.draw.polygon(capa_hud, (*AZUL_HUD, 200), poly_izq)
        pygame.draw.lines(capa_hud, CELESTE, False, [(395, 0), (365, 118), (0, 118)], 2)

        poly_cen = [(420, 0), (780, 0), (750, 74), (450, 74)]
        pygame.draw.polygon(capa_hud, (*AZUL_HUD, 215), poly_cen)
        pygame.draw.lines(capa_hud, CELESTE, False, [(420, 0), (450, 74), (750, 74), (780, 0)], 2)

        poly_der = [(805, 0), (ANCHO, 0), (ANCHO, 118), (835, 118)]
        pygame.draw.polygon(capa_hud, (*AZUL_HUD, 200), poly_der)
        pygame.draw.lines(capa_hud, CELESTE, False, [(805, 0), (835, 118), (ANCHO, 118)], 2)

        poly_inf = [(40, ALTO), (65, ALTO - 34), (ANCHO - 65, ALTO - 34), (ANCHO - 40, ALTO)]
        pygame.draw.polygon(capa_hud, (*AZUL_HUD, 210), poly_inf)
        pygame.draw.lines(capa_hud, CELESTE, False, poly_inf, 2)

        pantalla.blit(capa_hud, (0, 0))

        j1 = jugadores[1]
        ic_v1 = iconos_vida_j1[j1["modelo_idx"]]
        dibujar_texto(f"{j1['nombre'][:11]} VIDAS: {j1['vidas']}", fuente_pequena, CELESTE, 16, 10)
        for i in range(max(0, j1["vidas"])):
            pantalla.blit(ic_v1, (16 + i * 26, 32))

        esc1 = max(0, j1["escudo_hasta"] - tiempo_actual)
        pct1 = int((esc1 / DURACION_ESCUDO_MS) * 100) if esc1 > 0 else 0
        dibujar_texto(f"ESCUDO J1: {pct1}%", fuente_pequena, CELESTE, 16, 62)
        for b in range(10):
            color_b = CELESTE if b < math.ceil(pct1 / 10) else (20, 45, 85)
            pygame.draw.rect(pantalla, color_b, (16 + b * 20, 82, 17, 8), border_radius=2)

        laser1_ok = (tiempo_actual - j1["ultimo_laser"]) >= ENFRIAMIENTO_LASER_MS
        dibujar_texto(
            f"LASER[F]: {'OK' if laser1_ok else '...'} | MIS[E]: {j1['misiles']}",
            fuente_pequena,
            VERDE if laser1_ok else GRIS,
            16,
            96,
        )

        if modo_juego == "CAMPAÑA":
            dibujar_centrado_en(f"NIVEL: {arena['nivel_actual'] + 1}/10", fuente, CELESTE, 0, ANCHO, 10)
        else:
            dibujar_centrado_en(f"INFINITO - RONDA {arena['nivel_actual'] + 1}", fuente, MORADO, 0, ANCHO, 10)

        jefe = arena["jefe_final"]
        if jefe is not None:
            sufijo_furia = " [ENFURECIDO]" if jefe.enfurecido else ""
            dibujar_centrado_en(f"JEFE: {jefe.nombre}{sufijo_furia}", fuente_pequena, jefe.color_barra, 0, ANCHO, 44)
            ancho_barra = 340
            alto_barra = 14
            bx = (ANCHO - ancho_barra) // 2
            by = 84
            fraccion_vida = max(0.0, jefe.vida / jefe.vida_maxima)
            pygame.draw.rect(pantalla, (35, 16, 30), (bx, by, ancho_barra, alto_barra), border_radius=4)
            pygame.draw.rect(pantalla, jefe.color_barra, (bx, by, int(ancho_barra * fraccion_vida), alto_barra), border_radius=4)
            pygame.draw.rect(pantalla, BLANCO, (bx, by, ancho_barra, alto_barra), width=1, border_radius=4)
        else:
            objetivo = config_ronda["objetivo"]
            dibujar_centrado_en(f"OBJETIVOS: {min(arena['eliminados_nivel'], objetivo)}/{objetivo}", fuente_pequena, BLANCO, 0, ANCHO, 44)
            dibujar_centrado_en(f"{j1['nave'].modelo_nombre} ({j1['nave'].nombre_mejora})", fuente_pequena, (195, 235, 255), 0, ANCHO, 84)

        texto_puntos = fuente.render(f"PUNTOS: {arena['puntuacion']}", True, AMARILLO)
        pantalla.blit(texto_puntos, (ANCHO - texto_puntos.get_width() - 16, 10))

        if 2 in jugadores:
            j2 = jugadores[2]
            ic_v2 = iconos_vida_j2[j2["modelo_idx"]]
            txt_v2 = fuente_pequena.render(f"{j2['nombre'][:11]} VIDAS: {j2['vidas']}", True, VERDE)
            pantalla.blit(txt_v2, (ANCHO - txt_v2.get_width() - 16, 40))
            for i in range(max(0, j2["vidas"])):
                pantalla.blit(ic_v2, (ANCHO - 38 - i * 26, 60))

            laser2_ok = (tiempo_actual - j2["ultimo_laser"]) >= ENFRIAMIENTO_LASER_MS
            teclas_j2_str = "LASER[F]:" if modalidad == "2P_HOST" else ("LASER[CLIC DER]:" if modalidad == "2P_LOCAL" else "LASER[L]:")
            mis_j2_str = "MIS[E]:" if modalidad == "2P_HOST" else "MIS[K]:"
            info_j2 = fuente_pequena.render(
                f"{teclas_j2_str} {'OK' if laser2_ok else '...'} | {mis_j2_str} {j2['misiles']}",
                True,
                VERDE if laser2_ok else GRIS,
            )
            pantalla.blit(info_j2, (ANCHO - info_j2.get_width() - 16, 92))
        else:
            for m in range(j1["misiles"]):
                pantalla.blit(icono_misil, (ANCHO - 115 + m * 32, 54))

    def dibujar_panel(titulo, color, mensaje, submensaje):
        capa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        capa.fill((0, 0, 18, 215))
        pantalla.blit(capa, (0, 0))

        ancho_cuadro = 820
        alto_cuadro = 370
        cuadro = pygame.Rect((ANCHO - ancho_cuadro) // 2, (ALTO - alto_cuadro) // 2, ancho_cuadro, alto_cuadro)
        pygame.draw.rect(pantalla, (15, 30, 70), cuadro, border_radius=18)
        pygame.draw.rect(pantalla, CELESTE, cuadro, width=2, border_radius=18)

        dibujar_centrado_en(titulo, fuente_grande, color, 0, ANCHO, cuadro.y + 38)
        dibujar_centrado_en(mensaje, fuente_mediana, BLANCO, 0, ANCHO, cuadro.y + 115)
        dibujar_centrado_en(submensaje, fuente, AMARILLO, 0, ANCHO, cuadro.y + 185)

    ejecutando = True
    while ejecutando:
        dt = min(reloj.tick(FPS) / 1000.0, 0.05)
        tiempo_actual = pygame.time.get_ticks()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False

            if evento.type == pygame.MOUSEBUTTONDOWN:
                if evento.button == 1 and estado == "MENU":
                    pos = evento.pos
                    if "nave_izq_1" in ui_rects and ui_rects["nave_izq_1"].collidepoint(pos):
                        modelo_j1_idx = (modelo_j1_idx - 1) % len(MODELOS_NAVE)
                    elif "nave_der_1" in ui_rects and ui_rects["nave_der_1"].collidepoint(pos):
                        modelo_j1_idx = (modelo_j1_idx + 1) % len(MODELOS_NAVE)
                    elif "nave_izq_2" in ui_rects and ui_rects["nave_izq_2"].collidepoint(pos):
                        modelo_j2_idx = (modelo_j2_idx - 1) % len(MODELOS_NAVE)
                    elif "nave_der_2" in ui_rects and ui_rects["nave_der_2"].collidepoint(pos):
                        modelo_j2_idx = (modelo_j2_idx + 1) % len(MODELOS_NAVE)
                    elif "izq_j1" in ui_rects and ui_rects["izq_j1"] and ui_rects["izq_j1"].collidepoint(pos):
                        confirmar_edicion()
                        indice_usuario_j1 = (indice_usuario_j1 - 1) % len(USUARIOS_PREDEFINIDOS)
                        nombre_j1 = USUARIOS_PREDEFINIDOS[indice_usuario_j1]
                    elif "der_j1" in ui_rects and ui_rects["der_j1"] and ui_rects["der_j1"].collidepoint(pos):
                        confirmar_edicion()
                        indice_usuario_j1 = (indice_usuario_j1 + 1) % len(USUARIOS_PREDEFINIDOS)
                        nombre_j1 = USUARIOS_PREDEFINIDOS[indice_usuario_j1]
                    elif "caja_j1" in ui_rects and ui_rects["caja_j1"].collidepoint(pos):
                        iniciar_edicion("j1")
                    elif "izq_j2" in ui_rects and ui_rects["izq_j2"] and ui_rects["izq_j2"].collidepoint(pos):
                        confirmar_edicion()
                        indice_usuario_j2 = (indice_usuario_j2 - 1) % len(USUARIOS_PREDEFINIDOS)
                        nombre_j2 = USUARIOS_PREDEFINIDOS[indice_usuario_j2]
                    elif "der_j2" in ui_rects and ui_rects["der_j2"] and ui_rects["der_j2"].collidepoint(pos):
                        confirmar_edicion()
                        indice_usuario_j2 = (indice_usuario_j2 + 1) % len(USUARIOS_PREDEFINIDOS)
                        nombre_j2 = USUARIOS_PREDEFINIDOS[indice_usuario_j2]
                    elif "caja_j2" in ui_rects and ui_rects["caja_j2"].collidepoint(pos):
                        iniciar_edicion("j2")
                    elif "caja_ip" in ui_rects and ui_rects["caja_ip"].collidepoint(pos):
                        iniciar_edicion("ip")
                    elif "mod_1P" in ui_rects and ui_rects["mod_1P"].collidepoint(pos):
                        confirmar_edicion()
                        modalidad = "1P"
                    elif "mod_2P_LOCAL" in ui_rects and ui_rects["mod_2P_LOCAL"].collidepoint(pos):
                        confirmar_edicion()
                        modalidad = "2P_LOCAL"
                    elif "mod_2P_HOST" in ui_rects and ui_rects["mod_2P_HOST"].collidepoint(pos):
                        confirmar_edicion()
                        modalidad = "2P_HOST"
                    elif "mod_2P_CLIENT" in ui_rects and ui_rects["mod_2P_CLIENT"].collidepoint(pos):
                        confirmar_edicion()
                        modalidad = "2P_CLIENT"
                    elif "btn_campana" in ui_rects and ui_rects["btn_campana"].collidepoint(pos):
                        confirmar_edicion()
                        modo_juego = "CAMPAÑA"
                    elif "btn_infinito" in ui_rects and ui_rects["btn_infinito"].collidepoint(pos):
                        confirmar_edicion()
                        modo_juego = "INFINITO"
                    elif "btn_jugar" in ui_rects and ui_rects["btn_jugar"].collidepoint(pos):
                        if editando_campo:
                            confirmar_edicion()
                        else:
                            await iniciar_flujo_jugar()
                    else:
                        confirmar_edicion()

                elif evento.button == 3 and estado == "JUGANDO" and 2 in jugadores and modalidad == "2P_LOCAL":
                    j2 = jugadores[2]
                    if j2["vidas"] > 0 and tiempo_actual - j2["ultimo_laser"] >= ENFRIAMIENTO_LASER_MS:
                        j2["rayo_laser"] = RayoLaser(
                            j2["nave"].rect.centerx,
                            j2["nave"].rect.top,
                            DURACION_LASER_MS,
                            mejorado=(j2["nave"].nivel_mejora >= 3),
                            jugador=2,
                        )
                        j2["ultimo_laser"] = tiempo_actual
                        registrar_sonido("laser")

            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_F11:
                    alternar_pantalla_completa()
                    continue

                if estado == "MENU":
                    if editando_campo:
                        if evento.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                            confirmar_edicion()
                        elif evento.key == pygame.K_BACKSPACE:
                            if editando_campo == "j1":
                                nombre_j1 = nombre_j1[:-1]
                            elif editando_campo == "j2":
                                nombre_j2 = nombre_j2[:-1]
                            elif editando_campo == "ip":
                                ip_host_input = ip_host_input[:-1]
                        else:
                            if evento.unicode.isprintable() and evento.unicode != " ":
                                if editando_campo == "j1" and len(nombre_j1) < 12:
                                    nombre_j1 += evento.unicode.upper()
                                elif editando_campo == "j2" and len(nombre_j2) < 12:
                                    nombre_j2 += evento.unicode.upper()
                                elif editando_campo == "ip" and len(ip_host_input) < 21 and (evento.unicode.isdigit() or evento.unicode == "."):
                                    ip_host_input += evento.unicode
                    else:
                        if evento.key == pygame.K_ESCAPE:
                            ejecutando = False
                        elif evento.key == pygame.K_q:
                            if modalidad == "2P_CLIENT":
                                modelo_j2_idx = (modelo_j2_idx + 1) % len(MODELOS_NAVE)
                            else:
                                modelo_j1_idx = (modelo_j1_idx + 1) % len(MODELOS_NAVE)
                        elif evento.key == pygame.K_p and modalidad == "2P_LOCAL":
                            modelo_j2_idx = (modelo_j2_idx + 1) % len(MODELOS_NAVE)
                        elif evento.key == pygame.K_RETURN:
                            iniciar_edicion("j2" if modalidad == "2P_CLIENT" else "j1")
                        elif evento.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                            modo_juego = "INFINITO" if modo_juego == "CAMPAÑA" else "CAMPAÑA"
                        elif evento.key == pygame.K_SPACE:
                            await iniciar_flujo_jugar()

                elif estado in ("ESPERANDO_LAN", "CONECTANDO_LAN", "CLIENTE_ACTIVO"):
                    if evento.key == pygame.K_ESCAPE:
                        await cerrar_red()
                        estado = "MENU"
                    elif estado == "CLIENTE_ACTIVO":
                        if evento.key == pygame.K_f:
                            pendiente_laser_cli = True
                        elif evento.key in (pygame.K_e, pygame.K_m):
                            pendiente_misil_cli = True

                else:
                    if evento.key == pygame.K_ESCAPE:
                        await cerrar_red()
                        for a in arenas:
                            limpiar_arena(a)
                        estado = "MENU"
                    elif evento.key == pygame.K_SPACE and estado == "ENTRE_NIVELES":
                        iniciar_ronda_arena(arenas[0], arenas[0]["nivel_actual"] + 1)
                        estado = "JUGANDO"
                    elif evento.key == pygame.K_r and estado in ("VICTORIA", "DERROTA"):
                        iniciar_nueva_partida()
                    elif estado == "JUGANDO":
                        j1 = jugadores[1]
                        if (
                            evento.key == pygame.K_f
                            and j1["vidas"] > 0
                            and tiempo_actual - j1["ultimo_laser"] >= ENFRIAMIENTO_LASER_MS
                        ):
                            j1["rayo_laser"] = RayoLaser(
                                j1["nave"].rect.centerx,
                                j1["nave"].rect.top,
                                DURACION_LASER_MS,
                                mejorado=(j1["nave"].nivel_mejora >= 3),
                                jugador=1,
                            )
                            j1["ultimo_laser"] = tiempo_actual
                            registrar_sonido("laser")

                        teclas_misil_j1 = (pygame.K_e,) if modalidad == "2P_LOCAL" else (pygame.K_e, pygame.K_m)
                        if (
                            evento.key in teclas_misil_j1
                            and j1["vidas"] > 0
                            and j1["misiles"] > 0
                            and tiempo_actual - j1["ultimo_misil"] >= INTERVALO_MISIL
                        ):
                            a1 = j1["arena"]
                            a1["misiles"].add(MisilSeguidor(j1["nave"].rect.centerx, j1["nave"].rect.top, a1["x_min"], a1["x_max"]))
                            j1["misiles"] -= 1
                            j1["ultimo_misil"] = tiempo_actual
                            registrar_sonido("misil_lanzar")

                        if 2 in jugadores and modalidad == "2P_LOCAL":
                            j2 = jugadores[2]
                            if (
                                evento.key in (pygame.K_RCTRL, pygame.K_l)
                                and j2["vidas"] > 0
                                and tiempo_actual - j2["ultimo_laser"] >= ENFRIAMIENTO_LASER_MS
                            ):
                                j2["rayo_laser"] = RayoLaser(
                                    j2["nave"].rect.centerx,
                                    j2["nave"].rect.top,
                                    DURACION_LASER_MS,
                                    mejorado=(j2["nave"].nivel_mejora >= 3),
                                    jugador=2,
                                )
                                j2["ultimo_laser"] = tiempo_actual
                                registrar_sonido("laser")

                            if (
                                evento.key in (pygame.K_RSHIFT, pygame.K_k)
                                and j2["vidas"] > 0
                                and j2["misiles"] > 0
                                and tiempo_actual - j2["ultimo_misil"] >= INTERVALO_MISIL
                            ):
                                a2 = j2["arena"]
                                a2["misiles"].add(MisilSeguidor(j2["nave"].rect.centerx, j2["nave"].rect.top, a2["x_min"], a2["x_max"]))
                                j2["misiles"] -= 1
                                j2["ultimo_misil"] = tiempo_actual
                                registrar_sonido("misil_lanzar")

        if not ejecutando:
            break

        pantalla.fill(NEGRO_ESPACIO)
        for estrella in estrellas:
            estrella[1] += estrella[2] * dt
            if estrella[1] >= ALTO:
                estrella[1] = 0.0
                estrella[0] = float(random.randint(0, ANCHO - 1))
            pygame.draw.circle(pantalla, estrella[4], (round(estrella[0]), round(estrella[1])), estrella[3])

        if estado == "MENU":
            dibujar_menu_principal(tiempo_actual)
            pygame.display.flip()
            await asyncio.sleep(0)
            continue

        if estado == "ESPERANDO_LAN":
            if servidor_lan is not None and servidor_lan.conectado:
                iniciar_nueva_partida()
            else:
                dibujar_panel(
                    "SALA LAN CREADA (HOST)",
                    MORADO,
                    f"Dile a tu amigo que conecte a la IP:  {mi_ip_local}",
                    "Esperando conexión del Jugador 2...  |  ESC: Cancelar",
                )
                pygame.display.flip()
                await asyncio.sleep(0)
                continue

        if estado == "CLIENTE_ACTIVO":
            if cliente_lan is None or not cliente_lan.conectado:
                await cerrar_red()
                mensaje_red = "Se perdió la conexión con el Host."
                estado = "MENU"
                pygame.display.flip()
                await asyncio.sleep(0)
                continue

            teclas_cli = pygame.key.get_pressed()
            cliente_lan.enviar_input(
                {
                    "nombre": nombre_j2.strip() or "JUGADOR 2",
                    "modelo_idx": modelo_j2_idx,
                    "izq": bool(teclas_cli[pygame.K_a] or teclas_cli[pygame.K_LEFT]),
                    "der": bool(teclas_cli[pygame.K_d] or teclas_cli[pygame.K_RIGHT]),
                    "arr": bool(teclas_cli[pygame.K_w] or teclas_cli[pygame.K_UP]),
                    "aba": bool(teclas_cli[pygame.K_s] or teclas_cli[pygame.K_DOWN]),
                    "disparo": bool(teclas_cli[pygame.K_SPACE] or teclas_cli[pygame.K_RETURN]),
                    "laser": pendiente_laser_cli,
                    "misil": pendiente_misil_cli,
                }
            )
            pendiente_laser_cli = False
            pendiente_misil_cli = False

            if cliente_lan.ultimo_estado is not None:
                renderizar_desde_estado_lan(cliente_lan.ultimo_estado)
            else:
                dibujar_panel(
                    "CONECTADO AL HOST",
                    VERDE,
                    f"Conectado a {ip_host_input}",
                    "Sincronizando partida en tiempo real...",
                )

            pygame.display.flip()
            await asyncio.sleep(0)
            continue

        teclas = pygame.key.get_pressed()
        botones_raton = pygame.mouse.get_pressed(3)
        dos_p = es_dos_jugadores()
        split = es_pantalla_dividida()
        factor_cant = 0.65 if split else (1.35 if dos_p else 1.0)

        inputs_j2_red = None
        if modalidad == "2P_HOST" and servidor_lan is not None:
            if not servidor_lan.conectado:
                await cerrar_red()
                mensaje_red = "El Jugador 2 se desconectó."
                estado = "MENU"
                pygame.display.flip()
                await asyncio.sleep(0)
                continue
            inputs_j2_red = servidor_lan.consumir_acciones_j2()

        if estado == "JUGANDO":
            if 2 in jugadores and inputs_j2_red is not None:
                j2_lan = jugadores[2]
                if (
                    inputs_j2_red.get("laser_evento")
                    and j2_lan["vidas"] > 0
                    and tiempo_actual - j2_lan["ultimo_laser"] >= ENFRIAMIENTO_LASER_MS
                ):
                    j2_lan["rayo_laser"] = RayoLaser(
                        j2_lan["nave"].rect.centerx,
                        j2_lan["nave"].rect.top,
                        DURACION_LASER_MS,
                        mejorado=(j2_lan["nave"].nivel_mejora >= 3),
                        jugador=2,
                    )
                    j2_lan["ultimo_laser"] = tiempo_actual
                    registrar_sonido("laser")

                if (
                    inputs_j2_red.get("misil_evento")
                    and j2_lan["vidas"] > 0
                    and j2_lan["misiles"] > 0
                    and tiempo_actual - j2_lan["ultimo_misil"] >= INTERVALO_MISIL
                ):
                    a2_lan = j2_lan["arena"]
                    a2_lan["misiles"].add(MisilSeguidor(j2_lan["nave"].rect.centerx, j2_lan["nave"].rect.top, a2_lan["x_min"], a2_lan["x_max"]))
                    j2_lan["misiles"] -= 1
                    j2_lan["ultimo_misil"] = tiempo_actual
                    registrar_sonido("misil_lanzar")

            for arena in arenas:
                vivos_arena = [jugadores[jid]["nave"] for jid in arena["jugadores_ids"] if jugadores[jid]["vidas"] > 0]
                if not vivos_arena:
                    arena["explosiones"].update(dt)
                    continue

                config_ronda = obtener_config_ronda(modo_juego, arena["nivel_actual"], factor_cant)

                for j_id in arena["jugadores_ids"]:
                    jdata = jugadores[j_id]
                    if jdata["vidas"] <= 0:
                        jdata["rayo_laser"] = None
                        continue

                    nave_j = jdata["nave"]
                    if j_id == 2 and inputs_j2_red is not None:
                        nave_j.update(teclas, dt, controles_red=inputs_j2_red)
                        disparando = bool(inputs_j2_red.get("disparo"))
                    else:
                        nave_j.update(teclas, dt)
                        if j_id == 1:
                            disparando = bool(teclas[pygame.K_SPACE])
                        else:
                            disparando = bool(
                                teclas[pygame.K_RETURN]
                                or teclas[pygame.K_m]
                                or (modalidad == "2P_LOCAL" and botones_raton[0])
                            )

                    if jdata["rayo_laser"] is not None:
                        if jdata["rayo_laser"].activo(tiempo_actual):
                            jdata["rayo_laser"].actualizar_origen(nave_j.rect.centerx, nave_j.rect.top)
                        else:
                            jdata["rayo_laser"] = None

                    intervalo_actual = INTERVALO_DISPARO * nave_j.intervalo_mult
                    if disparando and tiempo_actual - jdata["ultimo_disparo"] >= intervalo_actual:
                        puntos_canon = nave_j.obtener_puntos_disparo()
                        if len(puntos_canon) == 3:
                            arena["disparos"].add(Disparo(puntos_canon[0][0], puntos_canon[0][1], 0.0, jugador=j_id))
                            arena["disparos"].add(Disparo(puntos_canon[1][0], puntos_canon[1][1], -0.05, jugador=j_id))
                            arena["disparos"].add(Disparo(puntos_canon[2][0], puntos_canon[2][1], 0.05, jugador=j_id))
                        else:
                            for px, py in puntos_canon:
                                arena["disparos"].add(Disparo(px, py, 0.0, jugador=j_id))
                        jdata["ultimo_disparo"] = tiempo_actual
                        registrar_sonido("disparo")

                jefe = arena["jefe_final"]
                if jefe is None:
                    if tiempo_actual - arena["ultimo_meteorito"] >= config_ronda["intervalo_meteorito"]:
                        arena["meteoritos"].add(Meteorito(config_ronda["velocidad_meteorito"], arena["x_min"], arena["x_max"]))
                        arena["ultimo_meteorito"] = tiempo_actual

                    intervalo = config_ronda["intervalo_enemigo"]
                    if intervalo > 0 and tiempo_actual - arena["ultimo_enemigo"] >= intervalo:
                        arena["enemigos"].add(
                            Enemigo(
                                config_ronda["velocidad_enemigo"],
                                config_ronda["resistencia_enemigo"],
                                config_ronda["disparos_enemigos"],
                                arena["x_min"],
                                arena["x_max"],
                            )
                        )
                        arena["ultimo_enemigo"] = tiempo_actual
                else:
                    if tiempo_actual - arena["ultimo_meteorito"] >= 2300:
                        arena["meteoritos"].add(Meteorito(1.2, arena["x_min"], arena["x_max"]))
                        arena["ultimo_meteorito"] = tiempo_actual

                for enemigo in arena["enemigos"]:
                    if enemigo.listo_para_disparar(tiempo_actual):
                        objetivo = random.choice(vivos_arena)
                        arena["disparos_enemigos"].add(
                            DisparoEnemigo(
                                enemigo.rect.centerx,
                                enemigo.rect.bottom,
                                objetivo.rect.centerx,
                                objetivo.rect.centery,
                            )
                        )

                if jefe is not None:
                    estaba_furioso = jefe.enfurecido
                    jefe.update(dt)
                    if jefe.enfurecido and not estaba_furioso:
                        registrar_sonido("dano")
                        mostrar_aviso_arena(arena, f"¡{jefe.nombre} ENFURECIDO!", 1600)

                    objetivo = random.choice(vivos_arena)
                    disp_jefes, escoltas_jefes = jefe.generar_disparos(
                        tiempo_actual, objetivo.rect.centerx, objetivo.rect.centery
                    )
                    for disp_jefe in disp_jefes:
                        arena["disparos_enemigos"].add(disp_jefe)
                    for escolta in escoltas_jefes:
                        if len(arena["enemigos"]) < 4:
                            arena["enemigos"].add(escolta)

                arena["disparos"].update(dt)
                objetivos_visibles = list(arena["enemigos"]) + list(arena["meteoritos"])
                if jefe is not None:
                    objetivos_visibles.insert(0, jefe)
                arena["misiles"].update(dt, objetivos_visibles)
                arena["meteoritos"].update(dt)
                arena["enemigos"].update(dt)
                arena["disparos_enemigos"].update(dt)
                arena["recompensas"].update(dt)

                def derrotar_jefe_arena(ar):
                    j_obj = ar["jefe_final"]
                    ar["explosiones"].add(Explosion(j_obj.rect.center, es_misil=True, escala=2.0))
                    registrar_sonido("explosion_misil")
                    bono_jefe = int(PUNTOS_JEFE_BASE * (1.0 + ar["jefes_derrotados"] * 0.35))
                    ar["jefes_derrotados"] += 1
                    ar["jefe_final"] = None

                    if modo_juego == "CAMPAÑA":
                        vidas_totales = sum(max(0, jugadores[jid]["vidas"]) for jid in ar["jugadores_ids"])
                        sumar_puntos_arena(ar, bono_jefe + vidas_totales * BONO_VIDA_FINAL)
                        registrar_fin_partida("VICTORIA")
                    else:
                        sumar_puntos_arena(ar, bono_jefe + BONO_NIVEL)
                        registrar_sonido("nivel")
                        iniciar_ronda_arena(ar, ar["nivel_actual"] + 1)
                        mostrar_aviso_arena(ar, f"¡JEFE DERROTADO! +{bono_jefe} PTS", 2000)

                for j_id in arena["jugadores_ids"]:
                    jdata = jugadores[j_id]
                    laser = jdata["rayo_laser"]
                    if laser is not None and laser.activo(tiempo_actual):
                        haz_rect = laser.rect_colision()

                        for meteorito in list(arena["meteoritos"]):
                            if id(meteorito) not in laser.objetivos_golpeados and haz_rect.colliderect(meteorito.rect):
                                laser.objetivos_golpeados.add(id(meteorito))
                                meteorito.kill()
                                sumar_puntos_arena(arena, PUNTOS_METEORITO)
                                arena["eliminados_nivel"] += 1
                                arena["explosiones"].add(Explosion(meteorito.rect.center, es_misil=True))
                                registrar_sonido("explosion_misil")
                                soltar_recompensa_arena(arena, meteorito.rect.center, PROB_RECOMPENSA_METEORITO)

                        for enemigo in list(arena["enemigos"]):
                            if id(enemigo) not in laser.objetivos_golpeados and haz_rect.colliderect(enemigo.rect):
                                laser.objetivos_golpeados.add(id(enemigo))
                                destruido = enemigo.recibir_impacto(cantidad=2)
                                arena["explosiones"].add(Explosion(enemigo.rect.center, es_misil=True))
                                registrar_sonido("explosion_misil")
                                if destruido:
                                    sumar_puntos_arena(arena, PUNTOS_ENEMIGO_RESISTENTE if enemigo.resistencia_inicial > 1 else PUNTOS_ENEMIGO)
                                    arena["eliminados_nivel"] += 1
                                    soltar_recompensa_arena(arena, enemigo.rect.center, PROB_RECOMPENSA_ENEMIGO)

                        if arena["jefe_final"] is not None and id(arena["jefe_final"]) not in laser.objetivos_golpeados:
                            if haz_rect.colliderect(arena["jefe_final"].rect):
                                laser.objetivos_golpeados.add(id(arena["jefe_final"]))
                                arena["explosiones"].add(Explosion((jdata["nave"].rect.centerx, arena["jefe_final"].rect.bottom - 20), es_misil=True))
                                registrar_sonido("explosion_misil")
                                if arena["jefe_final"].recibir_impacto(cantidad=6):
                                    derrotar_jefe_arena(arena)

                if arena["jefe_final"] is not None and estado == "JUGANDO":
                    impactos_jefe = pygame.sprite.spritecollide(arena["jefe_final"], arena["disparos"], True)
                    for disp in impactos_jefe:
                        arena["explosiones"].add(Explosion(disp.rect.midtop, es_misil=False, escala=0.55))
                        if arena["jefe_final"].recibir_impacto(cantidad=1):
                            derrotar_jefe_arena(arena)
                            break

                if arena["jefe_final"] is not None and estado == "JUGANDO":
                    misiles_jefe = pygame.sprite.spritecollide(arena["jefe_final"], arena["misiles"], True)
                    for misil in misiles_jefe:
                        arena["explosiones"].add(Explosion(misil.rect.center, es_misil=True, escala=1.1))
                        registrar_sonido("explosion_misil")
                        if arena["jefe_final"].recibir_impacto(cantidad=4):
                            derrotar_jefe_arena(arena)
                            break

                choques_met = pygame.sprite.groupcollide(arena["meteoritos"], arena["disparos"], True, True)
                for met in choques_met:
                    sumar_puntos_arena(arena, PUNTOS_METEORITO)
                    arena["eliminados_nivel"] += 1
                    arena["explosiones"].add(Explosion(met.rect.center, es_misil=False))
                    registrar_sonido("explosion")
                    soltar_recompensa_arena(arena, met.rect.center, PROB_RECOMPENSA_METEORITO)

                mis_met = pygame.sprite.groupcollide(arena["meteoritos"], arena["misiles"], True, True)
                for met, m_imp in mis_met.items():
                    sumar_puntos_arena(arena, PUNTOS_METEORITO)
                    arena["eliminados_nivel"] += 1
                    for m in m_imp:
                        arena["explosiones"].add(Explosion(m.rect.center, es_misil=True))
                    arena["explosiones"].add(Explosion(met.rect.center, es_misil=True))
                    registrar_sonido("explosion_misil")
                    soltar_recompensa_arena(arena, met.rect.center, PROB_RECOMPENSA_METEORITO)

                choques_ene = pygame.sprite.groupcollide(arena["enemigos"], arena["disparos"], False, True)
                for ene, impactos in choques_ene.items():
                    for _ in impactos:
                        if not ene.alive():
                            break
                        if ene.recibir_impacto():
                            sumar_puntos_arena(arena, PUNTOS_ENEMIGO_RESISTENTE if ene.resistencia_inicial > 1 else PUNTOS_ENEMIGO)
                            arena["eliminados_nivel"] += 1
                            arena["explosiones"].add(Explosion(ene.rect.center, es_misil=False))
                            registrar_sonido("explosion")
                            soltar_recompensa_arena(arena, ene.rect.center, PROB_RECOMPENSA_ENEMIGO)
                            break

                mis_ene = pygame.sprite.groupcollide(arena["enemigos"], arena["misiles"], False, True)
                for ene, m_imp in mis_ene.items():
                    for m in m_imp:
                        arena["explosiones"].add(Explosion(m.rect.center, es_misil=True))
                        if not ene.alive():
                            continue
                        if ene.recibir_impacto():
                            sumar_puntos_arena(arena, PUNTOS_ENEMIGO_RESISTENTE if ene.resistencia_inicial > 1 else PUNTOS_ENEMIGO)
                            arena["eliminados_nivel"] += 1
                            arena["explosiones"].add(Explosion(ene.rect.center, es_misil=True))
                            registrar_sonido("explosion_misil")
                            soltar_recompensa_arena(arena, ene.rect.center, PROB_RECOMPENSA_ENEMIGO)
                            break
                        else:
                            registrar_sonido("explosion_misil")

                for j_id in arena["jugadores_ids"]:
                    jdata = jugadores[j_id]
                    if jdata["vidas"] <= 0:
                        continue
                    nave_j = jdata["nave"]

                    recogidas = pygame.sprite.spritecollide(nave_j, arena["recompensas"], True)
                    for rec in recogidas:
                        sumar_puntos_arena(arena, PUNTOS_RECOMPENSA)
                        registrar_sonido("recompensa")
                        if rec.tipo == "vida":
                            companero_caido = None
                            if not split:
                                companero_caido = next((oid for oid in arena["jugadores_ids"] if jugadores[oid]["vidas"] <= 0), None)
                            if companero_caido is not None:
                                jugadores[companero_caido]["vidas"] = 1
                                jugadores[companero_caido]["nave"].reiniciar_posicion()
                                jugadores[companero_caido]["invulnerable_hasta"] = tiempo_actual + 1500
                                mostrar_aviso_arena(arena, f"¡{jdata['nombre']} REVIVIÓ A {jugadores[companero_caido]['nombre']}!", 1600)
                            elif jdata["vidas"] < VIDAS_MAXIMAS:
                                jdata["vidas"] += 1
                                mostrar_aviso_arena(arena, "+1 VIDA", 1200)
                            else:
                                sumar_puntos_arena(arena, 50)
                                mostrar_aviso_arena(arena, "VIDAS MAX (+50 PTS)", 1200)
                        elif rec.tipo == "escudo":
                            jdata["escudo_hasta"] = tiempo_actual + DURACION_ESCUDO_MS
                            mostrar_aviso_arena(arena, "ESCUDO ACTIVADO", 1200)
                        elif rec.tipo == "misil":
                            jdata["misiles"] = min(MAX_MISILES, jdata["misiles"] + 1)
                            mostrar_aviso_arena(arena, "+1 MISIL SEGUIDOR", 1200)

                    escudo_activo = tiempo_actual < jdata["escudo_hasta"]
                    if tiempo_actual >= jdata["invulnerable_hasta"]:
                        imp_m = pygame.sprite.spritecollide(nave_j, arena["meteoritos"], True)
                        imp_e = pygame.sprite.spritecollide(nave_j, arena["enemigos"], True)
                        imp_p = pygame.sprite.spritecollide(nave_j, arena["disparos_enemigos"], True)
                        imp_j = arena["jefe_final"] is not None and nave_j.rect.colliderect(arena["jefe_final"].rect)

                        if imp_m or imp_e or imp_p or imp_j:
                            arena["explosiones"].add(Explosion(nave_j.rect.center, es_misil=False))
                            registrar_sonido("dano")
                            if escudo_activo:
                                jdata["escudo_hasta"] = 0
                                jdata["invulnerable_hasta"] = tiempo_actual + 900
                                mostrar_aviso_arena(arena, "ESCUDO ABSORBIO IMPACTO", 1200)
                            else:
                                jdata["vidas"] -= 1
                                jdata["invulnerable_hasta"] = tiempo_actual + INVULNERABILIDAD_MS

                if any(jugadores[jid]["vidas"] > 0 for jid in arena["jugadores_ids"]) and estado == "JUGANDO":
                    if arena["eliminados_nivel"] >= config_ronda["objetivo"]:
                        if modo_juego == "CAMPAÑA":
                            if arena["nivel_actual"] < len(NIVELES) - 1:
                                sumar_puntos_arena(arena, BONO_NIVEL)
                                registrar_sonido("nivel")
                                estado = "ENTRE_NIVELES"
                            elif arena["jefe_final"] is None:
                                arena["enemigos"].empty()
                                arena["jefe_final"] = JefeFinal(
                                    tipo_idx=2,
                                    escala_ronda=1.45 if dos_p else 1.35,
                                    x_min=arena["x_min"],
                                    x_max=arena["x_max"],
                                )
                                registrar_sonido("nivel")
                                mostrar_aviso_arena(arena, f"¡JEFE FINAL: {arena['jefe_final'].nombre}!", 2500)
                        else:
                            ronda_humana = arena["nivel_actual"] + 1
                            if ronda_humana % 5 == 0:
                                if arena["jefe_final"] is None:
                                    arena["enemigos"].empty()
                                    escala = 1.0 + arena["jefes_derrotados"] * 0.25
                                    arena["jefe_final"] = JefeFinal(
                                        tipo_idx=arena["jefes_derrotados"],
                                        escala_ronda=escala,
                                        x_min=arena["x_min"],
                                        x_max=arena["x_max"],
                                    )
                                    registrar_sonido("nivel")
                                    mostrar_aviso_arena(arena, f"¡JEFE RONDA {ronda_humana}: {arena['jefe_final'].nombre}!", 2200)
                            else:
                                sumar_puntos_arena(arena, BONO_NIVEL)
                                registrar_sonido("nivel")
                                iniciar_ronda_arena(arena, arena["nivel_actual"] + 1)
                                mostrar_aviso_arena(arena, f"RONDA {arena['nivel_actual'] + 1} (+{BONO_NIVEL} PTS)", 1400)

                arena["explosiones"].update(dt)

            if all(j["vidas"] <= 0 for j in jugadores.values()):
                registrar_fin_partida("DERROTA")

        if modalidad == "2P_HOST" and servidor_lan is not None and servidor_lan.conectado:
            servidor_lan.enviar_estado(serializar_estado_lan(tiempo_actual))

        for arena in arenas:
            rect_clip = pygame.Rect(arena["x_min"], 0, arena["x_max"] - arena["x_min"], ALTO)
            pantalla.set_clip(rect_clip)

            for j_id in arena["jugadores_ids"]:
                if jugadores[j_id]["rayo_laser"] is not None:
                    jugadores[j_id]["rayo_laser"].dibujar(pantalla, tiempo_actual)

            arena["meteoritos"].draw(pantalla)
            arena["enemigos"].draw(pantalla)
            if arena["jefe_final"] is not None:
                pantalla.blit(arena["jefe_final"].image, arena["jefe_final"].rect)
            arena["disparos"].draw(pantalla)
            arena["misiles"].draw(pantalla)
            arena["disparos_enemigos"].draw(pantalla)
            arena["recompensas"].draw(pantalla)
            arena["explosiones"].draw(pantalla)

            for j_id in arena["jugadores_ids"]:
                jdata = jugadores[j_id]
                if jdata["vidas"] <= 0:
                    continue
                nave_j = jdata["nave"]
                mostrar_nave = tiempo_actual >= jdata["invulnerable_hasta"] or (tiempo_actual // 100) % 2 == 0
                if mostrar_nave:
                    pantalla.blit(nave_j.image, nave_j.rect)
                    if tiempo_actual < jdata["escudo_hasta"]:
                        radio_escudo = max(nave_j.rect.width, nave_j.rect.height) // 2 + 8
                        color_esc = CELESTE if j_id == 1 else VERDE
                        pygame.draw.circle(pantalla, color_esc, nave_j.rect.center, radio_escudo, width=2)

            cfg = obtener_config_ronda(modo_juego, arena["nivel_actual"], factor_cant)
            if split:
                dibujar_hud_arena_dividida(arena, tiempo_actual, cfg)
            else:
                dibujar_hud_unico(arena, tiempo_actual, cfg)

            if tiempo_actual < arena["aviso_hasta"] and arena["aviso_texto"]:
                f_aviso = fuente if split else fuente_mediana
                dibujar_centrado_en(arena["aviso_texto"], f_aviso, VERDE, arena["x_min"], arena["x_max"], 124)

        pantalla.set_clip(None)

        if split:
            mitad = ANCHO // 2
            pygame.draw.rect(pantalla, (12, 32, 75), (mitad - 3, 0, 6, ALTO))
            pygame.draw.line(pantalla, CELESTE, (mitad - 3, 0), (mitad - 3, ALTO), 2)
            pygame.draw.line(pantalla, VERDE, (mitad + 3, 0), (mitad + 3, ALTO), 2)

        if estado == "ENTRE_NIVELES":
            a0 = arenas[0]
            etiq = f"{nombre_j1} & {nombre_j2}" if dos_p else nombre_j1
            dibujar_panel(
                "NIVEL COMPLETADO",
                VERDE,
                f"Superaste el nivel {a0['nivel_actual'] + 1}/10",
                f"{etiq}  |  PUNTOS: {a0['puntuacion']}",
            )
            dibujar_centrado_en("ESPACIO: Siguiente Nivel   |   ESC: Menú Principal", fuente, BLANCO, 0, ANCHO, (ALTO // 2) + 115)

        elif estado == "DERROTA":
            if split:
                pts1 = arenas[0]["puntuacion"]
                pts2 = arenas[1]["puntuacion"]
                if pts1 > pts2:
                    ganador, col_g = f"¡GANA {nombre_j1.upper()}!", CELESTE
                elif pts2 > pts1:
                    ganador, col_g = f"¡GANA {nombre_j2.upper()}!", VERDE
                else:
                    ganador, col_g = "¡EMPATE ESPACIAL!", AMARILLO
                dibujar_panel(
                    ganador,
                    col_g,
                    f"{nombre_j1}: {pts1} pts (R{arenas[0]['nivel_actual'] + 1})   VS   {nombre_j2}: {pts2} pts (R{arenas[1]['nivel_actual'] + 1})",
                    "Puntajes guardados en el TOP 5",
                )
            else:
                a0 = arenas[0]
                etiq = f"{nombre_j1} & {nombre_j2}" if dos_p else nombre_j1
                texto_ronda = f"Nivel: {a0['nivel_actual'] + 1}/10" if modo_juego == "CAMPAÑA" else f"Ronda alcanzada: {a0['nivel_actual'] + 1}"
                dibujar_panel(
                    "GAME OVER",
                    ROJO,
                    f"{texto_ronda}  |  Récord guardado en TOP 5",
                    f"{etiq}  |  PUNTOS: {a0['puntuacion']}",
                )
            dibujar_centrado_en("R: Reintentar   |   ESC: Menú Principal", fuente, BLANCO, 0, ANCHO, (ALTO // 2) + 115)

        elif estado == "VICTORIA":
            a0 = arenas[0]
            etiq = f"{nombre_j1} & {nombre_j2}" if dos_p else nombre_j1
            dibujar_panel(
                "VICTORIA",
                AMARILLO,
                "¡Completaste los 10 niveles y venciste al Coloso!",
                f"{etiq}  |  PUNTOS: {a0['puntuacion']}",
            )
            dibujar_centrado_en("R: Jugar de nuevo   |   ESC: Menú Principal", fuente, BLANCO, 0, ANCHO, (ALTO // 2) + 115)

        else:
            if modalidad == "2P_LOCAL":
                pie = f"{nombre_j1}: WASD + ESPACIO/F/E   |   {nombre_j2}: FLECHAS + CLIC IZQ/CLIC DER   |   F11: PANTALLA   |   ESC: MENU"
            elif modalidad == "2P_HOST":
                pie = f"HOST LAN ({mi_ip_local}) | WASD/FLECHAS: MOVER | ESPACIO: DISPARO | F: LASER | E: MISIL | ESC: MENU"
            else:
                pie = "WASD/FLECHAS: MOVER  |  ESPACIO: DISPARO  |  F: LASER  |  E/M: MISIL  |  F11: PANTALLA  |  ESC: MENU"
            dibujar_centrado_en(pie, fuente_pequena, BLANCO, 0, ANCHO, ALTO - 22)

        pygame.display.flip()
        await asyncio.sleep(0)

    await cerrar_red()
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())