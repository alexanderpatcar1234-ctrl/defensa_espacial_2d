# main.py
# DEFENSA ESPACIAL 2D
# SESIÓN 2: niveles, enemigos y mejoras gráficas.
#
# Funcionalidades:
# - Cinco niveles.
# - Meteoritos con sprites PNG y rotación.
# - Naves enemigas normales y resistentes.
# - Disparos enemigos.
# - Puntuación acumulada.
# - Tres vidas.
# - Invulnerabilidad después de recibir daño.
# - Explosiones animadas.
# - Victoria, derrota y reinicio.
#
# Se utiliza asyncio para facilitar la futura
# adaptación del videojuego a Pygbag.

import asyncio
import random

import pygame

from config import (
    ANCHO,
    ALTO,
    FPS,
    NEGRO_ESPACIO,
    BLANCO,
    CELESTE,
    ROJO,
    AMARILLO,
    VERDE,
    VIDAS_INICIALES,
    INVULNERABILIDAD_MS,
    INTERVALO_DISPARO,
    PUNTOS_METEORITO,
    PUNTOS_ENEMIGO,
    PUNTOS_ENEMIGO_RESISTENTE,
    BONO_NIVEL,
    BONO_VIDA_FINAL,
    NIVELES,
)

from entidades import (
    Nave,
    Disparo,
    Meteorito,
    Enemigo,
    DisparoEnemigo,
    Explosion,
)


