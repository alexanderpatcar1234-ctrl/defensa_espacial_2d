# entidades.py
# Elementos del videojuego Defensa Espacial 2D (3 modelos de naves + arena completa o dividida + soporte LAN).

import math
from pathlib import Path
import random
import pygame

from config import (
    ANCHO,
    ALTO,
    BLANCO,
    CELESTE,
    AZUL,
    ROJO,
    ROJO_OSCURO,
    ROSA_LASER,
    AMARILLO,
    NARANJA,
    VERDE,
    MORADO,
    VELOCIDAD_NAVE,
    VELOCIDAD_DISPARO,
    VELOCIDAD_DISPARO_ENEMIGO,
    VELOCIDAD_DISPARO_JEFE,
    VELOCIDAD_MISIL,
    VELOCIDAD_GIRO_MISIL,
    VELOCIDAD_RECOMPENSA,
    ANCHO_HAZ_LASER,
    MEJORAS_NAVE,
    MODELOS_NAVE,
    VIDA_JEFE_BASE,
    VELOCIDAD_JEFE_BASE,
    JEFES_TIPOS,
)

BASE = Path(__file__).resolve().parent
RUTA_IMAGENES = BASE / "assets" / "imagenes"


def cargar_imagen(nombre, tamano=None):
    ruta = RUTA_IMAGENES / nombre
    imagen = pygame.image.load(str(ruta)).convert_alpha()
    if tamano is not None:
        imagen = pygame.transform.smoothscale(imagen, tamano)
    return imagen


