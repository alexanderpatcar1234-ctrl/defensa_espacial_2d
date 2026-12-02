# recursos.py
# Genera los sprites PNG del videojuego: 3 modelos de nave distintos (Interceptor, Viper X, Titán) en 3 niveles para J1 y J2.

from pathlib import Path
import pygame

CARPETA = Path("assets") / "imagenes"
CARPETA.mkdir(parents=True, exist_ok=True)

pygame.init()


def guardar_imagen(nombre, superficie):
    ruta = CARPETA / nombre
    pygame.image.save(superficie, str(ruta))
    print(f"Imagen generada: {ruta}")


def crear_nave_nivel(modelo="interceptor", nivel=1, jugador=1):
    """Genera 3 formas de nave distintas en 3 niveles de evolución para J1 (Azul) y J2 (Verde)."""
    img = pygame.Surface((128, 128), pygame.SRCALPHA)

    if jugador == 1:
        blanco_casco = (232, 240, 252)
        plata_sombra = (125, 145, 185)
        acento = (35, 155, 255)
        brillo = (95, 240, 255)
        cabina = (12, 32, 68)
        fuego_ext = (25, 130, 255, 140)
    else:
        blanco_casco = (230, 250, 238)
        plata_sombra = (110, 170, 140)
        acento = (35, 200, 115)
        brillo = (120, 255, 175)
        cabina = (14, 58, 36)
        fuego_ext = (30, 210, 110, 140)

    # --- MODELO 1: INTERCEPTOR (Forma Delta Clásica) ---
    if modelo == "interceptor":
        motores_x = [48, 64, 80] if nivel >= 2 else [52, 76]
        for mx in motores_x:
            pygame.draw.polygon(img, fuego_ext, [(mx - 7, 96), (mx, 125), (mx + 7, 96)])
            pygame.draw.polygon(img, brillo, [(mx - 4, 96), (mx, 117), (mx + 4, 96)])

        if nivel >= 2:
            pygame.draw.polygon(img, plata_sombra, [(40, 56), (8, 96), (26, 98), (46, 78)])
            pygame.draw.polygon(img, blanco_casco, [(40, 58), (13, 92), (26, 93), (45, 75)])
            pygame.draw.polygon(img, plata_sombra, [(88, 56), (120, 96), (102, 98), (82, 78)])
            pygame.draw.polygon(img, blanco_casco, [(88, 58), (115, 92), (102, 93), (83, 75)])

        if nivel >= 3:
            for cx in (34, 94):
                pygame.draw.rect(img, (75, 95, 130), (cx - 4, 34, 8, 42), border_radius=2)
                pygame.draw.circle(img, brillo, (cx, 33), 4)

        pygame.draw.polygon(img, plata_sombra, [(46, 44), (20, 88), (48, 86)])
        pygame.draw.polygon(img, blanco_casco, [(46, 46), (25, 84), (48, 82)])
        pygame.draw.polygon(img, acento, [(45, 54), (30, 80), (46, 78)])

        pygame.draw.polygon(img, plata_sombra, [(82, 44), (108, 88), (80, 86)])
        pygame.draw.polygon(img, blanco_casco, [(82, 46), (103, 84), (80, 82)])
        pygame.draw.polygon(img, acento, [(83, 54), (98, 80), (82, 78)])

        pygame.draw.polygon(img, plata_sombra, [(64, 10), (44, 94), (84, 94)])
        pygame.draw.polygon(img, blanco_casco, [(64, 13), (47, 91), (81, 91)])

        pygame.draw.polygon(img, cabina, [(64, 34), (55, 62), (64, 68), (73, 62)])
        pygame.draw.polygon(img, brillo, [(64, 38), (58, 59), (64, 63), (70, 59)], width=2)

    # --- MODELO 2: VIPER X (Alas invertidas hacia adelante, aguja veloz) ---
    elif modelo == "veloz":
        motores_x = [56, 64, 72] if nivel >= 2 else [58, 70]
        for mx in motores_x:
            pygame.draw.polygon(img, fuego_ext, [(mx - 5, 98), (mx, 127), (mx + 5, 98)])
            pygame.draw.polygon(img, brillo, [(mx - 3, 98), (mx, 119), (mx + 3, 98)])

        # Alas invertidas (puntas hacia arriba)
        pygame.draw.polygon(img, plata_sombra, [(52, 62), (16, 36), (24, 78), (52, 86)])
        pygame.draw.polygon(img, blanco_casco, [(52, 65), (21, 43), (28, 75), (52, 83)])
        pygame.draw.line(img, brillo, (20, 41), (48, 66), 3)

        pygame.draw.polygon(img, plata_sombra, [(76, 62), (112, 36), (104, 78), (76, 86)])
        pygame.draw.polygon(img, blanco_casco, [(76, 65), (107, 43), (100, 75), (76, 83)])
        pygame.draw.line(img, brillo, (108, 41), (80, 66), 3)

        if nivel >= 2:
            # Estabilizadores traseros en X
            pygame.draw.polygon(img, acento, [(48, 80), (14, 102), (32, 104), (50, 90)])
            pygame.draw.polygon(img, acento, [(80, 80), (114, 102), (96, 104), (78, 90)])

        if nivel >= 3:
            # Agujas láser en las puntas de las alas invertidas
            for cx in (20, 108):
                pygame.draw.rect(img, brillo, (cx - 2, 20, 4, 24))
                pygame.draw.circle(img, (255, 255, 255), (cx, 19), 3)

        # Fuselaje aguja ultra delgado
        pygame.draw.polygon(img, plata_sombra, [(64, 4), (49, 98), (79, 98)])
        pygame.draw.polygon(img, blanco_casco, [(64, 8), (52, 95), (76, 95)])
        pygame.draw.polygon(img, acento, [(64, 16), (57, 92), (71, 92)])

        # Cabina alargada
        pygame.draw.polygon(img, cabina, [(64, 28), (58, 66), (64, 72), (70, 66)])
        pygame.draw.polygon(img, brillo, [(64, 32), (60, 63), (64, 68), (68, 63)], width=2)

    # --- MODELO 3: TITÁN (Acorazado pesado de doble proa) ---
    else:
        motores_x = [38, 54, 74, 90] if nivel >= 2 else [42, 64, 86]
        for mx in motores_x:
            pygame.draw.polygon(img, fuego_ext, [(mx - 7, 96), (mx, 122), (mx + 7, 96)])
            pygame.draw.polygon(img, brillo, [(mx - 4, 96), (mx, 114), (mx + 4, 96)])

        # Bloques laterales blindados
        pygame.draw.polygon(img, plata_sombra, [(36, 26), (12, 48), (12, 94), (40, 94)])
        pygame.draw.polygon(img, blanco_casco, [(36, 30), (16, 50), (16, 90), (40, 90)])
        pygame.draw.rect(img, acento, (20, 52, 12, 34), border_radius=2)

        pygame.draw.polygon(img, plata_sombra, [(92, 26), (116, 48), (116, 94), (88, 94)])
        pygame.draw.polygon(img, blanco_casco, [(92, 30), (112, 50), (112, 90), (88, 90)])
        pygame.draw.rect(img, acento, (96, 52, 12, 34), border_radius=2)

        if nivel >= 2:
            # Hombreras pesadas
            pygame.draw.polygon(img, plata_sombra, [(14, 56), (4, 72), (4, 98), (16, 94)])
            pygame.draw.polygon(img, plata_sombra, [(114, 56), (124, 72), (124, 98), (112, 94)])

        if nivel >= 3:
            # Torretas dobles frontales
            for cx in (26, 102):
                pygame.draw.rect(img, (75, 95, 130), (cx - 5, 16, 10, 26), border_radius=2)
                pygame.draw.circle(img, brillo, (cx, 15), 5)

        # Doble proa central
        pygame.draw.polygon(img, plata_sombra, [(46, 18), (36, 96), (92, 96), (82, 18), (64, 34)])
        pygame.draw.polygon(img, blanco_casco, [(48, 22), (40, 92), (88, 92), (80, 22), (64, 38)])

        # Cabina panorámica ancha
        pygame.draw.rect(img, cabina, (48, 48, 32, 22), border_radius=6)
        pygame.draw.rect(img, brillo, (48, 48, 32, 22), width=2, border_radius=6)
        pygame.draw.circle(img, brillo, (64, 80), 6)

    return img


