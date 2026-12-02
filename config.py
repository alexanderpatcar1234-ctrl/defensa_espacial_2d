# config.py
# Configuración general de Defensa Espacial 2D.
# SESIÓN 2: cinco niveles, vidas y dificultad progresiva.

# Dimensiones de la ventana.
ANCHO = 960
ALTO = 540

# Fotogramas por segundo.
FPS = 60

# Colores utilizados en la interfaz.
NEGRO_ESPACIO = (5, 9, 28)
BLANCO = (255, 255, 255)
CELESTE = (65, 220, 255)
AZUL = (30, 170, 255)
ROJO = (255, 85, 85)
AMARILLO = (255, 220, 65)
VERDE = (65, 220, 135)
GRIS = (135, 145, 165)

# Movimiento del jugador.
VELOCIDAD_NAVE = 350

# Sistema de vidas.
VIDAS_INICIALES = 3

# Protección temporal después de recibir daño.
# El valor se expresa en milisegundos.
INVULNERABILIDAD_MS = 1500

# Disparos del jugador.
VELOCIDAD_DISPARO = 570
INTERVALO_DISPARO = 220

# Disparos enemigos.
VELOCIDAD_DISPARO_ENEMIGO = 260

# Puntuación.
PUNTOS_METEORITO = 10
PUNTOS_ENEMIGO = 20
PUNTOS_ENEMIGO_RESISTENTE = 60

# Bonificaciones.
BONO_NIVEL = 100
BONO_VIDA_FINAL = 50

# ------------------------------------------
# CONFIGURACIÓN DE LOS CINCO NIVELES
# ------------------------------------------
#
# objetivo:
# Cantidad de objetos que deben destruirse.
#
# intervalo_meteorito:
# Tiempo entre apariciones en milisegundos.
#
# velocidad_meteorito:
# Multiplicador de velocidad.
#
# intervalo_enemigo:
# Tiempo entre apariciones de naves enemigas.
# Cero significa que no aparecen.
#
# resistencia_enemigo:
# Cantidad de impactos necesarios para destruirlo.
#
# disparos_enemigos:
# Determina si las naves enemigas disparan.

NIVELES = [
    {
        "nombre": "INICIACION",
        "objetivo": 10,
        "intervalo_meteorito": 850,
        "velocidad_meteorito": 1.0,
        "intervalo_enemigo": 0,
        "velocidad_enemigo": 100,
        "resistencia_enemigo": 1,
        "disparos_enemigos": False,
    },
    {
        "nombre": "ALERTA",
        "objetivo": 15,
        "intervalo_meteorito": 650,
        "velocidad_meteorito": 1.6,
        "intervalo_enemigo": 0,
        "velocidad_enemigo": 120,
        "resistencia_enemigo": 1,
        "disparos_enemigos": False,
    },
    {
        "nombre": "INVASION",
        "objetivo": 20,
        "intervalo_meteorito": 600,
        "velocidad_meteorito": 1.4,
        "intervalo_enemigo": 1200,
        "velocidad_enemigo": 120,
        "resistencia_enemigo": 1,
        "disparos_enemigos": True,
    },
    {
        "nombre": "RESISTENCIA",
        "objetivo": 25,
        "intervalo_meteorito": 500,
        "velocidad_meteorito": 1.6,
        "intervalo_enemigo": 1800,
        "velocidad_enemigo": 145,
        "resistencia_enemigo": 2,
        "disparos_enemigos": True,
    },
    {
        "nombre": "BATALLA FINAL",
        "objetivo": 30,
        "intervalo_meteorito": 400,
        "velocidad_meteorito": 1.8,
        "intervalo_enemigo": 1400,
        "velocidad_enemigo": 175,
        "resistencia_enemigo": 2,
        "disparos_enemigos": True,
    },
]
