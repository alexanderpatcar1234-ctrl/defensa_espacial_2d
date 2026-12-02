# entidades.py
# Elementos del videojuego Defensa Espacial 2D.
#
# SESIÓN 2:
# - Nave con imagen PNG.
# - Disparos del jugador.
# - Meteoritos con imagen PNG.
# - Naves enemigas normales y resistentes.
# - Disparos enemigos.
# - Explosiones animadas.
#
# Todas las entidades utilizan pygame.sprite.Sprite.

from pathlib import Path
import random
import pygame

from config import (
    ANCHO,
    ALTO,
    CELESTE,
    ROJO,
    AMARILLO,
    VELOCIDAD_NAVE,
    VELOCIDAD_DISPARO,
    VELOCIDAD_DISPARO_ENEMIGO,
)

# Ruta absoluta basada en la ubicación del proyecto.
# Permite encontrar imágenes incluso si cambia
# el directorio de ejecución.
BASE = Path(__file__).resolve().parent

RUTA_IMAGENES = BASE / "assets" / "imagenes"


def cargar_imagen(nombre, tamano=None):
    """Carga una imagen PNG y conserva su transparencia."""

    ruta = RUTA_IMAGENES / nombre

    imagen = pygame.image.load(
        str(ruta)
    ).convert_alpha()

    # Cambiar tamaño cuando sea necesario.
    if tamano is not None:
        imagen = pygame.transform.smoothscale(
            imagen,
            tamano
        )

    return imagen


class Nave(pygame.sprite.Sprite):
    """Representa la nave del jugador."""

    def __init__(self):
        super().__init__()

        # Utilizar el recurso generado en el paso 5.
        self.image = cargar_imagen(
            "nave.png",
            (64, 64)
        )

        self.rect = self.image.get_rect()

        # Colocar la nave en su posición inicial.
        self.reiniciar_posicion()

    def reiniciar_posicion(self):
        """Devuelve la nave a la parte inferior central."""

        self.rect.midbottom = (
            ANCHO // 2,
            ALTO - 28
        )

        # Posición decimal para movimiento fluido.
        self.pos_x = float(self.rect.x)

    def update(self, teclas, dt):
        """Mueve la nave horizontalmente."""

        direccion = 0

        # Movimiento hacia la izquierda.
        if teclas[pygame.K_a] or teclas[pygame.K_LEFT]:
            direccion -= 1

        # Movimiento hacia la derecha.
        if teclas[pygame.K_d] or teclas[pygame.K_RIGHT]:
            direccion += 1

        # Multiplicar por dt evita que la velocidad
        # dependa de los FPS de la computadora.
        self.pos_x += (
            direccion * VELOCIDAD_NAVE * dt
        )

        # Limitar el movimiento a la ventana.
        self.pos_x = max(
            0,
            min(self.pos_x, ANCHO - self.rect.width)
        )

        self.rect.x = round(self.pos_x)


class Disparo(pygame.sprite.Sprite):
    """Proyectil que dispara el jugador."""

    def __init__(self, x, y):
        super().__init__()

        self.image = pygame.Surface(
            (8, 22),
            pygame.SRCALPHA
        )

        # Brillo exterior del disparo.
        pygame.draw.rect(
            self.image,
            (20, 100, 240),
            (0, 0, 8, 22),
            border_radius=4
        )

        # Centro luminoso.
        pygame.draw.rect(
            self.image,
            CELESTE,
            (2, 1, 4, 20),
            border_radius=2
        )

        self.rect = self.image.get_rect(
            midbottom=(x, y)
        )

        self.pos_y = float(self.rect.y)

    def update(self, dt):
        """Desplaza el disparo hacia arriba."""

        self.pos_y -= VELOCIDAD_DISPARO * dt

        self.rect.y = round(self.pos_y)

        # Eliminar al salir de la pantalla.
        if self.rect.bottom < 0:
            self.kill()


class Meteorito(pygame.sprite.Sprite):
    """Meteorito que aparece en una posición aleatoria."""

    def __init__(self, multiplicador=1.0):
        super().__init__()

        # Los meteoritos tendrán distintos tamaños.
        tamano = random.randint(32, 62)

        self.image = cargar_imagen(
            "meteorito.png",
            (tamano, tamano)
        )

        self.rect = self.image.get_rect()

        self.rect.x = random.randint(
            0,
            ANCHO - self.rect.width
        )

        # Aparece por encima de la ventana.
        self.rect.y = -self.rect.height

        self.pos_y = float(self.rect.y)

        # La velocidad aumenta según el nivel.
        self.velocidad = (
            random.randint(130, 220) * multiplicador
        )

        # Velocidad de rotación.
        self.angulo = 0
        self.velocidad_rotacion = random.choice(
            [-90, -60, 60, 90]
        )

        # Conservar imagen original para rotarla.
        self.imagen_original = self.image

        # Posición horizontal del centro.
        self.centro_x = self.rect.centerx

    def update(self, dt):
        """Desciende y rota el meteorito."""

        self.pos_y += self.velocidad * dt

        # Actualizar ángulo.
        self.angulo += self.velocidad_rotacion * dt

        # Rotar sin acumular deformación.
        self.image = pygame.transform.rotate(
            self.imagen_original,
            self.angulo
        )

        # Mantener el centro al cambiar el rectángulo.
        centro_y = round(
            self.pos_y + self.imagen_original.get_height() / 2
        )

        self.rect = self.image.get_rect(
            center=(self.centro_x, centro_y)
        )

        if self.rect.top > ALTO:
            self.kill()


