# generar_recursos.py
# Genera los sprites PNG del videojuego.
#
# Recursos que se crearán:
# 1. nave.png
# 2. meteorito.png
# 3. enemigo.png
# 4. enemigo_resistente.png
#
# Todos tendrán fondo transparente.
# Se utiliza pygame.draw y pygame.image.save.

from pathlib import Path
import pygame

# Carpeta donde se guardarán las imágenes.
CARPETA = Path("assets") / "imagenes"

# Crear las carpetas si todavía no existen.
CARPETA.mkdir(parents=True, exist_ok=True)

# Inicializar Pygame.
pygame.init()


def guardar_imagen(nombre, superficie):
    """Guarda una superficie como archivo PNG."""

    ruta = CARPETA / nombre

    pygame.image.save(superficie, str(ruta))

    print(f"Imagen generada: {ruta}")


def crear_nave():
    """Crea el sprite de la nave del jugador."""

    imagen = pygame.Surface(
        (64, 64),
        pygame.SRCALPHA
    )

    # Alas posteriores.
    pygame.draw.polygon(
        imagen,
        (20, 110, 220),
        [(16, 29), (2, 55), (25, 49)]
    )

    pygame.draw.polygon(
        imagen,
        (20, 110, 220),
        [(48, 29), (62, 55), (39, 49)]
    )

    # Cuerpo principal.
    pygame.draw.polygon(
        imagen,
        (45, 210, 255),
        [(32, 3), (13, 52), (51, 52)]
    )

    # Zona central iluminada.
    pygame.draw.polygon(
        imagen,
        (175, 245, 255),
        [(32, 11), (25, 43), (39, 43)]
    )

    # Cabina.
    pygame.draw.ellipse(
        imagen,
        (10, 65, 145),
        (25, 23, 14, 20)
    )

    # Reflejo de la cabina.
    pygame.draw.ellipse(
        imagen,
        (135, 235, 255),
        (28, 25, 5, 10)
    )

    # Motores.
    pygame.draw.rect(
        imagen,
        (255, 160, 35),
        (18, 49, 9, 11)
    )

    pygame.draw.rect(
        imagen,
        (255, 160, 35),
        (37, 49, 9, 11)
    )

    # Centro del propulsor.
    pygame.draw.polygon(
        imagen,
        (255, 80, 35),
        [(27, 52), (32, 63), (37, 52)]
    )

    return imagen


def crear_meteorito():
    """Crea un meteorito con relieve y cráteres."""

    imagen = pygame.Surface(
        (64, 64),
        pygame.SRCALPHA
    )

    # Contorno irregular.
    puntos = [
        (15, 7), (38, 4), (56, 17),
        (61, 37), (45, 58), (23, 60),
        (6, 44), (4, 23)
    ]

    pygame.draw.polygon(
        imagen,
        (75, 80, 100),
        puntos
    )

    # Superficie principal.
    pygame.draw.polygon(
        imagen,
        (145, 150, 165),
        [
            (18, 11), (39, 9), (52, 21),
            (55, 36), (43, 51), (24, 54),
            (11, 41), (10, 24)
        ]
    )

    # Zona iluminada.
    pygame.draw.polygon(
        imagen,
        (185, 190, 205),
        [(18, 12), (37, 10), (29, 26), (12, 29)]
    )

    # Cráteres.
    pygame.draw.circle(
        imagen,
        (90, 95, 115),
        (25, 27),
        9
    )

    pygame.draw.circle(
        imagen,
        (95, 100, 120),
        (44, 39),
        7
    )

    pygame.draw.circle(
        imagen,
        (105, 110, 125),
        (20, 45),
        4
    )

    return imagen


def crear_enemigo(resistente=False):
    """Crea una nave enemiga normal o resistente."""

    imagen = pygame.Surface(
        (64, 56),
        pygame.SRCALPHA
    )

    # Colores según el tipo de enemigo.
    if resistente:
        principal = (150, 65, 225)
        secundario = (95, 35, 165)
        cabina = (255, 210, 65)
    else:
        principal = (235, 65, 90)
        secundario = (145, 30, 75)
        cabina = (255, 170, 55)

    # Alas laterales.
    pygame.draw.polygon(
        imagen,
        secundario,
        [(22, 14), (2, 30), (3, 44), (29, 37)]
    )

    pygame.draw.polygon(
        imagen,
        secundario,
        [(42, 14), (62, 30), (61, 44), (35, 37)]
    )

    # Cuerpo orientado hacia abajo.
    pygame.draw.polygon(
        imagen,
        principal,
        [(32, 51), (15, 9), (49, 9)]
    )

    # Cabina.
    pygame.draw.ellipse(
        imagen,
        cabina,
        (25, 17, 14, 18)
    )

    # Motores superiores.
    pygame.draw.rect(
        imagen,
        (75, 190, 255),
        (15, 4, 10, 12)
    )

    pygame.draw.rect(
        imagen,
        (75, 190, 255),
        (39, 4, 10, 12)
    )

    # Blindaje adicional para enemigos resistentes.
    if resistente:
        pygame.draw.rect(
            imagen,
            (215, 190, 255),
            (10, 25, 10, 5)
        )

        pygame.draw.rect(
            imagen,
            (215, 190, 255),
            (44, 25, 10, 5)
        )

    return imagen


# Generar y guardar todas las imágenes.
guardar_imagen("nave.png", crear_nave())

guardar_imagen("meteorito.png", crear_meteorito())

guardar_imagen(
    "enemigo.png",
    crear_enemigo(resistente=False)
)

guardar_imagen(
    "enemigo_resistente.png",
    crear_enemigo(resistente=True)
)

pygame.quit()

print("Recursos gráficos generados correctamente.")
