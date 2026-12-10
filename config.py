# config.py
# Configuración general de Defensa Espacial 2D (10 Niveles, Modo Infinito, Jefes Variados y Ranking).

ANCHO = 1200
ALTO = 675
FPS = 60

NEGRO_ESPACIO = (5, 9, 26)
BLANCO = (255, 255, 255)
CELESTE = (65, 220, 255)
CELESTE_OSCURO = (18, 95, 165)
AZUL = (30, 170, 255)
AZUL_HUD = (10, 26, 62)
ROJO = (255, 45, 55)
ROJO_OSCURO = (175, 10, 25)
ROSA_LASER = (255, 185, 200)
AMARILLO = (255, 225, 70)
NARANJA = (255, 115, 20)
VERDE = (65, 220, 135)
GRIS = (135, 145, 165)
MORADO = (185, 95, 255)
DORADO = (255, 200, 45)

# Movimiento del jugador.
VELOCIDAD_NAVE = 395

# Sistema de vidas y escudo.
VIDAS_INICIALES = 3
VIDAS_MAXIMAS = 5
INVULNERABILIDAD_MS = 1500
DURACION_ESCUDO_MS = 8000

# Disparos normales del jugador.
VELOCIDAD_DISPARO = 680
INTERVALO_DISPARO = 180

# Rayo láser potente en línea recta.
DURACION_LASER_MS = 450
ENFRIAMIENTO_LASER_MS = 3000
ANCHO_HAZ_LASER = 26

# Misiles seguidores (hasta 3 unidades).
MAX_MISILES = 3
MISILES_INICIALES = 3
VELOCIDAD_MISIL = 470
VELOCIDAD_GIRO_MISIL = 8.0
INTERVALO_MISIL = 260

# Disparos enemigos.
VELOCIDAD_DISPARO_ENEMIGO = 290
VELOCIDAD_DISPARO_JEFE = 365

# Configuración base de Jefes.
VIDA_JEFE_BASE = 500
VELOCIDAD_JEFE_BASE = 175
PUNTOS_JEFE_BASE = 1500

JEFES_TIPOS = [
    {
        "tipo": 1,
        "nombre": "ACORAZADO CARMESI",
        "imagen": "jefe_1.png",
        "vida_mult": 1.0,
        "vel_mult": 1.0,
        "color_barra": ROJO,
    },
    {
        "tipo": 2,
        "nombre": "INTERCEPTOR ESPECTRAL",
        "imagen": "jefe_2.png",
        "vida_mult": 1.25,
        "vel_mult": 1.35,
        "color_barra": MORADO,
    },
    {
        "tipo": 3,
        "nombre": "COLOSO SOLAR",
        "imagen": "jefe_3.png",
        "vida_mult": 1.55,
        "vel_mult": 0.90,
        "color_barra": DORADO,
    },
]

# Probabilidad de soltar recompensa al destruir meteorito o enemigo (0.0 a 1.0).
PROB_RECOMPENSA_METEORITO = 0.16
PROB_RECOMPENSA_ENEMIGO = 0.28
VELOCIDAD_RECOMPENSA = 145

# Puntuación.
PUNTOS_METEORITO = 10
PUNTOS_ENEMIGO = 20
PUNTOS_ENEMIGO_RESISTENTE = 60
PUNTOS_RECOMPENSA = 25

# Bonificaciones.
BONO_NIVEL = 100
BONO_VIDA_FINAL = 50

# Evolución de la nave según el puntaje acumulado.
MEJORAS_NAVE = [
    {
        "nivel": 1,
        "puntos_requeridos": 0,
        "nombre": "Nave Estándar (LVL 1)",
        "velocidad_mult": 1.0,
        "intervalo_mult": 1.0,
        "canones": 1,
        "tamano": (74, 74),
    },
    {
        "nivel": 2,
        "puntos_requeridos": 350,
        "nombre": "Nave Táctica (LVL 2)",
        "velocidad_mult": 1.12,
        "intervalo_mult": 0.85,
        "canones": 2,
        "tamano": (82, 82),
    },
    {
        "nivel": 3,
        "puntos_requeridos": 900,
        "nombre": "Nave Mejorada (LVL 3)",
        "velocidad_mult": 1.24,
        "intervalo_mult": 0.72,
        "canones": 3,
        "tamano": (92, 92),
    },
]