def crear_meteorito():
    img = pygame.Surface((96, 96), pygame.SRCALPHA)
    poligono_ext = [(24, 10), (56, 7), (82, 24), (89, 54), (70, 84), (36, 88), (11, 66), (9, 34)]
    poligono_int = [(28, 15), (54, 13), (76, 27), (82, 52), (66, 77), (38, 81), (17, 62), (16, 36)]
    pygame.draw.polygon(img, (120, 48, 18), poligono_ext)
    pygame.draw.polygon(img, (44, 42, 52), poligono_int)
    pygame.draw.polygon(img, (64, 60, 74), [(28, 16), (53, 14), (44, 38), (19, 37)])
    pygame.draw.polygon(img, (32, 30, 40), [(44, 38), (76, 28), (81, 52), (54, 62)])
    pygame.draw.polygon(img, (52, 49, 62), [(18, 61), (44, 38), (54, 62), (38, 80)])
    grietas = [
        [(28, 22), (44, 38), (64, 31), (77, 42)],
        [(44, 38), (35, 56), (22, 64)],
        [(35, 56), (54, 62), (66, 75)],
        [(52, 16), (48, 30)],
    ]
    for trazo in grietas:
        pygame.draw.lines(img, (255, 95, 15), False, trazo, 4)
        pygame.draw.lines(img, (255, 215, 75), False, trazo, 2)
    return img