class Enemigo(pygame.sprite.Sprite):
    """Nave enemiga con velocidad y resistencia."""

    def __init__(
        self,
        velocidad,
        resistencia,
        puede_disparar
    ):
        super().__init__()

        # Seleccionar sprite según la resistencia.
        if resistencia > 1:
            nombre_imagen = "enemigo_resistente.png"
        else:
            nombre_imagen = "enemigo.png"

        self.image = cargar_imagen(
            nombre_imagen,
            (64, 56)
        )

        self.rect = self.image.get_rect()

        self.rect.x = random.randint(
            0,
            ANCHO - self.rect.width
        )

        self.rect.bottom = 0

        # Posición decimal.
        self.pos_y = float(self.rect.y)

        # Características del enemigo.
        self.velocidad = velocidad
        self.resistencia = resistencia
        self.resistencia_inicial = resistencia

        # Si dispara será True.
        self.dispara = puede_disparar

        # Intervalo de disparo aleatorio.
        self.intervalo_disparo = random.randint(
            1700,
            2600
        )

        self.ultimo_disparo = pygame.time.get_ticks()

    def update(self, dt):
        """Desplaza al enemigo hacia abajo."""

        self.pos_y += self.velocidad * dt

        self.rect.y = round(self.pos_y)

        # Eliminar cuando abandona el escenario.
        if self.rect.top > ALTO:
            self.kill()

    def listo_para_disparar(self, tiempo_actual):
        """Comprueba si el enemigo puede disparar."""

        if not self.dispara:
            return False

        # Dispara cuando ya aparece en pantalla
        # y todavía está por encima del jugador.
        if not (0 < self.rect.bottom < ALTO - 100):
            return False

        if (
            tiempo_actual - self.ultimo_disparo
            >= self.intervalo_disparo
        ):
            self.ultimo_disparo = tiempo_actual

            return True

        return False

    def recibir_impacto(self):
        """
        Reduce la resistencia del enemigo.

        Devuelve True si el enemigo fue destruido.
        """

        self.resistencia -= 1

        if self.resistencia <= 0:
            self.kill()
            return True

        return False


class DisparoEnemigo(pygame.sprite.Sprite):
    """Proyectil rojo lanzado por los enemigos."""

    def __init__(self, x, y):
        super().__init__()

        self.image = pygame.Surface(
            (8, 20),
            pygame.SRCALPHA
        )

        pygame.draw.rect(
            self.image,
            ROJO,
            (0, 0, 8, 20),
            border_radius=4
        )

        pygame.draw.rect(
            self.image,
            AMARILLO,
            (2, 2, 4, 16),
            border_radius=2
        )

        self.rect = self.image.get_rect(
            midtop=(x, y)
        )

        self.pos_y = float(self.rect.y)

    def update(self, dt):
        """Desplaza el proyectil enemigo hacia abajo."""

        self.pos_y += VELOCIDAD_DISPARO_ENEMIGO * dt

        self.rect.y = round(self.pos_y)

        if self.rect.top > ALTO:
            self.kill()


class Explosion(pygame.sprite.Sprite):
    """Animación de explosión sin archivos externos."""

    def __init__(self, posicion):
        super().__init__()

        self.image = pygame.Surface(
            (90, 90),
            pygame.SRCALPHA
        )

        self.rect = self.image.get_rect(
            center=posicion
        )

        # Duración expresada en segundos.
        self.duracion = 0.35

        # Tiempo transcurrido desde la creación.
        self.tiempo = 0.0

    def update(self, dt):
        """Dibuja una explosión que crece y desaparece."""

        self.tiempo += dt

        if self.tiempo >= self.duracion:
            self.kill()
            return

        # Progreso desde 0.0 hasta 1.0.
        progreso = self.tiempo / self.duracion

        radio = int(6 + progreso * 35)

        opacidad = int(
            255 * (1.0 - progreso)
        )

        # Limpiar el fotograma anterior.
        self.image.fill((0, 0, 0, 0))

        # Círculo exterior.
        pygame.draw.circle(
            self.image,
            (255, 100, 20, opacidad),
            (45, 45),
            radio
        )

        # Núcleo de la explosión.
        pygame.draw.circle(
            self.image,
            (255, 225, 90, opacidad),
            (45, 45),
            max(3, radio // 2)
        )
