# Defensa Espacial 2D

Videojuego desarrollado con Python y pygame-ce.

## Sesión 1: Prototipo inicial

Funcionalidades implementadas:

- Ventana y escenario espacial.
- Movimiento de la nave.
- Disparos.
- Generación de meteoritos.
- Detección de colisiones.
- Puntuación e impactos.

## Requisitos

- Python compatible con las dependencias.
- pygame-ce.

## Instalación

Crear y activar un entorno virtual.

Instalar dependencias:

    python -m pip install -r requirements.txt

## Ejecución

    python main.py

## Controles

- A/D o flechas: mover la nave.
- Espacio: disparar.
- ESC: salir.

## Próximas funcionalidades

- Cinco niveles.
- Enemigos y dificultad progresiva.
- Vidas y Game Over.
- Menú e ingreso del nombre del jugador.
- Ranking TOP 10.
- Publicación web y API de puntuaciones.

## Sesión 2: Niveles y mejoras gráficas

Se implementaron las siguientes funcionalidades:

- Cinco niveles de dificultad progresiva.
- Sprites PNG para la nave, meteoritos y enemigos.
- Animación de rotación de meteoritos.
- Naves enemigas con disparos.
- Enemigos resistentes.
- Sistema de tres vidas.
- Invulnerabilidad temporal.
- Explosiones animadas.
- Puntuación acumulativa.
- Bonificaciones por nivel.
- Pantallas de victoria y derrota.
- Reinicio de partida.

## Recursos gráficos

Los recursos están ubicados en:

assets/imagenes/

Se pueden volver a generar con:

    python generar_recursos.py

## Controles

- A/D o flechas: mover la nave.
- ESPACIO: disparar o avanzar de nivel.
- R: reiniciar después de ganar o perder.
- ESC: cerrar el juego.

## Próxima sesión

- Menú principal.
- Ingreso del nombre del jugador.
- Pausa y reanudación.
- Ranking TOP 10.
- Mejoras finales de interfaz y sonido.