def crear_enemigo(resistente=False):
    img = pygame.Surface((96, 84), pygame.SRCALPHA)
    casco_oscuro = (32, 34, 46) if not resistente else (42, 28, 56)
    casco_medio = (58, 62, 80) if not resistente else (76, 52, 98)
    neon_rojo = (255, 45, 55)
    nucleo_brillo = (255, 175, 95)

    for px in (34, 62):
        pygame.draw.polygon(img, neon_rojo, [(px - 5, 16), (px, 2), (px + 5, 16)])
        pygame.draw.polygon(img, nucleo_brillo, [(px - 2, 16), (px, 6), (px + 2, 16)])

    pygame.draw.polygon(img, casco_oscuro, [(36, 20), (4, 36), (16, 56), (40, 46)])
    pygame.draw.polygon(img, casco_medio, [(36, 24), (10, 37), (19, 51), (39, 43)])
    pygame.draw.line(img, neon_rojo, (12, 38), (35, 30), 2)

    pygame.draw.polygon(img, casco_oscuro, [(60, 20), (92, 36), (80, 56), (56, 46)])
    pygame.draw.polygon(img, casco_medio, [(60, 24), (86, 37), (77, 51), (57, 43)])
    pygame.draw.line(img, neon_rojo, (84, 38), (61, 30), 2)

    pygame.draw.polygon(img, casco_oscuro, [(48, 78), (28, 16), (68, 16)])
    pygame.draw.polygon(img, casco_medio, [(48, 70), (34, 20), (62, 20)])

    pygame.draw.polygon(img, neon_rojo, [(48, 34), (40, 48), (48, 60), (56, 48)])
    pygame.draw.circle(img, nucleo_brillo, (48, 47), 4)

    if resistente:
        pygame.draw.line(img, (220, 90, 255), (22, 46), (38, 56), 3)
        pygame.draw.line(img, (220, 90, 255), (74, 46), (58, 56), 3)
    return img


