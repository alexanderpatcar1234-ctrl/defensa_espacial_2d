# red_lan.py
# Comunicación en tiempo real por red local (LAN) para Defensa Espacial 2D (Host / Cliente).

import asyncio
import json
import socket

PUERTO_LAN = 5555


def obtener_ip_local():
    """Obtiene la IPv4 local de esta PC en la red del laboratorio."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            ip = "127.0.0.1"
    finally:
        s.close()
    return ip


class ServidorLAN:
    """Ejecutado por la PC 1 (Host). Recibe inputs del J2 y envía el estado del juego."""

    def __init__(self, puerto=PUERTO_LAN):
        self.puerto = puerto
        self.server = None
        self.reader = None
        self.writer = None
        self.conectado = False
        self.error = ""
        self.ultimo_input_j2 = {
            "nombre": "JUGADOR 2",
            "modelo_idx": 1,
            "izq": False,
            "der": False,
            "arr": False,
            "aba": False,
            "disparo": False,
            "laser": False,
            "misil": False,
        }
        self._eventos_pendientes = []

    async def iniciar(self):
        self.error = ""
        try:
            self.server = await asyncio.start_server(self._manejar_cliente, "0.0.0.0", self.puerto)
            return True
        except OSError as exc:
            self.error = f"Puerto ocupado o bloqueado: {exc}"
            return False

    async def _manejar_cliente(self, reader, writer):
        if self.writer is not None:
            try:
                writer.close()
                await writer.wait_closed()
            except OSError:
                pass
            return

        self.reader = reader
        self.writer = writer
        self.conectado = True
        try:
            while self.conectado:
                linea = await reader.readline()
                if not linea:
                    break
                try:
                    datos = json.loads(linea.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue

                if datos.get("tipo") == "input":
                    if datos.get("laser"):
                        self._eventos_pendientes.append("laser")
                    if datos.get("misil"):
                        self._eventos_pendientes.append("misil")
                    self.ultimo_input_j2.update(datos)
        except OSError:
            pass
        finally:
            self.conectado = False
            self.reader = None
            self.writer = None

    def consumir_acciones_j2(self):
        """Devuelve un snapshot de controles actuales y eventos puntuales (láser/misil)."""
        estado = dict(self.ultimo_input_j2)
        estado["laser_evento"] = "laser" in self._eventos_pendientes
        estado["misil_evento"] = "misil" in self._eventos_pendientes
        self._eventos_pendientes.clear()
        return estado

    def enviar_estado(self, estado_dict):
        if not self.conectado or self.writer is None:
            return
        try:
            payload = (json.dumps(estado_dict, separators=(",", ":")) + "\n").encode("utf-8")
            self.writer.write(payload)
        except OSError:
            self.conectado = False

    async def cerrar(self):
        self.conectado = False
        if self.writer is not None:
            try:
                self.writer.close()
                await self.writer.wait_closed()
            except OSError:
                pass
            self.writer = None
        if self.server is not None:
            self.server.close()
            try:
                await self.server.wait_closed()
            except OSError:
                pass
            self.server = None


class ClienteLAN:
    """Ejecutado por la PC 2 (Cliente). Envía sus controles y recibe el estado visual."""

    def __init__(self, ip_host, puerto=PUERTO_LAN):
        self.ip_host = ip_host.strip()
        self.puerto = puerto
        self.reader = None
        self.writer = None
        self.conectado = False
        self.error = ""
        self.ultimo_estado = None
        self._tarea_lectura = None

    async def conectar(self):
        self.error = ""
        try:
            self.reader, self.writer = await asyncio.wait_for(
                asyncio.open_connection(self.ip_host, self.puerto),
                timeout=4.0,
            )
            self.conectado = True
            self._tarea_lectura = asyncio.create_task(self._bucle_lectura())
            return True
        except (OSError, asyncio.TimeoutError) as exc:
            self.error = f"No se pudo conectar: {exc}"
            self.conectado = False
            return False

    async def _bucle_lectura(self):
        try:
            while self.conectado and self.reader is not None:
                linea = await self.reader.readline()
                if not linea:
                    break
                try:
                    datos = json.loads(linea.decode("utf-8"))
                    if datos.get("tipo") == "estado":
                        self.ultimo_estado = datos
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
        except OSError:
            pass
        finally:
            self.conectado = False

    def enviar_input(self, input_dict):
        if not self.conectado or self.writer is None:
            return
        try:
            datos = {"tipo": "input", **input_dict}
            payload = (json.dumps(datos, separators=(",", ":")) + "\n").encode("utf-8")
            self.writer.write(payload)
        except OSError:
            self.conectado = False

    async def cerrar(self):
        self.conectado = False
        if self._tarea_lectura is not None:
            self._tarea_lectura.cancel()
            self._tarea_lectura = None
        if self.writer is not None:
            try:
                self.writer.close()
                await self.writer.wait_closed()
            except OSError:
                pass
            self.writer = None