async def main():
    """Función principal del videojuego."""

    # Inicializar Pygame.
    pygame.init()

    # Crear ventana.
    pantalla = pygame.display.set_mode(
        (ANCHO, ALTO)
    )

    pygame.display.set_caption(
        "Defensa Espacial 2D - Sesion 2"
    )

    # Controlar fotogramas.
    reloj = pygame.time.Clock()

    # Fuentes de la interfaz.
    fuente = pygame.font.Font(None, 32)
    fuente_grande = pygame.font.Font(None, 64)
    fuente_mediana = pygame.font.Font(None, 42)
    fuente_pequena = pygame.font.Font(None, 24)

    # -----------------------------------------
    # 1. CREAR JUGADOR Y GRUPOS DE OBJETOS
    # -----------------------------------------

    nave = Nave()

    disparos = pygame.sprite.Group()

    meteoritos = pygame.sprite.Group()

    enemigos = pygame.sprite.Group()

    disparos_enemigos = pygame.sprite.Group()

    explosiones = pygame.sprite.Group()

    # -----------------------------------------
    # 2. CREAR FONDO ESPACIAL ANIMADO
    # -----------------------------------------

    estrellas = []

    for _ in range(100):

        x = random.randint(0, ANCHO - 1)
        y = random.randint(0, ALTO - 1)

        velocidad = random.randint(25, 90)

        radio = random.choice([1, 1, 2])

        estrellas.append([
            float(x),
            float(y),
            velocidad,
            radio
        ])

    # -----------------------------------------
    # 3. VARIABLES DE LA PARTIDA
    # -----------------------------------------

    vidas = VIDAS_INICIALES

    puntuacion = 0

    # Índice 0 representa el nivel 1.
    nivel_actual = 0

    # Objetivos destruidos en el nivel actual.
    eliminados_nivel = 0

    # Estados:
    # JUGANDO
    # ENTRE_NIVELES
    # VICTORIA
    # DERROTA
    estado = "JUGANDO"

    # Control de tiempo para generar objetos.
    ultimo_disparo = 0
    ultimo_meteorito = 0
    ultimo_enemigo = 0

    # Instante hasta el cual el jugador
    # no recibirá nuevos daños.
    invulnerable_hasta = 0

    # -----------------------------------------
    # 4. FUNCIONES AUXILIARES
    # -----------------------------------------

    def limpiar_objetos():
        """Elimina los objetos del nivel anterior."""

        disparos.empty()
        meteoritos.empty()
        enemigos.empty()
        disparos_enemigos.empty()
        explosiones.empty()

    def iniciar_nivel(numero):
        """Prepara el escenario de un nivel."""

        nonlocal nivel_actual
        nonlocal eliminados_nivel
        nonlocal estado
        nonlocal ultimo_disparo
        nonlocal ultimo_meteorito
        nonlocal ultimo_enemigo
        nonlocal invulnerable_hasta

        nivel_actual = numero

        eliminados_nivel = 0

        estado = "JUGANDO"

        # Eliminar los objetos anteriores.
        limpiar_objetos()

        # Volver a ubicar la nave en el centro.
        nave.reiniciar_posicion()

        ahora = pygame.time.get_ticks()

        # Permitir disparar inmediatamente.
        ultimo_disparo = ahora - INTERVALO_DISPARO

        # Reiniciar tiempos de generación.
        ultimo_meteorito = ahora
        ultimo_enemigo = ahora

        # Protección breve al empezar el nivel.
        invulnerable_hasta = ahora + 800

    def reiniciar_partida():
        """Reinicia toda la partida."""

        nonlocal vidas
        nonlocal puntuacion

        vidas = VIDAS_INICIALES

        puntuacion = 0

        iniciar_nivel(0)

    def dibujar_texto(texto, fuente_usada, color, x, y):
        """Dibuja un texto en una posición determinada."""

        imagen_texto = fuente_usada.render(
            texto,
            True,
            color
        )

        pantalla.blit(
            imagen_texto,
            (x, y)
        )

    def dibujar_centrado(texto, fuente_usada, color, y):
        """Dibuja un texto centrado horizontalmente."""

        imagen_texto = fuente_usada.render(
            texto,
            True,
            color
        )

        posicion_x = (
            ANCHO - imagen_texto.get_width()
        ) // 2

        pantalla.blit(
            imagen_texto,
            (posicion_x, y)
        )

    def dibujar_panel(titulo, color, mensaje):
        """Muestra un panel sobre el escenario."""

        # Superficie transparente para oscurecer el fondo.
        capa = pygame.Surface(
            (ANCHO, ALTO),
            pygame.SRCALPHA
        )

        capa.fill((0, 0, 18, 215))

        pantalla.blit(capa, (0, 0))

        # Marco decorativo del panel.
        cuadro = pygame.Rect(
            190,
            105,
            580,
            335
        )

        pygame.draw.rect(
            pantalla,
            (15, 30, 70),
            cuadro,
            border_radius=18
        )

        pygame.draw.rect(
            pantalla,
            CELESTE,
            cuadro,
            width=2,
            border_radius=18
        )

        # Título principal.
        dibujar_centrado(
            titulo,
            fuente_grande,
            color,
            145
        )

        # Mensaje.
        dibujar_centrado(
            mensaje,
            fuente_mediana,
            BLANCO,
            225
        )

        # Puntuación acumulada.
        dibujar_centrado(
            f"PUNTUACION: {puntuacion}",
            fuente,
            AMARILLO,
            300
        )

    # Iniciar el primer nivel.
    iniciar_nivel(0)

    # -----------------------------------------
    # 5. BUCLE PRINCIPAL DEL VIDEOJUEGO
    # -----------------------------------------

    ejecutando = True

    while ejecutando:

        # Tiempo transcurrido desde el último fotograma.
        # Se limita para evitar saltos excesivos.
        dt = min(
            reloj.tick(FPS) / 1000.0,
            0.05
        )

        tiempo_actual = pygame.time.get_ticks()

        # -------------------------------------
        # 6. PROCESAR EVENTOS DEL TECLADO
        # -------------------------------------

        for evento in pygame.event.get():

            if evento.type == pygame.QUIT:
                ejecutando = False

            if evento.type == pygame.KEYDOWN:

                # ESC: cerrar el videojuego.
                if evento.key == pygame.K_ESCAPE:
                    ejecutando = False

                # ESPACIO: iniciar el siguiente nivel.
                elif (
                    evento.key == pygame.K_SPACE
                    and estado == "ENTRE_NIVELES"
                ):
                    iniciar_nivel(nivel_actual + 1)

                # R: reiniciar después de ganar o perder.
                elif (
                    evento.key == pygame.K_r
                    and estado in ("VICTORIA", "DERROTA")
                ):
                    reiniciar_partida()

        if not ejecutando:
            break

        teclas = pygame.key.get_pressed()

        # -------------------------------------
        # 7. ACTUALIZAR MECÁNICAS DEL JUEGO
        # -------------------------------------

        if estado == "JUGANDO":

            # Obtener configuración del nivel actual.
            nivel = NIVELES[nivel_actual]

            # Movimiento del jugador.
            nave.update(teclas, dt)

            # ---------------------------------
            # 7.1 DISPAROS DEL JUGADOR
            # ---------------------------------

            if (
                teclas[pygame.K_SPACE]
                and tiempo_actual - ultimo_disparo
                >= INTERVALO_DISPARO
            ):

                disparo = Disparo(
                    nave.rect.centerx,
                    nave.rect.top
                )

                disparos.add(disparo)

                ultimo_disparo = tiempo_actual

            # ---------------------------------
            # 7.2 GENERACIÓN DE METEORITOS
            # ---------------------------------

            if (
                tiempo_actual - ultimo_meteorito
                >= nivel["intervalo_meteorito"]
            ):

                meteorito = Meteorito(
                    nivel["velocidad_meteorito"]
                )

                meteoritos.add(meteorito)

                ultimo_meteorito = tiempo_actual

            # ---------------------------------
            # 7.3 GENERACIÓN DE NAVES ENEMIGAS
            # ---------------------------------

            intervalo = nivel["intervalo_enemigo"]

            # Los niveles 1 y 2 tienen intervalo 0.
            if (
                intervalo > 0
                and tiempo_actual - ultimo_enemigo
                >= intervalo
            ):

                enemigo = Enemigo(
                    nivel["velocidad_enemigo"],
                    nivel["resistencia_enemigo"],
                    nivel["disparos_enemigos"]
                )

                enemigos.add(enemigo)

                ultimo_enemigo = tiempo_actual

            # ---------------------------------
            # 7.4 DISPAROS ENEMIGOS
            # ---------------------------------

            for enemigo in enemigos:

                if enemigo.listo_para_disparar(
                    tiempo_actual
                ):

                    disparo_enemigo = DisparoEnemigo(
                        enemigo.rect.centerx,
                        enemigo.rect.bottom
                    )

                    disparos_enemigos.add(
                        disparo_enemigo
                    )

            # ---------------------------------
            # 7.5 ACTUALIZAR POSICIONES
            # ---------------------------------

            disparos.update(dt)

            meteoritos.update(dt)

            enemigos.update(dt)

            disparos_enemigos.update(dt)

            # ---------------------------------
            # 8. DISPAROS CONTRA METEORITOS
            # ---------------------------------

            choques_meteoritos = pygame.sprite.groupcollide(
                meteoritos,
                disparos,
                True,
                True
            )

            for meteorito in choques_meteoritos:

                # Aumentar la puntuación.
                puntuacion += PUNTOS_METEORITO

                # Registrar objetivo destruido.
                eliminados_nivel += 1

                # Crear una explosión.
                explosiones.add(
                    Explosion(
                        meteorito.rect.center
                    )
                )

            # ---------------------------------
            # 9. DISPAROS CONTRA NAVES ENEMIGAS
            # ---------------------------------

            choques_enemigos = pygame.sprite.groupcollide(
                enemigos,
                disparos,
                False,
                True
            )

            for enemigo, proyectiles in (
                choques_enemigos.items()
            ):

                # Un enemigo puede recibir
                # varios proyectiles en un fotograma.
                for proyectil in proyectiles:

                    # Evitar procesarlo si ya fue eliminado.
                    if not enemigo.alive():
                        break

                    destruido = enemigo.recibir_impacto()

                    if destruido:

                        # Los enemigos resistentes
                        # ofrecen mayor puntuación.
                        if enemigo.resistencia_inicial > 1:

                            puntuacion += (
                                PUNTOS_ENEMIGO_RESISTENTE
                            )

                        else:

                            puntuacion += (
                                PUNTOS_ENEMIGO
                            )

                        eliminados_nivel += 1

                        # Explosión en su posición.
                        explosiones.add(
                            Explosion(
                                enemigo.rect.center
                            )
                        )

                        break

            # ---------------------------------
            # 10. COLISIONES CONTRA EL JUGADOR
            # ---------------------------------

            # Solo puede recibir daño si terminó
            # la protección del impacto anterior.
            if tiempo_actual >= invulnerable_hasta:

                impactos_meteoritos = (
                    pygame.sprite.spritecollide(
                        nave,
                        meteoritos,
                        True
                    )
                )

                impactos_enemigos = (
                    pygame.sprite.spritecollide(
                        nave,
                        enemigos,
                        True
                    )
                )

                impactos_proyectiles = (
                    pygame.sprite.spritecollide(
                        nave,
                        disparos_enemigos,
                        True
                    )
                )

                # Aunque haya varios impactos
                # simultáneos, pierde solo una vida.
                if (
                    impactos_meteoritos
                    or impactos_enemigos
                    or impactos_proyectiles
                ):

                    vidas -= 1

                    # Explosión sobre la nave.
                    explosiones.add(
                        Explosion(
                            nave.rect.center
                        )
                    )

                    # Iniciar protección.
                    invulnerable_hasta = (
                        tiempo_actual
                        + INVULNERABILIDAD_MS
                    )

            # ---------------------------------
            # 11. VERIFICAR VICTORIA O DERROTA
            # ---------------------------------

            # Si no quedan vidas, termina la partida.
            if vidas <= 0:

                estado = "DERROTA"

            # Comprobar si completó los objetivos.
            elif (
                eliminados_nivel
                >= nivel["objetivo"]
            ):

                # Sumar bonificación del nivel.
                puntuacion += BONO_NIVEL

                # Comprobar si finalizó el nivel 5.
                if nivel_actual == len(NIVELES) - 1:

                    # Bonificación por vidas restantes.
                    puntuacion += (
                        vidas * BONO_VIDA_FINAL
                    )

                    estado = "VICTORIA"

                else:

                    estado = "ENTRE_NIVELES"

        # Las explosiones continúan animándose.
        explosiones.update(dt)

        # -------------------------------------
        # 12. DIBUJAR EL FONDO ESPACIAL
        # -------------------------------------

        pantalla.fill(NEGRO_ESPACIO)

        # Desplazamiento vertical de estrellas.
        for estrella in estrellas:

            estrella[1] += estrella[2] * dt

            # Volver a colocar la estrella arriba.
            if estrella[1] >= ALTO:

                estrella[1] = 0.0

                estrella[0] = float(
                    random.randint(0, ANCHO - 1)
                )

            # Dibujar estrella.
            pygame.draw.circle(
                pantalla,
                BLANCO,
                (
                    round(estrella[0]),
                    round(estrella[1])
                ),
                estrella[3]
            )

        # -------------------------------------
        # 13. DIBUJAR OBJETOS DEL VIDEOJUEGO
        # -------------------------------------

        meteoritos.draw(pantalla)

        enemigos.draw(pantalla)

        disparos.draw(pantalla)

        disparos_enemigos.draw(pantalla)

        explosiones.draw(pantalla)

        # Durante la invulnerabilidad,
        # la nave parpadea cada 100 milisegundos.
        mostrar_nave = (
            tiempo_actual >= invulnerable_hasta
            or (tiempo_actual // 100) % 2 == 0
        )

        if mostrar_nave:

            pantalla.blit(
                nave.image,
                nave.rect
            )

        # -------------------------------------
        # 14. DIBUJAR INTERFAZ SUPERIOR
        # -------------------------------------

        # Fondo semitransparente del HUD.
        panel_hud = pygame.Surface(
            (ANCHO, 78),
            pygame.SRCALPHA
        )

        panel_hud.fill(
            (5, 14, 38, 210)
        )

        pantalla.blit(
            panel_hud,
            (0, 0)
        )

        # Mostrar vidas, nivel y puntos.
        dibujar_texto(
            f"VIDAS: {vidas}",
            fuente,
            ROJO,
            20,
            13
        )

        dibujar_centrado(
            f"NIVEL: {nivel_actual + 1}/5",
            fuente,
            CELESTE,
            13
        )

        texto_puntos = fuente.render(
            f"PUNTOS: {puntuacion}",
            True,
            AMARILLO
        )

        pantalla.blit(
            texto_puntos,
            (
                ANCHO - texto_puntos.get_width() - 20,
                13
            )
        )

        # Objetivos que faltan para avanzar.
        objetivo = NIVELES[nivel_actual]["objetivo"]

        progreso = (
            f"OBJETIVOS: "
            f"{min(eliminados_nivel, objetivo)}/{objetivo}"
        )

        dibujar_centrado(
            progreso,
            fuente_pequena,
            BLANCO,
            51
        )

        # -------------------------------------
        # 15. MOSTRAR PANTALLAS DE ESTADO
        # -------------------------------------

        if estado == "ENTRE_NIVELES":

            dibujar_panel(
                "NIVEL COMPLETADO",
                VERDE,
                f"Superaste el nivel {nivel_actual + 1}"
            )

            dibujar_centrado(
                "Presiona ESPACIO para continuar",
                fuente,
                BLANCO,
                365
            )

        elif estado == "DERROTA":

            dibujar_panel(
                "GAME OVER",
                ROJO,
                f"Nivel alcanzado: {nivel_actual + 1}/5"
            )

            dibujar_centrado(
                "Presiona R para reiniciar",
                fuente,
                BLANCO,
                365
            )

        elif estado == "VICTORIA":

            dibujar_panel(
                "VICTORIA",
                AMARILLO,
                "Completaste los cinco niveles"
            )

            dibujar_centrado(
                "Presiona R para volver a jugar",
                fuente,
                BLANCO,
                365
            )

        else:

            # Mostrar controles durante el juego.
            dibujar_centrado(
                "A/D: MOVER  |  ESPACIO: DISPARAR  |  ESC: SALIR",
                fuente_pequena,
                BLANCO,
                ALTO - 24
            )

        # Actualizar el contenido de la ventana.
        pygame.display.flip()

        # Permitir la futura compatibilidad
        # con la ejecución mediante Pygbag.
        await asyncio.sleep(0)

    # Cerrar todos los módulos de Pygame.
    pygame.quit()


# Punto de entrada del programa.
if __name__ == "__main__":
    asyncio.run(main())