def crear_jefe(tipo=1):
    img = pygame.Surface((280, 170), pygame.SRCALPHA)
    if tipo == 1:
        casco_ext, casco_med, casco_claro = (26, 28, 40), (54, 58, 78), (85, 92, 118)
        neon, brillo = (255, 42, 55), (255, 165, 65)
    elif tipo == 2:
        casco_ext, casco_med, casco_claro = (28, 18, 48), (62, 36, 102), (98, 62, 150)
        neon, brillo = (195, 75, 255), (120, 245, 255)
    else:
        casco_ext, casco_med, casco_claro = (44, 32, 20), (88, 64, 34), (132, 98, 48)
        neon, brillo = (255, 195, 35), (255, 255, 210)

    for px in (72, 112, 168, 208):
        pygame.draw.polygon(img, neon, [(px - 8, 28), (px, 4), (px + 8, 28)])
        pygame.draw.polygon(img, brillo, [(px - 4, 28), (px, 10), (px + 4, 28)])

    if tipo == 2:
        pygame.draw.polygon(img, casco_ext, [(105, 30), (8, 86), (34, 134), (105, 88)])
        pygame.draw.polygon(img, casco_med, [(105, 36), (22, 85), (42, 122), (102, 82)])
        pygame.draw.polygon(img, casco_ext, [(175, 30), (272, 86), (246, 134), (175, 88)])
        pygame.draw.polygon(img, casco_med, [(175, 36), (258, 85), (238, 122), (178, 82)])
    elif tipo == 3:
        pygame.draw.polygon(img, casco_ext, [(98, 24), (10, 46), (10, 116), (98, 104)])
        pygame.draw.polygon(img, casco_med, [(98, 32), (22, 50), (22, 108), (98, 96)])
        pygame.draw.polygon(img, casco_ext, [(182, 24), (270, 46), (270, 116), (182, 104)])
        pygame.draw.polygon(img, casco_med, [(182, 32), (258, 50), (258, 108), (182, 96)])
    else:
        pygame.draw.polygon(img, casco_ext, [(100, 32), (8, 62), (26, 106), (104, 94)])
        pygame.draw.polygon(img, casco_med, [(100, 38), (20, 64), (34, 98), (102, 88)])
        pygame.draw.polygon(img, casco_ext, [(180, 32), (272, 62), (254, 106), (176, 94)])
        pygame.draw.polygon(img, casco_med, [(180, 38), (260, 64), (246, 98), (178, 88)])

    pygame.draw.line(img, neon, (26, 68), (96, 46), 3)
    pygame.draw.line(img, neon, (254, 68), (184, 46), 3)

    for tx in (52, 90, 190, 228):
        pygame.draw.rect(img, casco_claro, (tx - 5, 82, 10, 36), border_radius=2)
        pygame.draw.circle(img, neon, (tx, 120), 5)
        pygame.draw.circle(img, brillo, (tx, 120), 2)

    pygame.draw.polygon(img, casco_ext, [(140, 160), (90, 24), (190, 24)])
    pygame.draw.polygon(img, casco_med, [(140, 148), (100, 30), (180, 30)])
    pygame.draw.polygon(img, casco_claro, [(140, 130), (114, 38), (166, 38)])

    pygame.draw.polygon(img, neon, [(140, 64), (122, 88), (140, 114), (158, 88)])
    pygame.draw.circle(img, brillo, (140, 88), 10)
    pygame.draw.circle(img, (255, 255, 255), (140, 88), 4)
    return img


# Generar los 3 modelos en sus 3 niveles para J1 y J2
for mod in ("interceptor", "veloz", "titan"):
    for lvl in (1, 2, 3):
        guardar_imagen(f"nave_{mod}_lvl{lvl}.png", crear_nave_nivel(mod, lvl, jugador=1))
        guardar_imagen(f"nave2_{mod}_lvl{lvl}.png", crear_nave_nivel(mod, lvl, jugador=2))

# Respaldos genéricos
guardar_imagen("nave_lvl1.png", crear_nave_nivel("interceptor", 1, jugador=1))
guardar_imagen("nave2_lvl1.png", crear_nave_nivel("interceptor", 1, jugador=2))
guardar_imagen("meteorito.png", crear_meteorito())
guardar_imagen("enemigo.png", crear_enemigo(resistente=False))
guardar_imagen("enemigo_resistente.png", crear_enemigo(resistente=True))
guardar_imagen("jefe_1.png", crear_jefe(1))
guardar_imagen("jefe_2.png", crear_jefe(2))
guardar_imagen("jefe_3.png", crear_jefe(3))

pygame.quit()
print("Recursos gráficos generados correctamente.")