# 10 Niveles para el Modo Campaña.
NIVELES = [
    {"nombre": "INICIACION", "objetivo": 10, "intervalo_meteorito": 850, "velocidad_meteorito": 1.0, "intervalo_enemigo": 0, "velocidad_enemigo": 100, "resistencia_enemigo": 1, "disparos_enemigos": False},
    {"nombre": "ALERTA", "objetivo": 14, "intervalo_meteorito": 720, "velocidad_meteorito": 1.3, "intervalo_enemigo": 0, "velocidad_enemigo": 115, "resistencia_enemigo": 1, "disparos_enemigos": False},
    {"nombre": "PATRULLA", "objetivo": 16, "intervalo_meteorito": 680, "velocidad_meteorito": 1.35, "intervalo_enemigo": 1400, "velocidad_enemigo": 120, "resistencia_enemigo": 1, "disparos_enemigos": False},
    {"nombre": "INVASION", "objetivo": 18, "intervalo_meteorito": 620, "velocidad_meteorito": 1.4, "intervalo_enemigo": 1250, "velocidad_enemigo": 125, "resistencia_enemigo": 1, "disparos_enemigos": True},
    {"nombre": "ASEDIO", "objetivo": 20, "intervalo_meteorito": 580, "velocidad_meteorito": 1.5, "intervalo_enemigo": 1500, "velocidad_enemigo": 135, "resistencia_enemigo": 2, "disparos_enemigos": True},
    {"nombre": "TORMENTA", "objetivo": 22, "intervalo_meteorito": 480, "velocidad_meteorito": 1.65, "intervalo_enemigo": 1350, "velocidad_enemigo": 145, "resistencia_enemigo": 2, "disparos_enemigos": True},
    {"nombre": "VANGUARDIA", "objetivo": 24, "intervalo_meteorito": 460, "velocidad_meteorito": 1.7, "intervalo_enemigo": 1200, "velocidad_enemigo": 155, "resistencia_enemigo": 2, "disparos_enemigos": True},
    {"nombre": "RESISTENCIA", "objetivo": 26, "intervalo_meteorito": 430, "velocidad_meteorito": 1.75, "intervalo_enemigo": 1100, "velocidad_enemigo": 165, "resistencia_enemigo": 2, "disparos_enemigos": True},
    {"nombre": "ANIQUILACION", "objetivo": 28, "intervalo_meteorito": 400, "velocidad_meteorito": 1.8, "intervalo_enemigo": 1000, "velocidad_enemigo": 175, "resistencia_enemigo": 3, "disparos_enemigos": True},
    {"nombre": "BATALLA FINAL", "objetivo": 30, "intervalo_meteorito": 420, "velocidad_meteorito": 1.8, "intervalo_enemigo": 1100, "velocidad_enemigo": 180, "resistencia_enemigo": 3, "disparos_enemigos": True},
]

# Perfiles rápidos predefinidos en el menú.
USUARIOS_PREDEFINIDOS = ["PILOTO 1", "PILOTO 2", "PILOTO 3", "INVITADO"]

MODELOS_NAVE = [
    {
        "id": "interceptor",
        "nombre": "INTERCEPTOR",
        "desc": "Equilibrada",
        "vel_mult": 1.0,
        "cad_mult": 1.0,
    },
    {
        "id": "veloz",
        "nombre": "VIPER X",
        "desc": "+20% Velocidad",
        "vel_mult": 1.20,
        "cad_mult": 1.05,
    },
    {
        "id": "titan",
        "nombre": "TITÁN",
        "desc": "+15% Cadencia",
        "vel_mult": 0.90,
        "cad_mult": 0.85,
    },
]