class Nave(pygame.sprite.Sprite):
    """Nave del jugador con modelo seleccionable (Interceptor, Viper X, Titán)."""

    def __init__(self, jugador=1, multijugador=False, x_min=0, x_max=ANCHO, modelo_idx=0):
        super().__init__()
        self.jugador = jugador
        self.multijugador = multijugador
        self.x_min = float(x_min)
        self.x_max = float(x_max)

        datos_modelo = MODELOS_NAVE[modelo_idx % len(MODELOS_NAVE)]
        self.modelo_id = datos_modelo["id"]
        self.modelo_nombre = datos_modelo["nombre"]
        self.base_vel_mult = datos_modelo["vel_mult"]
        self.base_cad_mult = datos_modelo["cad_mult"]

        self.nivel_mejora = 1
        self.nombre_mejora = MEJORAS_NAVE[0]["nombre"]
        self.velocidad_mult = self.base_vel_mult
        self.intervalo_mult = self.base_cad_mult
        self.canones = 1

        prefijo = "nave" if jugador == 1 else "nave2"
        self.sprites_niveles = {
            1: cargar_imagen(f"{prefijo}_{self.modelo_id}_lvl1.png", MEJORAS_NAVE[0]["tamano"]),
            2: cargar_imagen(f"{prefijo}_{self.modelo_id}_lvl2.png", MEJORAS_NAVE[1]["tamano"]),
            3: cargar_imagen(f"{prefijo}_{self.modelo_id}_lvl3.png", MEJORAS_NAVE[2]["tamano"]),
        }

        self.image = self.sprites_niveles[1]
        self.rect = self.image.get_rect()
        self.reiniciar_posicion()

    def reiniciar_posicion(self):
        centro_arena = int((self.x_min + self.x_max) // 2)
        if not self.multijugador or (self.x_max - self.x_min) < ANCHO:
            x_inicio = centro_arena
        else:
            x_inicio = (ANCHO // 2 - 140) if self.jugador == 1 else (ANCHO // 2 + 140)

        self.rect.midbottom = (x_inicio, ALTO - 42)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

    def aplicar_mejora(self, puntuacion):
        mejora_objetivo = MEJORAS_NAVE[0]
        for m in MEJORAS_NAVE:
            if puntuacion >= m["puntos_requeridos"]:
                mejora_objetivo = m

        nuevo_nivel = mejora_objetivo["nivel"]
        if nuevo_nivel != self.nivel_mejora:
            centro_anterior = self.rect.center
            self.nivel_mejora = nuevo_nivel
            self.nombre_mejora = mejora_objetivo["nombre"]
            self.velocidad_mult = mejora_objetivo["velocidad_mult"] * self.base_vel_mult
            self.intervalo_mult = mejora_objetivo["intervalo_mult"] * self.base_cad_mult
            self.canones = mejora_objetivo["canones"]

            self.image = self.sprites_niveles[nuevo_nivel]
            self.rect = self.image.get_rect(center=centro_anterior)
            self.pos_x = max(self.x_min, min(float(self.rect.x), self.x_max - self.rect.width))
            self.pos_y = max(120.0, min(float(self.rect.y), float(ALTO - 38 - self.rect.height)))
            self.rect.x = round(self.pos_x)
            self.rect.y = round(self.pos_y)
            return True
        return False

    def obtener_puntos_disparo(self):
        cx = self.rect.centerx
        top = self.rect.top + 6
        if self.canones == 1:
            return [(cx, top)]
        if self.canones == 2:
            return [(cx - 18, top + 12), (cx + 18, top + 12)]
        return [
            (cx, top - 4),
            (cx - 24, top + 14),
            (cx + 24, top + 14),
        ]

    def update(self, teclas, dt, controles_red=None):
        dx = 0.0
        dy = 0.0

        if controles_red is not None:
            if controles_red.get("izq"):
                dx -= 1.0
            if controles_red.get("der"):
                dx += 1.0
            if controles_red.get("arr"):
                dy -= 1.0
            if controles_red.get("aba"):
                dy += 1.0
        elif not self.multijugador:
            if teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
                dx -= 1.0
            if teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
                dx += 1.0
            if teclas[pygame.K_w] or teclas[pygame.K_UP]:
                dy -= 1.0
            if teclas[pygame.K_s] or teclas[pygame.K_DOWN]:
                dy += 1.0
        elif self.jugador == 1:
            if teclas[pygame.K_a]:
                dx -= 1.0
            if teclas[pygame.K_d]:
                dx += 1.0
            if teclas[pygame.K_w]:
                dy -= 1.0
            if teclas[pygame.K_s]:
                dy += 1.0
        else:
            if teclas[pygame.K_LEFT]:
                dx -= 1.0
            if teclas[pygame.K_RIGHT]:
                dx += 1.0
            if teclas[pygame.K_UP]:
                dy -= 1.0
            if teclas[pygame.K_DOWN]:
                dy += 1.0

        if dx != 0.0 and dy != 0.0:
            factor = 0.70710678
            dx *= factor
            dy *= factor

        velocidad_actual = VELOCIDAD_NAVE * self.velocidad_mult
        self.pos_x += dx * velocidad_actual * dt
        self.pos_y += dy * velocidad_actual * dt

        self.pos_x = max(self.x_min, min(self.pos_x, self.x_max - self.rect.width))
        self.pos_y = max(120.0, min(self.pos_y, float(ALTO - 38 - self.rect.height)))

        self.rect.x = round(self.pos_x)
        self.rect.y = round(self.pos_y)


class Disparo(pygame.sprite.Sprite):
    def __init__(self, x, y, angulo_desvio=0.0, jugador=1):
        super().__init__()
        self.jugador = jugador
        self.imagen_base = pygame.Surface((16, 38), pygame.SRCALPHA)
        if jugador == 1:
            halo, nucleo = AZUL, CELESTE
        else:
            halo, nucleo = (20, 175, 95), (110, 255, 170)

        pygame.draw.ellipse(self.imagen_base, (*halo, 110), (0, 0, 16, 38))
        pygame.draw.ellipse(self.imagen_base, nucleo, (3, 3, 10, 32))
        pygame.draw.ellipse(self.imagen_base, BLANCO, (6, 7, 4, 24))

        angulo = -math.pi / 2.0 + angulo_desvio
        self.vx = math.cos(angulo) * VELOCIDAD_DISPARO
        self.vy = math.sin(angulo) * VELOCIDAD_DISPARO

        self.grados = -math.degrees(angulo) - 90
        self.image = pygame.transform.rotate(self.imagen_base, self.grados)
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

    def update(self, dt):
        self.pos_x += self.vx * dt
        self.pos_y += self.vy * dt
        self.rect.x = round(self.pos_x)
        self.rect.y = round(self.pos_y)
        if self.rect.bottom < 0 or self.rect.right < 0 or self.rect.left > ANCHO:
            self.kill()


class RayoLaser:
    def __init__(self, x, y_inicio, duracion_ms, mejorado=False, jugador=1):
        self.x = x
        self.y_inicio = y_inicio
        self.duracion_ms = max(1, int(duracion_ms))
        self.fin_tiempo = pygame.time.get_ticks() + self.duracion_ms
        self.mejorado = mejorado
        self.jugador = jugador
        self.objetivos_golpeados = set()

    def activo(self, tiempo_actual):
        return tiempo_actual < self.fin_tiempo

    def actualizar_origen(self, x, y_inicio):
        self.x = x
        self.y_inicio = y_inicio

    def rect_colision(self):
        ancho = int(ANCHO_HAZ_LASER * (1.35 if self.mejorado else 1.0))
        alto_haz = max(10, self.y_inicio)
        return pygame.Rect(self.x - ancho, 0, ancho * 2, alto_haz)

    def _dibujar_rayo_zigzag(self, superficie, x_base, y_top, y_bot, amplitud, segmentos, color, grosor):
        puntos = []
        for i in range(segmentos + 1):
            frac = i / segmentos
            y = int(y_bot - frac * (y_bot - y_top))
            if i == 0 or i == segmentos:
                x = x_base
            else:
                x = x_base + random.randint(-amplitud, amplitud)
            puntos.append((x, y))
        if len(puntos) >= 2:
            pygame.draw.lines(superficie, color, False, puntos, grosor)

    def dibujar(self, pantalla, tiempo_actual, restante_forzado=None):
        if restante_forzado is None:
            if not self.activo(tiempo_actual):
                return
            restante = max(0.0, min(1.0, (self.fin_tiempo - tiempo_actual) / self.duracion_ms))
        else:
            restante = max(0.0, min(1.0, float(restante_forzado)))

        def _alfa(factor):
            return max(0, min(255, int(255 * restante * factor)))

        alto = max(10, self.y_inicio)
        ancho_base = int(ANCHO_HAZ_LASER * (1.35 if self.mejorado else 1.0))
        ancho_surf = ancho_base * 5
        superficie_haz = pygame.Surface((ancho_surf, alto), pygame.SRCALPHA)
        cx = ancho_surf // 2

        if self.jugador == 2:
            color_ext = (15, 135, 70)
            color_med = VERDE
            color_int = (200, 255, 220)
        elif self.mejorado:
            color_ext = AZUL
            color_med = CELESTE
            color_int = (200, 245, 255)
        else:
            color_ext = ROJO_OSCURO
            color_med = ROJO
            color_int = ROSA_LASER

        grosor_halo = max(10, int(ancho_base * 1.4 * restante))
        grosor_med = max(6, int(ancho_base * 0.85 * restante))
        grosor_nucleo = max(3, int(ancho_base * 0.35 * restante))

        pygame.draw.line(superficie_haz, (*color_ext, _alfa(0.49)), (cx, alto), (cx, 0), grosor_halo)
        pygame.draw.line(superficie_haz, (*color_med, _alfa(0.92)), (cx, alto), (cx, 0), grosor_med)
        pygame.draw.line(superficie_haz, (*color_int, _alfa(0.96)), (cx, alto), (cx, 0), max(4, grosor_nucleo + 2))
        pygame.draw.line(superficie_haz, (*BLANCO, _alfa(1.0)), (cx, alto), (cx, 0), grosor_nucleo)

        segmentos = max(12, alto // 28)
        for lado in (-1, 1):
            x_rayo = cx + lado * max(12, int(ancho_base * 0.65))
            self._dibujar_rayo_zigzag(
                superficie_haz,
                x_rayo,
                0,
                alto,
                amplitud=max(6, int(12 * restante)),
                segmentos=segmentos,
                color=(*color_med, _alfa(0.90)),
                grosor=2,
            )

        pantalla.blit(superficie_haz, (self.x - cx, 0))


class MisilSeguidor(pygame.sprite.Sprite):
    def __init__(self, x, y, x_min=0, x_max=ANCHO):
        super().__init__()
        self.x_min = x_min
        self.x_max = x_max
        self.imagen_base = pygame.Surface((28, 44), pygame.SRCALPHA)
        pygame.draw.polygon(self.imagen_base, (220, 60, 60), [(14, 2), (21, 13), (21, 32), (7, 32), (7, 13)])
        pygame.draw.polygon(self.imagen_base, (255, 190, 120), [(14, 2), (19, 12), (9, 12)])
        pygame.draw.polygon(self.imagen_base, (150, 35, 45), [(7, 22), (1, 34), (7, 32)])
        pygame.draw.polygon(self.imagen_base, (150, 35, 45), [(21, 22), (27, 34), (21, 32)])
        pygame.draw.polygon(self.imagen_base, NARANJA, [(9, 32), (14, 43), (19, 32)])
        pygame.draw.polygon(self.imagen_base, AMARILLO, [(11, 32), (14, 39), (17, 32)])

        self.image = self.imagen_base.copy()
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.angulo = -math.pi / 2.0 + random.uniform(-0.25, 0.25)
        self.grados = 0.0
        self.rect = self.image.get_rect(center=(self.pos_x, self.pos_y))

    def _buscar_objetivo(self, objetivos):
        objetivo_cercano = None
        menor_dist = float("inf")
        for obj in objetivos:
            if not obj.alive() or obj.rect.bottom < 0 or obj.rect.top > ALTO:
                continue
            dist = math.hypot(obj.rect.centerx - self.pos_x, obj.rect.centery - self.pos_y)
            if dist < menor_dist:
                menor_dist = dist
                objetivo_cercano = obj
        return objetivo_cercano

    def update(self, dt, objetivos):
        objetivo = self._buscar_objetivo(objetivos)
        if objetivo is not None:
            dx = objetivo.rect.centerx - self.pos_x
            dy = objetivo.rect.centery - self.pos_y
            angulo_deseado = math.atan2(dy, dx)
            diff = (angulo_deseado - self.angulo + math.pi) % (2 * math.pi) - math.pi
            max_giro = VELOCIDAD_GIRO_MISIL * dt
            self.angulo = angulo_deseado if abs(diff) <= max_giro else self.angulo + math.copysign(max_giro, diff)

        self.pos_x += math.cos(self.angulo) * VELOCIDAD_MISIL * dt
        self.pos_y += math.sin(self.angulo) * VELOCIDAD_MISIL * dt

        self.grados = -math.degrees(self.angulo) - 90
        self.image = pygame.transform.rotate(self.imagen_base, self.grados)
        self.rect = self.image.get_rect(center=(round(self.pos_x), round(self.pos_y)))

        if (
            self.rect.right < self.x_min - 20
            or self.rect.left > self.x_max + 20
            or self.rect.bottom < -30
            or self.rect.top > ALTO + 30
        ):
            self.kill()


class Meteorito(pygame.sprite.Sprite):
    def __init__(self, multiplicador=1.0, x_min=0, x_max=ANCHO):
        super().__init__()
        self.tamano = random.randint(36, 62)
        self.image = cargar_imagen("meteorito.png", (self.tamano, self.tamano))
        self.rect = self.image.get_rect()
        limite_izq = int(x_min + 6)
        limite_der = max(limite_izq + 1, int(x_max - self.rect.width - 6))
        self.rect.x = random.randint(limite_izq, limite_der)
        self.rect.y = -self.rect.height
        self.pos_y = float(self.rect.y)
        self.velocidad = random.randint(135, 225) * multiplicador

        self.angulo = 0
        self.velocidad_rotacion = random.choice([-80, -55, 55, 80])
        self.imagen_original = self.image
        self.centro_x = self.rect.centerx

    def update(self, dt):
        self.pos_y += self.velocidad * dt
        self.angulo += self.velocidad_rotacion * dt
        self.image = pygame.transform.rotate(self.imagen_original, self.angulo)
        centro_y = round(self.pos_y + self.imagen_original.get_height() / 2)
        self.rect = self.image.get_rect(center=(self.centro_x, centro_y))
        if self.rect.top > ALTO:
            self.kill()


class Enemigo(pygame.sprite.Sprite):
    def __init__(self, velocidad, resistencia, puede_disparar, x_min=0, x_max=ANCHO):
        super().__init__()
        self.x_min = float(x_min)
        self.x_max = float(x_max)
        nombre_imagen = "enemigo_resistente.png" if resistencia > 1 else "enemigo.png"
        tamano = (88, 76) if resistencia > 1 else (74, 64)
        self.image = cargar_imagen(nombre_imagen, tamano)
        self.rect = self.image.get_rect()

        limite_izq = int(self.x_min + 10)
        limite_der = max(limite_izq + 1, int(self.x_max - self.rect.width - 10))
        self.rect.x = random.randint(limite_izq, limite_der)
        self.rect.bottom = 0

        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

        self.velocidad = velocidad
        self.velocidad_lateral = random.choice([-1, 1]) * random.uniform(75.0, 145.0)
        self.frecuencia_onda = random.uniform(2.0, 3.6)
        self.amplitud_onda = random.uniform(25.0, 60.0)
        self.tiempo_vida = random.uniform(0.0, math.pi * 2)
        self.centro_base_x = self.pos_x + self.rect.width / 2.0

        self.resistencia = resistencia
        self.resistencia_inicial = resistencia
        self.dispara = puede_disparar

        self.intervalo_disparo = random.randint(1300, 2100)
        self.ultimo_disparo = pygame.time.get_ticks()

    def update(self, dt):
        self.tiempo_vida += dt
        self.pos_y += self.velocidad * dt
        self.centro_base_x += self.velocidad_lateral * dt

        mitad_ancho = self.rect.width / 2.0
        if self.centro_base_x - mitad_ancho < self.x_min:
            self.centro_base_x = self.x_min + mitad_ancho
            self.velocidad_lateral = abs(self.velocidad_lateral)
        elif self.centro_base_x + mitad_ancho > self.x_max:
            self.centro_base_x = self.x_max - mitad_ancho
            self.velocidad_lateral = -abs(self.velocidad_lateral)

        desplazamiento_onda = math.sin(self.tiempo_vida * self.frecuencia_onda) * self.amplitud_onda
        nueva_x = self.centro_base_x + desplazamiento_onda - mitad_ancho
        self.pos_x = max(self.x_min, min(nueva_x, self.x_max - self.rect.width))

        self.rect.x = round(self.pos_x)
        self.rect.y = round(self.pos_y)

        if self.rect.top > ALTO:
            self.kill()

    def listo_para_disparar(self, tiempo_actual):
        if not self.dispara or not (0 < self.rect.bottom < ALTO - 100):
            return False
        if tiempo_actual - self.ultimo_disparo >= self.intervalo_disparo:
            self.ultimo_disparo = tiempo_actual
            return True
        return False

    def recibir_impacto(self, cantidad=1):
        self.resistencia -= cantidad
        if self.resistencia <= 0:
            self.kill()
            return True
        return False


class JefeFinal(pygame.sprite.Sprite):
    def __init__(self, tipo_idx=0, escala_ronda=1.0, x_min=0, x_max=ANCHO):
        super().__init__()
        self.tipo_idx = tipo_idx % len(JEFES_TIPOS)
        self.x_min = float(x_min)
        self.x_max = float(x_max)
        ancho_arena = self.x_max - self.x_min

        datos = JEFES_TIPOS[self.tipo_idx]
        self.tipo = datos["tipo"]
        self.nombre = datos["nombre"]
        self.color_barra = datos["color_barra"]

        escala_sprite = 0.78 if ancho_arena < ANCHO else 1.0
        self.escala_sprite = escala_sprite
        tam = (int(280 * escala_sprite), int(170 * escala_sprite))
        self.image = cargar_imagen(datos["imagen"], tam)
        self.rect = self.image.get_rect(midbottom=(int((self.x_min + self.x_max) // 2), -10))
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

        self.vida_maxima = max(1, int(VIDA_JEFE_BASE * datos["vida_mult"] * escala_ronda))
        self.vida = self.vida_maxima
        self.velocidad_base_x = VELOCIDAD_JEFE_BASE * datos["vel_mult"] * escala_sprite
        self.velocidad_x = self.velocidad_base_x
        self.y_objetivo = 120.0
        self.en_posicion = False
        self.enfurecido = False
        self.tiempo = 0.0
        self.angulo_espiral = 0.0

        ahora = pygame.time.get_ticks()
        self.ultimo_ataque_principal = ahora + 400
        self.ultimo_ataque_secundario = ahora + 1100
        self.ultimo_ataque_especial = ahora + 2200

    def _actualizar_fase(self):
        if not self.enfurecido and self.vida <= self.vida_maxima * 0.5:
            self.enfurecido = True
            signo = 1.0 if self.velocidad_x >= 0 else -1.0
            self.velocidad_x = signo * self.velocidad_base_x * 1.35

    def update(self, dt):
        self.tiempo += dt
        self._actualizar_fase()
        margen = 16.0 if (self.x_max - self.x_min) < ANCHO else 35.0

        if not self.en_posicion:
            self.pos_y += 110.0 * dt
            if self.pos_y >= self.y_objetivo:
                self.pos_y = self.y_objetivo
                self.en_posicion = True
        else:
            mult_furia = 1.35 if self.enfurecido else 1.0
            self.pos_x += self.velocidad_x * dt
            if self.pos_x <= self.x_min + margen:
                self.pos_x = self.x_min + margen
                self.velocidad_x = abs(self.velocidad_base_x * mult_furia)
            elif self.pos_x + self.rect.width >= self.x_max - margen:
                self.pos_x = self.x_max - margen - self.rect.width
                self.velocidad_x = -abs(self.velocidad_base_x * mult_furia)

            amplitud_y = (18 if self.enfurecido else 12) if self.tipo == 2 else (12 if self.enfurecido else 7)
            frecuencia_y = 4.4 if self.tipo == 2 else 2.6
            self.rect.y = round(self.pos_y + math.sin(self.tiempo * frecuencia_y) * amplitud_y)
            self.rect.x = round(self.pos_x)
            return

        self.rect.x = round(self.pos_x)
        self.rect.y = round(self.pos_y)

    def _bala_hacia_objetivo(self, x_origen, y_origen, obj_x, obj_y, dispersion=18.0, velocidad=None):
        tx = obj_x + random.uniform(-dispersion, dispersion)
        ty = max(y_origen + 40.0, obj_y)
        angulo = math.atan2(ty - y_origen, tx - x_origen)
        vel = velocidad if velocidad is not None else VELOCIDAD_DISPARO_JEFE
        bala = DisparoEnemigo(x_origen, y_origen, x_origen + math.cos(angulo) * 200, y_origen + math.sin(angulo) * 200)
        bala.vx = math.cos(angulo) * vel
        bala.vy = math.sin(angulo) * vel
        bala.grados = -math.degrees(angulo) - 90
        bala.image = pygame.transform.rotate(bala.imagen_base, bala.grados)
        bala.rect = bala.image.get_rect(center=(round(bala.pos_x), round(bala.pos_y)))
        return bala

    def _bala_por_angulo(self, x_origen, y_origen, angulo_rad, velocidad=None):
        vel = velocidad if velocidad is not None else VELOCIDAD_DISPARO_JEFE
        bala = DisparoEnemigo(x_origen, y_origen, x_origen + math.cos(angulo_rad) * 200, y_origen + math.sin(angulo_rad) * 200)
        bala.vx = math.cos(angulo_rad) * vel
        bala.vy = math.sin(angulo_rad) * vel
        bala.grados = -math.degrees(angulo_rad) - 90
        bala.image = pygame.transform.rotate(bala.imagen_base, bala.grados)
        bala.rect = bala.image.get_rect(center=(round(bala.pos_x), round(bala.pos_y)))
        return bala

    def generar_disparos(self, tiempo_actual, objetivo_x, objetivo_y):
        nuevos_disparos = []
        nuevos_escoltas = []
        if not self.en_posicion:
            return nuevos_disparos, nuevos_escoltas

        factor_ancho = max(0.55, (self.x_max - self.x_min) / float(ANCHO))
        escala_cd = 0.72 if self.enfurecido else 1.0
        vel_bala = VELOCIDAD_DISPARO_JEFE * (1.18 if self.enfurecido else 1.0)

        if self.tipo == 1:
            if tiempo_actual - self.ultimo_ataque_principal >= int(920 * escala_cd):
                self.ultimo_ataque_principal = tiempo_actual
                for offset_x in (-88 * factor_ancho, 88 * factor_ancho):
                    nuevos_disparos.append(
                        self._bala_hacia_objetivo(
                            self.rect.centerx + offset_x,
                            self.rect.bottom - 24,
                            objetivo_x,
                            objetivo_y,
                            dispersion=14.0,
                            velocidad=vel_bala,
                        )
                    )

            if tiempo_actual - self.ultimo_ataque_secundario >= int(1950 * escala_cd):
                self.ultimo_ataque_secundario = tiempo_actual
                for i in range(-3, 4):
                    ang = math.pi / 2.0 + i * 0.20
                    nuevos_disparos.append(
                        self._bala_por_angulo(self.rect.centerx, self.rect.bottom - 10, ang, vel_bala * 0.92)
                    )

        elif self.tipo == 2:
            if tiempo_actual - self.ultimo_ataque_principal >= int(720 * escala_cd):
                self.ultimo_ataque_principal = tiempo_actual
                for offset_x in (-55 * factor_ancho, 0.0, 55 * factor_ancho):
                    nuevos_disparos.append(
                        self._bala_hacia_objetivo(
                            self.rect.centerx + offset_x,
                            self.rect.bottom - 18,
                            objetivo_x,
                            objetivo_y,
                            dispersion=10.0,
                            velocidad=vel_bala * 1.08,
                        )
                    )

            if tiempo_actual - self.ultimo_ataque_secundario >= int(1350 * escala_cd):
                self.ultimo_ataque_secundario = tiempo_actual
                self.angulo_espiral += 0.28
                for k in range(-2, 3):
                    ang = (math.pi / 2.0) + math.sin(self.angulo_espiral) * 0.35 + k * 0.26
                    nuevos_disparos.append(
                        self._bala_por_angulo(self.rect.centerx, self.rect.bottom - 12, ang, vel_bala * 0.95)
                    )

        else:
            if tiempo_actual - self.ultimo_ataque_principal >= int(1050 * escala_cd):
                self.ultimo_ataque_principal = tiempo_actual
                for offset_x in (-96 * factor_ancho, -48 * factor_ancho, 48 * factor_ancho, 96 * factor_ancho):
                    nuevos_disparos.append(
                        self._bala_hacia_objetivo(
                            self.rect.centerx + offset_x,
                            self.rect.bottom - 24,
                            objetivo_x,
                            objetivo_y,
                            dispersion=16.0,
                            velocidad=vel_bala,
                        )
                    )

            if tiempo_actual - self.ultimo_ataque_secundario >= int(1850 * escala_cd):
                self.ultimo_ataque_secundario = tiempo_actual
                for i in range(-4, 5):
                    ang = math.pi / 2.0 + i * 0.16
                    nuevos_disparos.append(
                        self._bala_por_angulo(self.rect.centerx, self.rect.bottom - 8, ang, vel_bala * 0.88)
                    )

            if tiempo_actual - self.ultimo_ataque_especial >= int(4600 * escala_cd):
                self.ultimo_ataque_especial = tiempo_actual
                nuevos_escoltas.append(
                    Enemigo(
                        velocidad=145,
                        resistencia=1,
                        puede_disparar=True,
                        x_min=self.x_min,
                        x_max=self.x_max,
                    )
                )

        return nuevos_disparos, nuevos_escoltas

    def recibir_impacto(self, cantidad=1):
        self.vida -= cantidad
        if self.vida <= 0:
            self.vida = 0
            self.kill()
            return True
        return False


class DisparoEnemigo(pygame.sprite.Sprite):
    def __init__(self, x, y, objetivo_x=None, objetivo_y=None):
        super().__init__()
        self.imagen_base = pygame.Surface((12, 26), pygame.SRCALPHA)
        pygame.draw.ellipse(self.imagen_base, (*ROJO, 130), (0, 0, 12, 26))
        pygame.draw.ellipse(self.imagen_base, ROJO, (2, 2, 8, 22))
        pygame.draw.ellipse(self.imagen_base, (255, 210, 190), (4, 5, 4, 16))

        self.pos_x = float(x)
        self.pos_y = float(y)

        if objetivo_x is not None and objetivo_y is not None:
            tx = objetivo_x + random.uniform(-28.0, 28.0)
            ty = objetivo_y
            dx = tx - self.pos_x
            dy = max(10.0, ty - self.pos_y)
            angulo = math.atan2(dy, dx)
        else:
            angulo = math.pi / 2.0

        self.vx = math.cos(angulo) * VELOCIDAD_DISPARO_ENEMIGO
        self.vy = math.sin(angulo) * VELOCIDAD_DISPARO_ENEMIGO

        self.grados = -math.degrees(angulo) - 90
        self.image = pygame.transform.rotate(self.imagen_base, self.grados)
        self.rect = self.image.get_rect(center=(round(self.pos_x), round(self.pos_y)))

    def update(self, dt):
        self.pos_x += self.vx * dt
        self.pos_y += self.vy * dt
        self.rect.center = (round(self.pos_x), round(self.pos_y))
        if self.rect.right < -20 or self.rect.left > ANCHO + 20 or self.rect.top > ALTO + 20 or self.rect.bottom < -20:
            self.kill()


class Recompensa(pygame.sprite.Sprite):
    def __init__(self, posicion, tipo):
        super().__init__()
        self.tipo = tipo
        self.image = pygame.Surface((32, 32), pygame.SRCALPHA)

        if tipo == "vida":
            color_borde = VERDE
            letra = "+"
        elif tipo == "escudo":
            color_borde = CELESTE
            letra = "S"
        else:
            color_borde = MORADO
            letra = "M"

        pygame.draw.circle(self.image, (15, 28, 60, 235), (16, 16), 15)
        pygame.draw.circle(self.image, color_borde, (16, 16), 15, width=3)

        fuente_icono = pygame.font.Font(None, 24)
        txt = fuente_icono.render(letra, True, BLANCO if tipo != "vida" else VERDE)
        self.image.blit(txt, txt.get_rect(center=(16, 16)))

        self.rect = self.image.get_rect(center=posicion)
        self.pos_y = float(self.rect.y)
        self.velocidad = VELOCIDAD_RECOMPENSA

    def update(self, dt):
        self.pos_y += self.velocidad * dt
        self.rect.y = round(self.pos_y)
        if self.rect.top > ALTO:
            self.kill()


class Explosion(pygame.sprite.Sprite):
    def __init__(self, posicion, es_misil=False, escala=1.0):
        super().__init__()
        self.es_misil = es_misil
        self.escala = escala
        tamano = int((148 if es_misil else 102) * escala)
        self.centro = tamano // 2
        self.image = pygame.Surface((tamano, tamano), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=posicion)

        self.duracion = (0.55 if es_misil else 0.35) * max(1.0, escala * 0.7)
        self.tiempo = 0.0

    def update(self, dt):
        self.tiempo += dt
        if self.tiempo >= self.duracion:
            self.kill()
            return

        progreso = self.tiempo / self.duracion
        opacidad = max(0, min(255, int(255 * (1.0 - progreso))))
        self.image.fill((0, 0, 0, 0))

        radio_onda = int((10 + progreso * (56 if self.es_misil else 38)) * self.escala)
        pygame.draw.circle(
            self.image,
            (*NARANJA, opacidad),
            (self.centro, self.centro),
            radio_onda,
            width=max(2, int(5 * (1.0 - progreso))),
        )
        radio_fuego = int((8 + progreso * (40 if self.es_misil else 28)) * self.escala)
        pygame.draw.circle(self.image, (255, 110, 25, opacidad), (self.centro, self.centro), radio_fuego)
        pygame.draw.circle(self.image, (*AMARILLO, opacidad), (self.centro, self.centro), max(4, radio_fuego // 2))
        if progreso < 0.45:
            radio_destello = int((20 * (1.0 - progreso / 0.45)) * self.escala)
            pygame.draw.circle(self.image, (*BLANCO, opacidad), (self.centro, self.centro), max(3, radio_destello))