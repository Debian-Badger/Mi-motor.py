"""
motor.py — Motor de Aventura de Texto v7.1
==========================================
Motor genérico 100% reutilizable. Sin referencias a ningún juego específico.
Todo el contenido (título, escenas, personajes, ítems, hechizos) vive en JSON.

CAMBIOS v7.1 respecto a v7.0 (correcciones de bugs):
  ── Correcciones de lógica ────────────────────────────────────────────────────
  - recibir_daño: se usaba 'cantidad' en vez de 'real' al restar HP, haciendo
    que el daño real devuelto y el HP descontado fueran inconsistentes.
  - _tomar_item: la lógica de items_escena estaba invertida; añadía el ítem
    a los "removidos" al tomarlo (correcto), pero _dejar_item lo borraba de
    removidos al soltarlo (correcto en intención pero sin quitar del inv.
    antes). Ahora ambas operaciones son simétricas y coherentes.
  - _cmd_mover: al escribir "norte", "n", "s", etc. el verbo nunca llegaba
    a _mover porque args estaba vacío y el verbo no se propagaba. Corregido
    pasando _verbo al handler mediante _procesar_comando.
  - _construir_tabla_comandos: el primer bloque _reg de movimiento era código
    muerto (sobreescrito inmediatamente por el bucle for). Eliminado.
  - _init_personaje / _mirar_personaje / _combate / _turno_enemigo: accesos
    a p["hp_max"] sin .get() causaban KeyError si el personaje solo definía
    "hp". Todos sustituidos por p.get("hp_max", p.get("hp", 1)).
  - _mostrar_quests: acceso a p_data["quest"] sin .get() podía causar
    KeyError. Sustituido por p_data.get("quest", {}).

CAMBIOS v7.0 respecto a v6.0:
  ── Sistema de audio nuevo ───────────────────────────────────────────────────
  - AudioManager: gestiona música de fondo y efectos de sonido de forma
    completamente opcional. Si pygame no está instalado, el motor funciona
    igual en silencio total (degradación elegante).
  - Música por escena: campo "musica" en cada escena del JSON. Se hace
    fade-in/fade-out automático al cambiar de escena. Si la escena no
    define música, la actual sigue sonando (no se corta).
  - Efectos de sonido por evento: campo "sonido" en items, personajes,
    hechizos, finales, y en config para eventos globales (muerte, nivel up,
    terror, victoria, compra, guardar).
  - Formatos soportados en Debian/LMMS: OGG (recomendado), WAV, MP3, FLAC.
    LMMS exporta OGG directamente con File → Export.
  - on_sonido: callback opcional igual que on_imagen, para GUIs que gestionen
    su propio audio (Kivy, web).
  - Volumen configurable: musica_volumen (0.0–1.0) y efectos_volumen (0.0–1.0)
    en config.json.
  - Comando "audio" en juego: "audio musica 0.5", "audio efectos 0.8",
    "audio off", "audio on".
  ── Mejoras de arquitectura propuestas en v6.0 ───────────────────────────────
  - Slots de equipo configurables: en lugar de arma+accesorio fijos, el
    jugador puede tener cualquier conjunto de slots definido en config.json.
    ("slots_equipo": ["arma", "armadura", "accesorio", "anillo"])
    Por defecto se mantiene ["arma", "accesorio"] para compatibilidad total.
  - Condiciones declarativas en conexiones: campo "requiere_flags" dentro de
    "conexiones_bloqueadas" ya existía; ahora también funciona directamente
    en el dict de conexiones como valor objeto:
      "norte": {"destino": "sala", "requiere_flags": {"llave": true}}
    Formato antiguo de string sigue funcionando.
  - Handlers built-in en tabla de despacho: _procesar_comando usa un dict
    de handlers en lugar de if/elif lineal, más fácil de extender.
  ── Correcciones menores ──────────────────────────────────────────────────────
  - _imprimir_lento respeta velocidad_texto=0 correctamente en terminal.
  - _limpiar solo llama os.system si stdout es un tty (evita basura en tests).
  - Validador avisa si "musica" o "sonido" en JSON apuntan a archivos
    que no existen en disco.

ARQUITECTURA:
  Motor(entrada, salida, on_imagen, on_sonido)
    Motor.datos         → {escenas, personajes, hechizos, items, config}
    Motor.estado        → EstadoJuego (dataclass)
    Motor.audio         → AudioManager (None si pygame no disponible)
    EstadoJuego.jugador → Jugador (dataclass)

  Señales de control (excepciones internas):
    _SenalMuerte      → jugador muerto, ofrece cargar
    _SenalFinal(id)   → final detectado, muestra cierre narrativo
    _SenalMenu        → volver al menú principal

EFECTOS DATA-DRIVEN (campo "tipo" en JSON):
  Ítems:    curar | mana | curar_total | aprender_hechizo |
            activar_flag | abrir_contenedor
  Hechizos: ataque | curacion | buff | defensa | debuff |
            intercambio_hp_mana | drenar

CONFIGURACIÓN (config.json — todos opcionales):
  titulo              : str   — Título que se muestra en el menú
  subtitulo           : str   — Subtítulo o tagline
  icono_titulo        : str   — Emoji/icono del encabezado (default: "🎮")
  escena_inicial      : str   — ID de la escena de inicio (default: "entrada")
  peso_max_inventario : float — Peso máximo en kg (default: 30.0)
  turnos_por_ciclo    : int   — Turnos hasta cambio día/noche (default: 20, 0=off)
  autosave_cada       : int   — Turnos entre autosaves (default: 15, 0=off)
  velocidad_texto     : float — Segundos por carácter en terminal (default: 0.022)
  saves_dir           : str   — Carpeta de guardados (default: "saves")
  prob_huir_base      : float — Probabilidad base de huir (default: 0.4)
  llave_universal_id  : str   — ID del ítem que abre todo (default: null)
  hechizos_iniciales  : list  — IDs de hechizos con que arranca el jugador
  stats_iniciales     : dict  — Override de stats del jugador al crear partida nueva
  separador_char      : str   — Carácter del separador visual (default: "═")
  separador_largo     : int   — Longitud del separador (default: 55)
  slots_equipo        : list  — Slots de equipo disponibles (default: ["arma","accesorio"])
  musica_volumen      : float — Volumen de música 0.0–1.0 (default: 0.7)
  efectos_volumen     : float — Volumen de efectos 0.0–1.0 (default: 0.9)
  sonidos             : dict  — Rutas a efectos globales:
    {
      "muerte":     "audio/muerte.ogg",
      "nivel_up":   "audio/nivel_up.ogg",
      "terror":     "audio/terror.ogg",
      "victoria":   "audio/victoria.ogg",
      "compra":     "audio/compra.ogg",
      "guardar":    "audio/guardar.ogg",
      "menu":       "audio/menu.ogg"
    }
  evento_terror       : dict  — Configura el evento de terror al alcanzar miedo=100
    {
      "buff_resistencia":       "id_buff_o_null",
      "mensaje_resistencia":    "Texto cuando resiste",
      "mensaje_terror":         "Texto del evento",
      "perdida_mana_pct":       0.35,
      "perdida_hp_pct":         0.10,
      "miedo_tras_terror":      50,
      "miedo_tras_resistencia": 30
    }

USO DE AUDIO EN JSONs:
  escenas.json:
    "musica": "audio/mazmorra.ogg"          ← música que suena al entrar

  items.json:
    "sonido_tomar": "audio/item_tomar.ogg"  ← al recoger el ítem
    "sonido_usar":  "audio/pocion.ogg"      ← al usar el ítem

  personajes.json:
    "sonido_combate": "audio/batalla.ogg"   ← al iniciar combate
    "sonido_muerte":  "audio/enemigo_muere.ogg"

  hechizos.json:
    "sonido": "audio/hechizo_fuego.ogg"     ← al lanzar el hechizo

  finales en escenas.json:
    "sonido": "audio/final_bueno.ogg"       ← al llegar al final

FORMATOS LMMS → DEBIAN:
  En LMMS: File → Export → selecciona OGG Vorbis (.ogg)
  OGG es el formato más compatible con pygame en Linux.
  WAV también funciona (sin compresión, archivos más grandes).
  MP3 requiere que pygame esté compilado con soporte MP3 (no siempre).
  Recomendación: usar OGG para música y WAV para efectos cortos.
"""

from __future__ import annotations

import glob
import json
import logging
import os
import random
import sys
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Callable

# ─── LOGGING ──────────────────────────────────────────────────────────────────
log = logging.getLogger("motor")

# ─── CONSTANTES ───────────────────────────────────────────────────────────────
PESO_INTRANSPORTABLE = 99   # ítems con peso >= este valor no pueden tomarse

# ─── AUDIO MANAGER ────────────────────────────────────────────────────────────

class AudioManager:
    """
    Gestiona música de fondo y efectos de sonido usando pygame.mixer.
    Si pygame no está disponible o falla al iniciar, todos los métodos
    son no-ops silenciosos (degradación elegante).

    Formatos soportados en Debian con pygame:
      Música:  OGG (recomendado), MP3, WAV, FLAC
      Efectos: OGG, WAV (los más fiables)

    Uso desde LMMS:
      File → Export → OGG Vorbis para música y efectos.
    """

    def __init__(self, musica_vol: float = 0.7, efectos_vol: float = 0.9,
                 base_dir: str = "."):
        self._ok = False
        self._musica_actual: str | None = None
        self._musica_vol = max(0.0, min(1.0, musica_vol))
        self._efectos_vol = max(0.0, min(1.0, efectos_vol))
        self._base_dir = base_dir
        self._cache_efectos: dict[str, Any] = {}
        self._activo = True

        try:
            import pygame
            pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.init()
            self._pygame = pygame
            self._ok = True
            log.debug("AudioManager: pygame.mixer iniciado correctamente.")
        except Exception as e:
            log.warning(f"AudioManager: pygame no disponible ({e}). Audio desactivado.")

    @property
    def disponible(self) -> bool:
        return self._ok

    def _ruta(self, path: str) -> str:
        """Resuelve rutas relativas al base_dir del juego."""
        if os.path.isabs(path):
            return path
        return os.path.join(self._base_dir, path)

    # ── Música de fondo ───────────────────────────────────────────────────────

    def reproducir_musica(self, ruta: str | None, fade_ms: int = 1500):
        """
        Reproduce música en loop con fade-in. Si es la misma que ya suena,
        no la reinicia. Si ruta es None, detiene la música actual.
        """
        if not self._ok or not self._activo:
            return
        if ruta is None:
            self.detener_musica(fade_ms)
            return
        ruta_abs = self._ruta(ruta)
        if self._musica_actual == ruta_abs:
            return  # ya suena esta pista
        if not os.path.exists(ruta_abs):
            log.warning(f"AudioManager: música no encontrada: {ruta_abs}")
            return
        try:
            mixer = self._pygame.mixer
            if mixer.music.get_busy():
                mixer.music.fadeout(fade_ms // 2)
                self._pygame.time.wait(fade_ms // 2)
            mixer.music.load(ruta_abs)
            mixer.music.set_volume(self._musica_vol)
            mixer.music.play(-1, fade_ms=fade_ms)  # -1 = loop infinito
            self._musica_actual = ruta_abs
        except Exception as e:
            log.warning(f"AudioManager: error reproduciendo música '{ruta}': {e}")

    def detener_musica(self, fade_ms: int = 1500):
        """Detiene la música con fade-out."""
        if not self._ok:
            return
        try:
            if self._pygame.mixer.music.get_busy():
                self._pygame.mixer.music.fadeout(fade_ms)
            self._musica_actual = None
        except Exception as e:
            log.warning(f"AudioManager: error deteniendo música: {e}")

    def pausar_musica(self):
        if not self._ok:
            return
        try:
            self._pygame.mixer.music.pause()
        except Exception:
            pass

    def reanudar_musica(self):
        if not self._ok:
            return
        try:
            self._pygame.mixer.music.unpause()
        except Exception:
            pass

    # ── Efectos de sonido ─────────────────────────────────────────────────────

    def reproducir_efecto(self, ruta: str | None):
        """
        Reproduce un efecto de sonido una vez. Los efectos se cachean en memoria
        para evitar recargas. No interrumpe la música de fondo.
        """
        if not self._ok or not self._activo or not ruta:
            return
        ruta_abs = self._ruta(ruta)
        if not os.path.exists(ruta_abs):
            log.warning(f"AudioManager: efecto no encontrado: {ruta_abs}")
            return
        try:
            if ruta_abs not in self._cache_efectos:
                sonido = self._pygame.mixer.Sound(ruta_abs)
                sonido.set_volume(self._efectos_vol)
                self._cache_efectos[ruta_abs] = sonido
            self._cache_efectos[ruta_abs].play()
        except Exception as e:
            log.warning(f"AudioManager: error reproduciendo efecto '{ruta}': {e}")

    # ── Volumen ───────────────────────────────────────────────────────────────

    def set_volumen_musica(self, vol: float):
        self._musica_vol = max(0.0, min(1.0, vol))
        if self._ok:
            try:
                self._pygame.mixer.music.set_volume(self._musica_vol)
            except Exception:
                pass

    def set_volumen_efectos(self, vol: float):
        self._efectos_vol = max(0.0, min(1.0, vol))
        for sonido in self._cache_efectos.values():
            try:
                sonido.set_volume(self._efectos_vol)
            except Exception:
                pass

    def activar(self):
        self._activo = True
        self.reanudar_musica()

    def desactivar(self):
        self._activo = False
        self.pausar_musica()

    def cerrar(self):
        if self._ok:
            try:
                self._pygame.mixer.quit()
            except Exception:
                pass


class _AudioNulo:
    """Implementación vacía usada cuando pygame no está disponible."""
    disponible = False

    def reproducir_musica(self, *a, **kw): pass
    def detener_musica(self, *a, **kw): pass
    def pausar_musica(self): pass
    def reanudar_musica(self): pass
    def reproducir_efecto(self, *a, **kw): pass
    def set_volumen_musica(self, vol): pass
    def set_volumen_efectos(self, vol): pass
    def activar(self): pass
    def desactivar(self): pass
    def cerrar(self): pass


# ─── SEÑALES DE CONTROL ───────────────────────────────────────────────────────
class _SenalMuerte(Exception):
    """El jugador murió. El bucle principal la captura."""

class _SenalFinal(Exception):
    """Se alcanzó un final narrativo."""
    def __init__(self, final_id: str):
        self.final_id = final_id

class _SenalMenu(Exception):
    """Volver al menú principal sin recursión."""


# ─── DATACLASSES DE ESTADO ────────────────────────────────────────────────────
@dataclass
class Equipo:
    """
    Equipo del jugador con slots configurables.
    Por defecto: arma + accesorio (compatible con v6).
    Con slots_equipo en config: cualquier combinación.
    """
    slots: dict[str, str | None] = field(default_factory=lambda: {"arma": None, "accesorio": None})

    # Propiedades de compatibilidad con código que acceda a .arma/.accesorio
    @property
    def arma(self) -> str | None:
        return self.slots.get("arma")

    @arma.setter
    def arma(self, val: str | None):
        self.slots["arma"] = val

    @property
    def accesorio(self) -> str | None:
        return self.slots.get("accesorio")

    @accesorio.setter
    def accesorio(self, val: str | None):
        self.slots["accesorio"] = val

    def get(self, slot: str) -> str | None:
        return self.slots.get(slot)

    def set(self, slot: str, item_id: str | None):
        self.slots[slot] = item_id

    def equipados(self) -> list[str]:
        """Devuelve lista de IDs de ítems actualmente equipados."""
        return [v for v in self.slots.values() if v is not None]

    def slot_de(self, item_id: str) -> str | None:
        """Devuelve el nombre del slot donde está equipado item_id, o None."""
        for slot, v in self.slots.items():
            if v == item_id:
                return slot
        return None

    def asdict(self) -> dict:
        return {"slots": dict(self.slots)}

    @staticmethod
    def desde_dict(d: dict, slots_config: list[str] | None = None) -> "Equipo":
        # Soporte para formato v6 (arma/accesorio directos) y v7 (slots dict)
        if "slots" in d:
            slots = dict(d["slots"])
        else:
            # Migración desde formato v6
            slots = {"arma": d.get("arma"), "accesorio": d.get("accesorio")}
        # Asegura que todos los slots configurados existen
        if slots_config:
            for s in slots_config:
                slots.setdefault(s, None)
        return Equipo(slots=slots)


@dataclass
class Buff:
    nombre: str
    id: str
    turnos: int
    efecto: dict = field(default_factory=dict)

    def asdict(self) -> dict:
        return {"nombre": self.nombre, "id": self.id,
                "turnos": self.turnos, "efecto": self.efecto}

    @staticmethod
    def desde_dict(d: dict) -> "Buff":
        return Buff(nombre=d["nombre"], id=d["id"],
                    turnos=d["turnos"], efecto=d.get("efecto", {}))


@dataclass
class Jugador:
    nombre: str = "Aventurero"
    hp: int = 80
    hp_max: int = 80
    hp_max_base: int = 80       # nunca modificado por equipo — piso al desequipar
    mana: int = 60
    mana_max: int = 60
    mana_max_base: int = 60     # nunca modificado por equipo — piso al desequipar
    ataque_base: int = 10
    ataque: int = 10
    defensa: int = 3
    nivel: int = 1
    exp: int = 0
    exp_para_subir: int = 100
    inventario: list[str] = field(default_factory=list)
    hechizos: list[str] = field(default_factory=list)
    equipo: Equipo = field(default_factory=Equipo)
    buffs: list[Buff] = field(default_factory=list)
    miedo: int = 0
    oro: int = 10

    # ── Helpers de stat centralizados ─────────────────────────────────────────

    def recibir_daño(self, cantidad: int) -> int:
        """Resta daño y devuelve el daño real aplicado. HP mínimo: 0."""
        real = min(cantidad, self.hp)
        self.hp = max(0, self.hp - real)
        return real

    def ganar_hp(self, cantidad: int) -> int:
        """Suma HP sin pasar de hp_max. Devuelve cuánto se recuperó."""
        antes = self.hp
        self.hp = min(self.hp + cantidad, self.hp_max)
        return self.hp - antes

    def ganar_mana(self, cantidad: int) -> int:
        """Suma maná sin pasar de mana_max. Devuelve cuánto se recuperó."""
        antes = self.mana
        self.mana = min(self.mana + cantidad, self.mana_max)
        return self.mana - antes

    def asdict(self) -> dict:
        d = asdict(self)
        d["equipo"] = self.equipo.asdict()
        d["buffs"]  = [b.asdict() for b in self.buffs]
        return d

    @staticmethod
    def desde_dict(d: dict, slots_config: list[str] | None = None) -> "Jugador":
        hp_max      = d.get("hp_max", 80)
        mana_max    = d.get("mana_max", 60)
        ataque_base = d.get("ataque_base", d.get("ataque", 10))
        return Jugador(
            nombre        = d.get("nombre", "Aventurero"),
            hp            = d.get("hp", hp_max),
            hp_max        = hp_max,
            hp_max_base   = d.get("hp_max_base", hp_max),
            mana          = d.get("mana", mana_max),
            mana_max      = mana_max,
            mana_max_base = d.get("mana_max_base", mana_max),
            ataque_base   = ataque_base,
            ataque        = d.get("ataque", ataque_base),
            defensa       = d.get("defensa", 3),
            nivel         = d.get("nivel", 1),
            exp           = d.get("exp", 0),
            exp_para_subir= d.get("exp_para_subir", 100),
            inventario    = d.get("inventario", []),
            hechizos      = d.get("hechizos", []),
            equipo        = Equipo.desde_dict(d.get("equipo", {}), slots_config),
            buffs         = [Buff.desde_dict(b) for b in d.get("buffs", [])],
            miedo         = d.get("miedo", 0),
            oro           = d.get("oro", 10),
        )


@dataclass
class Quests:
    activas: list[dict] = field(default_factory=list)
    completadas: list[str] = field(default_factory=list)

    def asdict(self) -> dict:
        return {"activas": self.activas, "completadas": self.completadas}

    @staticmethod
    def desde_dict(d: dict) -> "Quests":
        activas_raw = d.get("activas", [])
        activas = [
            q if isinstance(q, dict) else {"id": q, "paso": 0}
            for q in activas_raw
        ]
        return Quests(activas=activas, completadas=d.get("completadas", []))


@dataclass
class EstadoJuego:
    VERSION: int = 7
    jugador: Jugador = field(default_factory=Jugador)
    escena: str = "entrada"
    visitadas: list[str] = field(default_factory=list)
    quests: Quests = field(default_factory=Quests)
    personajes_estado: dict[str, dict] = field(default_factory=dict)
    items_escena: dict[str, list[str]] = field(default_factory=dict)
    flags: dict[str, Any] = field(default_factory=dict)
    turno: int = 0
    ciclo: str = "dia"

    def asdict(self) -> dict:
        return {
            "VERSION":           self.VERSION,
            "jugador":           self.jugador.asdict(),
            "escena":            self.escena,
            "visitadas":         list(self.visitadas),
            "quests":            self.quests.asdict(),
            "personajes_estado": self.personajes_estado,
            "items_escena":      self.items_escena,
            "flags":             self.flags,
            "turno":             self.turno,
            "ciclo":             self.ciclo,
        }

    @staticmethod
    def desde_dict(d: dict, slots_config: list[str] | None = None) -> "EstadoJuego":
        d = _migrar_estado(d)
        return EstadoJuego(
            VERSION           = d.get("VERSION", 7),
            jugador           = Jugador.desde_dict(d.get("jugador", {}), slots_config),
            escena            = d.get("escena", "entrada"),
            visitadas         = d.get("visitadas", []),
            quests            = Quests.desde_dict(d.get("quests", {})),
            personajes_estado = d.get("personajes_estado", {}),
            items_escena      = d.get("items_escena", {}),
            flags             = d.get("flags", {}),
            turno             = d.get("turno", 0),
            ciclo             = d.get("ciclo", "dia"),
        )


def _migrar_estado(d: dict) -> dict:
    """
    Migración centralizada de saves antiguos.
    Cada bloque eleva el estado a la siguiente versión.
    """
    version = d.get("VERSION", 1)

    if version < 2:
        d.setdefault("flags", {})
        d.setdefault("ciclo", "dia")
        d.setdefault("turno", 0)
        j = d.setdefault("jugador", {})
        j.setdefault("miedo", 0)
        j.setdefault("buffs", [])
        version = 2

    if version < 3:
        j = d.get("jugador", {})
        if not isinstance(j.get("equipo"), dict):
            j["equipo"] = {"arma": None, "accesorio": None}
        version = 3

    if version < 4:
        j = d.get("jugador", {})
        j.setdefault("ataque_base", j.get("ataque", 10))
        version = 4

    if version < 5:
        version = 5

    if version < 6:
        j = d.get("jugador", {})
        j.setdefault("hp_max_base",   j.get("hp_max", 80))
        j.setdefault("mana_max_base", j.get("mana_max", 60))
        quests = d.get("quests", {})
        activas = quests.get("activas", [])
        quests["activas"] = [
            q if isinstance(q, dict) else {"id": q, "paso": 0}
            for q in activas
        ]
        version = 6

    if version < 7:
        # v6→v7: migrar equipo de {arma, accesorio} a {slots: {...}}
        j = d.get("jugador", {})
        eq = j.get("equipo", {})
        if "slots" not in eq:
            j["equipo"] = {"slots": {"arma": eq.get("arma"), "accesorio": eq.get("accesorio")}}
        version = 7

    d["VERSION"] = version
    return d


# ─── CLASE MOTOR ──────────────────────────────────────────────────────────────
class Motor:
    """
    Motor genérico de aventura de texto v7.0.

    Uso básico (terminal):
        Motor().ejecutar()

    Uso con I/O personalizada (Android, web, tests):
        Motor(
            entrada=mi_funcion_entrada,
            salida=mi_funcion_salida,
            on_imagen=mi_callback_imagen,
            on_sonido=mi_callback_sonido,   ← NUEVO en v7
        ).ejecutar()

    Uso con directorio de juego específico:
        Motor(base_dir="mi_juego/").ejecutar()

    Agregar comandos propios:
        m = Motor()
        m.registrar_comando(["bailar", "dance"], mi_handler)
        m.ejecutar()
        # Handler: fn(estado: EstadoJuego, args: str) -> bool
        # Retorna True para salir del bucle de juego.
    """

    CONFIG_DEFAULTS: dict = {
        # Identidad del juego
        "titulo":               "Aventura de Texto",
        "subtitulo":            "",
        "icono_titulo":         "🎮",
        # Jugabilidad
        "escena_inicial":       "entrada",
        "peso_max_inventario":  30.0,
        "turnos_por_ciclo":     20,
        "autosave_cada":        15,
        "velocidad_texto":      0.022,
        "saves_dir":            "saves",
        "prob_huir_base":       0.4,
        "hechizos_iniciales":   [],
        "stats_iniciales":      {},
        # Equipo
        "slots_equipo":         ["arma", "accesorio"],
        # Ítem especial
        "llave_universal_id":   None,
        # Presentación
        "separador_char":       "═",
        "separador_largo":      55,
        # Audio
        "musica_volumen":       0.7,
        "efectos_volumen":      0.9,
        "sonidos":              {},
        # Evento de terror
        "evento_terror": {
            "buff_resistencia":       None,
            "mensaje_resistencia":    "Resistes el terror con esfuerzo.",
            "mensaje_terror":         "Tu mente se quiebra ante el horror.",
            "perdida_mana_pct":       0.35,
            "perdida_hp_pct":         0.10,
            "miedo_tras_terror":      50,
            "miedo_tras_resistencia": 30,
        },
    }

    def __init__(
        self,
        entrada:   Callable[[], str]      = input,
        salida:    Callable[[str], None]  = print,
        on_imagen: Callable[[str], None]  | None = None,
        on_sonido: Callable[[str], None]  | None = None,
        base_dir:  str | None             = None,
    ):
        """
        entrada    : función que devuelve texto del usuario (reemplaza input())
        salida     : función que muestra texto al usuario (reemplaza print())
        on_imagen  : callback llamado con la ruta de imagen al entrar a una escena
        on_sonido  : callback para GUIs que gestionan su propio audio.
                     Si se provee, AudioManager interno queda desactivado.
        base_dir   : directorio donde buscar los JSON (default: carpeta de motor.py)
        """
        self._entrada   = entrada
        self._salida    = salida
        self._on_imagen = on_imagen
        self._on_sonido = on_sonido
        self.base_dir   = base_dir or os.path.dirname(os.path.abspath(__file__))
        self.config     = self._cargar_config()
        self.saves_dir  = os.path.join(self.base_dir, self.config["saves_dir"])

        self.escenas, self.personajes, self.hechizos, self.items = (
            self._cargar_datos()
        )
        self._validar_datos()

        # Audio: si on_sonido externo fue dado, no usamos AudioManager interno
        if on_sonido is not None:
            self.audio: AudioManager | _AudioNulo = _AudioNulo()
        else:
            self.audio = AudioManager(
                musica_vol  = self.config["musica_volumen"],
                efectos_vol = self.config["efectos_volumen"],
                base_dir    = self.base_dir,
            )

        # Tabla de comandos custom registrables por el desarrollador del juego
        self._comandos_extra: list[tuple[list[str], Callable]] = []

        # Tabla de despacho de comandos built-in (más extensible que if/elif)
        self._tabla_comandos = self._construir_tabla_comandos()

    # ══════════════════════════════════════════════════════════════════════════
    # API PÚBLICA
    # ══════════════════════════════════════════════════════════════════════════

    def ejecutar(self):
        """Punto de entrada principal. Nunca usa recursión."""
        try:
            while True:
                try:
                    self._menu_principal()
                    break
                except _SenalMenu:
                    continue
        finally:
            self.audio.cerrar()

    def registrar_comando(self, verbos: list[str], handler: Callable):
        """
        Registra un comando personalizado.

        Ejemplo:
            def cmd_bailar(estado, args):
                print("  💃 ¡El aventurero baila!")
                return False   # False = seguir jugando, True = salir
            motor.registrar_comando(["bailar", "dance"], cmd_bailar)
        """
        self._comandos_extra.append((verbos, handler))

    # ══════════════════════════════════════════════════════════════════════════
    # I/O DESACOPLADA
    # ══════════════════════════════════════════════════════════════════════════

    def _imprimir(self, texto: str = ""):
        self._salida(texto)

    def _preguntar(self, prompt: str = "  > ") -> str:
        try:
            return self._entrada(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            return ""

    def _imprimir_lento(self, texto: str, delay: float | None = None):
        """
        En terminal nativa: imprime carácter a carácter con delay.
        En I/O personalizada (GUI/Android): envía el texto completo de una vez.
        """
        d = delay if delay is not None else self.config["velocidad_texto"]
        if d == 0 or self._salida is not print:
            self._salida(texto)
            return
        for char in texto:
            print(char, end="", flush=True)
            time.sleep(d)
        print()

    def _separador(self, char: str | None = None, largo: int | None = None):
        c = char or self.config["separador_char"]
        l = largo or self.config["separador_largo"]
        self._salida(c * l)

    def _encabezado(self, titulo: str):
        self._separador()
        icono = self.config["icono_titulo"]
        self._salida(f"  {icono}  {titulo}")
        self._separador()

    def _limpiar(self):
        if self._salida is print and sys.stdout.isatty():
            os.system("cls" if os.name == "nt" else "clear")

    def _pausa(self, msg: str = "  [Pulsa Enter para continuar...]"):
        self._preguntar(msg)

    # ── Señal de audio / imagen ────────────────────────────────────────────────

    def _emitir_imagen(self, ruta: str):
        if self._on_imagen:
            self._on_imagen(ruta)

    def _emitir_sonido(self, ruta: str | None):
        """Reproduce un efecto de sonido. Usa on_sonido externo si está definido."""
        if not ruta:
            return
        if self._on_sonido:
            self._on_sonido(ruta)
        else:
            self.audio.reproducir_efecto(ruta)

    def _sonido_config(self, clave: str):
        """Reproduce un efecto de sonido definido en config.sonidos."""
        ruta = self.config.get("sonidos", {}).get(clave)
        self._emitir_sonido(ruta)

    # ══════════════════════════════════════════════════════════════════════════
    # CARGA DE DATOS
    # ══════════════════════════════════════════════════════════════════════════

    def _ruta(self, nombre: str) -> str:
        return os.path.join(self.base_dir, nombre)

    def _cargar_config(self) -> dict:
        path = self._ruta("config.json")
        cfg  = dict(self.CONFIG_DEFAULTS)
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    usuario = json.load(f)
                if "evento_terror" in usuario:
                    cfg["evento_terror"] = {
                        **cfg["evento_terror"], **usuario.pop("evento_terror")
                    }
                if "sonidos" in usuario:
                    cfg["sonidos"] = {**cfg.get("sonidos", {}), **usuario.pop("sonidos")}
                cfg.update(usuario)
            except (json.JSONDecodeError, OSError) as e:
                print(f"  ⚠️  config.json con error ({e}). Usando valores por defecto.")
        return cfg

    def _cargar_datos(self) -> tuple:
        archivos = {
            "escenas":    "escenas.json",
            "personajes": "personajes.json",
            "hechizos":   "hechizos.json",
            "items":      "items.json",
        }
        datos = {}
        for clave, archivo in archivos.items():
            try:
                with open(self._ruta(archivo), encoding="utf-8") as f:
                    datos[clave] = json.load(f)
            except FileNotFoundError:
                print(f"  ❌ FATAL: No se encontró '{archivo}'.")
                sys.exit(1)
            except json.JSONDecodeError as e:
                print(f"  ❌ FATAL: '{archivo}' tiene un error de sintaxis: {e}")
                sys.exit(1)
        return (datos["escenas"], datos["personajes"],
                datos["hechizos"], datos["items"])

    def _validar_datos(self):
        """
        Validación ampliada de integridad de datos.
        Emite advertencias sin detener el juego.
        """
        errores = []

        # ── config ────────────────────────────────────────────────────────────
        escena_inicial = self.config["escena_inicial"]
        if escena_inicial not in self.escenas:
            errores.append(f"config: escena_inicial '{escena_inicial}' no existe")

        llave = self.config.get("llave_universal_id")
        if llave and llave not in self.items:
            errores.append(f"config: llave_universal_id '{llave}' no existe en items")

        for h_id in self.config.get("hechizos_iniciales", []):
            if h_id not in self.hechizos:
                errores.append(f"config: hechizo_inicial '{h_id}' no existe en hechizos")

        # Validar rutas de audio en config.sonidos
        for clave, ruta in self.config.get("sonidos", {}).items():
            if ruta and not os.path.exists(self._ruta(ruta)):
                errores.append(f"config.sonidos: '{clave}' → '{ruta}' no existe en disco")

        # ── escenas ───────────────────────────────────────────────────────────
        for esc_id, esc in self.escenas.items():
            if esc_id.startswith("_"):
                continue
            if "nombre" not in esc:
                errores.append(f"escenas: '{esc_id}' sin campo 'nombre'")
            if "descripcion" not in esc:
                errores.append(f"escenas: '{esc_id}' sin campo 'descripcion'")
            for dir_, dest in esc.get("conexiones", {}).items():
                dest_id = dest if isinstance(dest, str) else dest.get("destino", "")
                if dest_id and dest_id not in self.escenas:
                    errores.append(
                        f"escenas: '{esc_id}' → '{dir_}' apunta a '{dest_id}' inexistente"
                    )
            for obj in esc.get("objetos", []):
                if obj not in self.items:
                    errores.append(f"escenas: '{esc_id}' referencia item '{obj}' inexistente")
            for npc in esc.get("personajes", []):
                if npc not in self.personajes:
                    errores.append(f"escenas: '{esc_id}' referencia personaje '{npc}' inexistente")
            # Validar ruta de música
            musica = esc.get("musica")
            if musica and not os.path.exists(self._ruta(musica)):
                errores.append(f"escenas: '{esc_id}' musica '{musica}' no existe en disco")

        # ── personajes ────────────────────────────────────────────────────────
        for p_id, p in self.personajes.items():
            for drop in p.get("drops", []):
                if drop not in self.items:
                    errores.append(f"personajes: '{p_id}' drop '{drop}' no existe en items")
            for entrada in p.get("tienda", []):
                if entrada.get("item") not in self.items:
                    errores.append(
                        f"personajes: '{p_id}' tienda item '{entrada.get('item')}' inexistente"
                    )
            q = p.get("quest", {})
            pasos = q.get("pasos", [q]) if q else []
            for paso in pasos:
                r_item = paso.get("recompensa_item")
                if r_item and r_item not in self.items:
                    errores.append(
                        f"personajes: '{p_id}' quest recompensa_item '{r_item}' inexistente"
                    )
                r_h = paso.get("recompensa_hechizo")
                if r_h and r_h not in self.hechizos:
                    errores.append(
                        f"personajes: '{p_id}' quest recompensa_hechizo '{r_h}' inexistente"
                    )
            # Validar sonidos de personaje
            for campo in ("sonido_combate", "sonido_muerte"):
                ruta = p.get(campo)
                if ruta and not os.path.exists(self._ruta(ruta)):
                    errores.append(f"personajes: '{p_id}' {campo} '{ruta}' no existe en disco")

        # ── items ─────────────────────────────────────────────────────────────
        for i_id, item in self.items.items():
            for campo in ("sonido_tomar", "sonido_usar"):
                ruta = item.get(campo)
                if ruta and not os.path.exists(self._ruta(ruta)):
                    errores.append(f"items: '{i_id}' {campo} '{ruta}' no existe en disco")

        # ── hechizos ──────────────────────────────────────────────────────────
        for h_id, h in self.hechizos.items():
            ruta = h.get("sonido")
            if ruta and not os.path.exists(self._ruta(ruta)):
                errores.append(f"hechizos: '{h_id}' sonido '{ruta}' no existe en disco")

        if errores:
            print(f"\n  ⚠️  Se encontraron {len(errores)} advertencia(s) en los datos:")
            for e in errores:
                print(f"     • {e}")
            print()

    # ══════════════════════════════════════════════════════════════════════════
    # MENÚ PRINCIPAL
    # ══════════════════════════════════════════════════════════════════════════

    def _menu_principal(self):
        titulo    = self.config["titulo"]
        subtitulo = self.config.get("subtitulo", "")

        musica_menu = self.config.get("sonidos", {}).get("menu")
        if musica_menu:
            self.audio.reproducir_musica(musica_menu)

        while True:
            self._limpiar()
            self._separador("★")
            self._imprimir(f"\n    {titulo}\n")
            if subtitulo:
                self._imprimir(f"    {subtitulo}\n")
            self._imprimir("    [1] Nueva partida")
            self._imprimir("    [2] Cargar partida")
            self._imprimir("    [3] Salir")
            self._imprimir()
            self._separador("★")
            opc = self._preguntar()

            if opc == "1":
                nombre = self._preguntar("  Nombre de tu personaje: ") or "Aventurero"
                estado = self._nuevo_estado(nombre)
                self._bucle_juego(estado)

            elif opc == "2":
                self._imprimir("\n  Partidas disponibles:")
                nombres = self._listar_partidas()
                if nombres:
                    n   = self._preguntar("  Nombre: ") or "partida1"
                    est = self._cargar_partida(n)
                    if est:
                        self._bucle_juego(est)

            elif opc == "3":
                self._imprimir("  ¡Hasta la próxima!")
                sys.exit(0)

    def _nuevo_estado(self, nombre: str) -> EstadoJuego:
        """Crea un estado inicial aplicando stats_iniciales y hechizos de config."""
        slots_config = self.config.get("slots_equipo", ["arma", "accesorio"])
        estado = EstadoJuego()
        estado.jugador.equipo = Equipo(
            slots={s: None for s in slots_config}
        )
        estado.escena = self.config["escena_inicial"]
        j = estado.jugador
        j.nombre = nombre

        for k, v in self.config.get("stats_iniciales", {}).items():
            if hasattr(j, k):
                setattr(j, k, v)

        j.hp_max_base   = j.hp_max
        j.mana_max_base = j.mana_max
        j.hechizos = list(self.config.get("hechizos_iniciales", []))

        return estado

    # ══════════════════════════════════════════════════════════════════════════
    # BUCLE DE JUEGO
    # ══════════════════════════════════════════════════════════════════════════

    def _bucle_juego(self, estado: EstadoJuego):
        """Bucle principal sin recursión."""
        self._describir_escena(estado)

        while True:
            try:
                cmd = self._preguntar()
            except (EOFError, KeyboardInterrupt):
                self._imprimir()
                return

            if not cmd:
                continue

            partes = cmd.split(maxsplit=1)
            verbo  = partes[0].lower()
            args   = partes[1] if len(partes) > 1 else ""

            try:
                salir = self._procesar_comando(estado, verbo, args)
                if salir:
                    return
            except _SenalMuerte:
                if not self._pantalla_muerte(estado):
                    return
            except _SenalFinal as sf:
                self._ejecutar_final(estado, sf.final_id)
                return
            except _SenalMenu:
                return

    # ══════════════════════════════════════════════════════════════════════════
    # TABLA DE DESPACHO DE COMANDOS
    # ══════════════════════════════════════════════════════════════════════════

    def _construir_tabla_comandos(self) -> dict[str, Callable]:
        """
        Construye un dict {verbo: handler} para todos los comandos built-in.
        Más fácil de extender y mantener que un if/elif largo.
        Cada handler recibe (estado, args) y devuelve bool (True=salir).
        """
        tabla: dict[str, Callable] = {}

        def _reg(verbos: list[str], fn: Callable):
            for v in verbos:
                tabla[v] = fn

        # Movimiento — el verbo es pasado por _procesar_comando como _verbo
        for v in ["ir","mover","go","norte","sur","este","oeste","arriba","abajo",
                  "n","s","e","o","w","a","b","north","south","east","west","up","down"]:
            tabla[v] = self._cmd_mover

        _reg(["mirar","ver","look","l","m"],         self._cmd_mirar)
        _reg(["examinar","ex","inspect","x"],        self._cmd_examinar)
        _reg(["inventario","inv","i","mochila"],     self._cmd_inventario)
        _reg(["tomar","coger","take","agarrar","t"], self._cmd_tomar)
        _reg(["dejar","soltar","drop"],              self._cmd_dejar)
        _reg(["usar","use","u"],                     self._cmd_usar)
        _reg(["equipar","equip"],                    self._cmd_equipar)
        _reg(["desequipar","unequip"],               self._cmd_desequipar)
        _reg(["lanzar","cast","hechizo","magia"],    self._cmd_hechizo)
        _reg(["hablar","habla","talk","h"],          self._cmd_hablar)
        _reg(["atacar","ataque","attack","pelear","luchar"], self._cmd_atacar)
        _reg(["comprar","buy","tienda"],             self._cmd_comprar)
        _reg(["estado","status","stats","char"],     self._cmd_estado)
        _reg(["quests","misiones","q","misión","mision"], self._cmd_quests)
        _reg(["guardar","save"],                     self._cmd_guardar)
        _reg(["cargar","load"],                      self._cmd_cargar)
        _reg(["debug"],                              self._cmd_debug_wrapper)
        _reg(["ayuda","help","?","comandos"],        self._cmd_ayuda)
        _reg(["audio"],                              self._cmd_audio)
        _reg(["salir","exit","quit","menu"],         self._cmd_salir)

        return tabla

    def _procesar_comando(self, estado: EstadoJuego,
                          verbo: str, args: str) -> bool:
        """Retorna True si hay que salir del bucle."""

        # Comandos custom registrados (tienen prioridad)
        for verbos, handler in self._comandos_extra:
            if verbo in verbos:
                return bool(handler(estado, args))

        # Tabla de despacho built-in
        handler = self._tabla_comandos.get(verbo)
        if handler:
            # Los handlers de movimiento necesitan el verbo como dirección posible
            if handler is self._cmd_mover:
                return bool(handler(estado, args, _verbo=verbo))
            return bool(handler(estado, args))

        self._imprimir(f"  ❓ No entiendo '{verbo}'. Escribe 'ayuda'.")
        return False

    # ── Handlers individuales ──────────────────────────────────────────────────

    def _cmd_mover(self, estado: EstadoJuego, args: str,
                   _verbo: str = "") -> bool:
        # Si args tiene contenido, el jugador escribió "ir norte" → args es la dirección.
        # Si args está vacío, el verbo mismo ES la dirección (ej: "norte", "n", "s").
        direccion = args if args else _verbo
        self._mover(estado, direccion)
        return False

    def _cmd_mirar(self, estado: EstadoJuego, args: str) -> bool:
        if args:
            presentes = self._personajes_en_escena(estado, estado.escena)
            es_npc = any(
                args in self.personajes.get(p, {}).get("nombre", "").lower()
                for p in presentes
            )
            if es_npc:
                self._mirar_personaje(estado, args)
            else:
                self._examinar_item(estado, args)
        else:
            self._describir_escena(estado)
        return False

    def _cmd_examinar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Qué quieres examinar?")
        else:
            self._examinar_item(estado, args)
        return False

    def _cmd_inventario(self, estado: EstadoJuego, args: str) -> bool:
        self._encabezado("Inventario")
        self._mostrar_inventario(estado)
        return False

    def _cmd_tomar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Qué quieres tomar?")
        else:
            self._tomar_item(estado, args)
        return False

    def _cmd_dejar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Qué quieres dejar?")
        else:
            self._dejar_item(estado, args)
        return False

    def _cmd_usar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Qué quieres usar?")
        else:
            self._usar_item(estado, args)
        return False

    def _cmd_equipar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Qué quieres equipar?")
        else:
            self._equipar_item(estado, args)
        return False

    def _cmd_desequipar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Qué quieres desequipar?")
        else:
            self._desequipar_por_nombre(estado, args)
        return False

    def _cmd_hechizo(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._listar_hechizos_libres(estado)
        else:
            self._lanzar_hechizo_libre(estado, args)
        return False

    def _cmd_hablar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿Con quién?")
        else:
            self._hablar_con(estado, args)
        return False

    def _cmd_atacar(self, estado: EstadoJuego, args: str) -> bool:
        if not args:
            self._imprimir("  ❓ ¿A quién?")
        else:
            self._atacar_personaje(estado, args)
        return False

    def _cmd_comprar(self, estado: EstadoJuego, args: str) -> bool:
        self._comprar_item(estado, args)
        return False

    def _cmd_estado(self, estado: EstadoJuego, args: str) -> bool:
        self._mostrar_estado_jugador(estado)
        return False

    def _cmd_quests(self, estado: EstadoJuego, args: str) -> bool:
        self._mostrar_quests(estado)
        return False

    def _cmd_guardar(self, estado: EstadoJuego, args: str) -> bool:
        self._guardar_partida(estado, args or "partida1")
        return False

    def _cmd_cargar(self, estado: EstadoJuego, args: str) -> bool:
        nuevo = self._cargar_partida(args or "partida1")
        if nuevo:
            estado.__dict__.update(nuevo.__dict__)
            self._describir_escena(estado)
        return False

    def _cmd_debug_wrapper(self, estado: EstadoJuego, args: str) -> bool:
        self._comando_debug(estado, args)
        return False

    def _cmd_ayuda(self, estado: EstadoJuego, args: str) -> bool:
        self._mostrar_ayuda()
        return False

    def _cmd_salir(self, estado: EstadoJuego, args: str) -> bool:
        resp = self._preguntar("  ¿Guardar antes de salir? [s/n]: ")
        if resp.lower() == "s":
            nombre = self._preguntar("  Nombre de partida: ") or "partida1"
            self._guardar_partida(estado, nombre)
        return True

    def _cmd_audio(self, estado: EstadoJuego, args: str) -> bool:
        """Controla el audio desde el juego: audio [musica|efectos|on|off] [valor]"""
        partes = args.split()
        if not partes:
            vol_m = int(self.config["musica_volumen"] * 100)
            vol_e = int(self.config["efectos_volumen"] * 100)
            disp  = "✅" if self.audio.disponible else "❌"
            self._imprimir(f"  🔊 Audio {disp}  |  Música: {vol_m}%  |  Efectos: {vol_e}%")
            return False

        sub = partes[0].lower()
        val = partes[1] if len(partes) > 1 else ""

        if sub == "musica" and val:
            try:
                v = float(val.replace("%", "")) / (100 if "%" in val else 1)
                v = max(0.0, min(1.0, v))
                self.audio.set_volumen_musica(v)
                self.config["musica_volumen"] = v
                self._imprimir(f"  🎵 Volumen de música: {int(v*100)}%")
            except ValueError:
                self._imprimir("  ❓ Uso: audio musica <0-100>")

        elif sub == "efectos" and val:
            try:
                v = float(val.replace("%", "")) / (100 if "%" in val else 1)
                v = max(0.0, min(1.0, v))
                self.audio.set_volumen_efectos(v)
                self.config["efectos_volumen"] = v
                self._imprimir(f"  🔔 Volumen de efectos: {int(v*100)}%")
            except ValueError:
                self._imprimir("  ❓ Uso: audio efectos <0-100>")

        elif sub == "off":
            self.audio.desactivar()
            self._imprimir("  🔇 Audio desactivado.")

        elif sub == "on":
            self.audio.activar()
            self._imprimir("  🔊 Audio activado.")

        else:
            self._imprimir("  Uso: audio [musica <vol>] | [efectos <vol>] | on | off")

        return False

    # ══════════════════════════════════════════════════════════════════════════
    # SISTEMA DE FLAGS
    # ══════════════════════════════════════════════════════════════════════════

    def _verificar_flags(self, estado: EstadoJuego, requiere: dict) -> bool:
        """
        Evalúa condiciones sobre el estado del juego.
        Soporta:
          flag_nombre       : True | False | "valor_exacto"
          nivel_min         : N
          miedo_min / max   : N
          ciclo             : "noche" | "dia"
          quests_completadas: ["id1", ...]
          tiene_item        : "item_id"
          ">=N" "<=N" "==N" como valores string para flags numéricos
        """
        if not requiere:
            return True
        flags   = estado.flags
        jugador = estado.jugador

        for clave, valor_req in requiere.items():
            if clave == "nivel_min":
                if jugador.nivel < valor_req:
                    return False
            elif clave == "miedo_min":
                if jugador.miedo < valor_req:
                    return False
            elif clave == "miedo_max":
                if jugador.miedo > valor_req:
                    return False
            elif clave == "ciclo":
                if estado.ciclo != valor_req:
                    return False
            elif clave == "quests_completadas":
                if not all(q in estado.quests.completadas for q in valor_req):
                    return False
            elif clave == "tiene_item":
                if valor_req not in jugador.inventario:
                    return False
            else:
                valor_actual = flags.get(clave)
                if isinstance(valor_req, str) and valor_req[:2] in (">=", "<=", "=="):
                    op, num = valor_req[:2], float(valor_req[2:])
                    if not isinstance(valor_actual, (int, float)):
                        return False
                    if op == ">=" and not valor_actual >= num: return False
                    if op == "<=" and not valor_actual <= num: return False
                    if op == "==" and not valor_actual == num: return False
                else:
                    if valor_actual != valor_req:
                        return False
        return True

    def _activar_flags(self, estado: EstadoJuego, flags_dict: dict):
        for k, v in flags_dict.items():
            estado.flags[k] = v

    # ══════════════════════════════════════════════════════════════════════════
    # EVENTOS GLOBALES
    # ══════════════════════════════════════════════════════════════════════════

    def _procesar_eventos_globales(self, estado: EstadoJuego):
        eventos = self.escenas.get("_eventos_globales", [])
        if not isinstance(eventos, list):
            return

        ejecutados = estado.flags.get("_eventos_ejecutados", [])

        for evento in eventos:
            ev_id = evento.get("id", "")
            if evento.get("una_vez") and ev_id in ejecutados:
                continue
            if not self._verificar_flags(estado, evento.get("requiere_flags", {})):
                continue

            for accion in evento.get("acciones", []):
                tipo = accion.get("tipo")
                if tipo == "mensaje":
                    self._imprimir()
                    self._imprimir_lento(f"  {accion['texto']}")
                elif tipo == "set_flag":
                    self._activar_flags(estado, {accion["flag"]: accion["valor"]})
                elif tipo == "final":
                    raise _SenalFinal(accion["id"])
                elif tipo == "mover_jugador":
                    estado.escena = accion["escena"]
                    self._describir_escena(estado)
                elif tipo == "subir_miedo":
                    self._subir_miedo(estado, accion.get("cantidad", 10))
                elif tipo == "dar_item":
                    item_id = accion["item"]
                    if item_id not in estado.jugador.inventario:
                        estado.jugador.inventario.append(item_id)
                        nombre_item = self.items.get(item_id, {}).get("nombre", item_id)
                        self._imprimir(f"  📦 Obtuviste: {nombre_item}")
                elif tipo == "sonido":
                    self._emitir_sonido(accion.get("ruta"))

            if ev_id:
                if "_eventos_ejecutados" not in estado.flags:
                    estado.flags["_eventos_ejecutados"] = []
                if ev_id not in estado.flags["_eventos_ejecutados"]:
                    estado.flags["_eventos_ejecutados"].append(ev_id)

    # ══════════════════════════════════════════════════════════════════════════
    # SISTEMA DE FINALES
    # ══════════════════════════════════════════════════════════════════════════

    def _detectar_final(self, estado: EstadoJuego) -> str | None:
        finales = self.escenas.get("_finales", [])
        if not isinstance(finales, list):
            return None
        for final in sorted(finales, key=lambda f: f.get("prioridad", 99)):
            if not self._verificar_flags(estado, final.get("requiere_flags", {})):
                continue
            excluye = final.get("excluye_flags", {})
            if excluye and self._verificar_flags(estado, excluye):
                continue
            return final["id"]
        return None

    def _ejecutar_final(self, estado: EstadoJuego, final_id: str):
        finales = self.escenas.get("_finales", [])
        final   = next((f for f in finales if f["id"] == final_id), None)

        # Sonido del final
        if final:
            self._emitir_sonido(final.get("sonido"))
            musica_final = final.get("musica")
            if musica_final:
                self.audio.reproducir_musica(musica_final, fade_ms=2000)

        self._limpiar()
        self._separador("★")

        if not final:
            self._imprimir("\n  🏆  ¡LO LOGRASTE!  🏆\n\n  La aventura ha terminado.")
        else:
            titulo = final.get("titulo", "FIN")
            self._imprimir(f"\n  ✨  {titulo.upper()}  ✨\n")
            self._separador("─")
            for parrafo in final.get("texto", []):
                self._imprimir()
                self._imprimir_lento(f"  {parrafo}")
                time.sleep(0.3)
            self._imprimir()
            self._separador("─")
            creditos = final.get("creditos", "")
            if creditos:
                self._imprimir()
                self._imprimir_lento(f"  {creditos}")

        j = estado.jugador
        self._imprimir(
            f"\n  Personaje: {j.nombre}  |  Nivel: {j.nivel}  |  Turno: {estado.turno}"
        )
        self._imprimir(f"  Misiones completadas: {len(estado.quests.completadas)}")
        self._separador("★")
        self._pausa("  [Enter para volver al menú...]")

    # ══════════════════════════════════════════════════════════════════════════
    # CICLO DÍA/NOCHE Y TURNO
    # ══════════════════════════════════════════════════════════════════════════

    def _avanzar_turno(self, estado: EstadoJuego, cantidad: int = 1):
        for _ in range(cantidad):
            estado.turno += 1
            turno = estado.turno

            tpc = self.config["turnos_por_ciclo"]
            if tpc > 0:
                ciclo_anterior = estado.ciclo
                nuevo_ciclo    = "noche" if (turno // tpc) % 2 == 1 else "dia"
                if nuevo_ciclo != ciclo_anterior:
                    estado.ciclo = nuevo_ciclo
                    if nuevo_ciclo == "noche":
                        self._imprimir("\n  🌙 La oscuridad cae sobre el mundo...")
                        self._activar_flags(estado, {"es_noche": True})
                    else:
                        self._imprimir("\n  ☀️  Un rayo de luz rompe la oscuridad...")
                        self._activar_flags(estado, {"es_noche": False})

            asa = self.config["autosave_cada"]
            if asa > 0 and turno % asa == 0:
                self._guardar_partida(estado, "autosave")
                self._imprimir("  💾 Partida guardada automáticamente.")

        self._procesar_eventos_globales(estado)

        final_id = self._detectar_final(estado)
        if final_id:
            raise _SenalFinal(final_id)

    # ══════════════════════════════════════════════════════════════════════════
    # SISTEMA DE MIEDO — 100% DATA-DRIVEN
    # ══════════════════════════════════════════════════════════════════════════

    def _subir_miedo(self, estado: EstadoJuego, cantidad: int):
        if cantidad <= 0:
            return
        j = estado.jugador
        j.miedo = min(100, j.miedo + cantidad)
        if j.miedo >= 100:
            self._evento_terror(estado)

    def _evento_terror(self, estado: EstadoJuego):
        j   = estado.jugador
        cfg = self.config["evento_terror"]

        self._sonido_config("terror")
        self._limpiar()
        self._separador("★")
        self._imprimir("\n  👁️  EL TERROR TE PARALIZA")
        self._separador("─")
        self._imprimir_lento(f"  {cfg['mensaje_terror']}")
        self._imprimir()

        buff_res = cfg.get("buff_resistencia")
        tiene_resistencia = (
            buff_res and any(b.id == buff_res for b in j.buffs)
        )

        if tiene_resistencia:
            self._imprimir(f"  {cfg['mensaje_resistencia']}")
            j.miedo = cfg.get("miedo_tras_resistencia", 30)
            self._pausa()
            return

        perdida_mana = int(j.mana * cfg.get("perdida_mana_pct", 0.35))
        perdida_hp   = int(j.hp   * cfg.get("perdida_hp_pct",  0.10))
        j.mana       = max(0, j.mana - perdida_mana)
        j.hp         = max(1, j.hp   - perdida_hp)
        j.miedo      = cfg.get("miedo_tras_terror", 50)
        self._imprimir(f"  Perdiste {perdida_mana} de maná y {perdida_hp} HP.")
        self._activar_flags(estado, {"terror_sufrido": True})
        self._pausa()

    # ══════════════════════════════════════════════════════════════════════════
    # HELPERS DE ESTADO
    # ══════════════════════════════════════════════════════════════════════════

    def _items_en_escena(self, estado: EstadoJuego, id_escena: str) -> list[str]:
        removidos = estado.items_escena.get(id_escena, [])
        escena    = self.escenas.get(id_escena, {})
        return [
            i for i in escena.get("objetos", [])
            if i not in removidos
            and self._verificar_flags(estado, self.items.get(i, {}).get("requiere_flags", {}))
        ]

    def _personajes_en_escena(self, estado: EstadoJuego,
                               id_escena: str) -> list[str]:
        escena = self.escenas.get(id_escena, {})
        return [
            p_id for p_id in escena.get("personajes", [])
            if not estado.personajes_estado.get(p_id, {}).get("muerto", False)
            and self._verificar_flags(estado,
                                      self.personajes.get(p_id, {}).get("requiere_flags", {}))
        ]

    def _init_personaje(self, estado: EstadoJuego, p_id: str):
        if p_id not in estado.personajes_estado:
            p = self.personajes[p_id]
            hp_max = p.get("hp_max", p.get("hp", 10))
            estado.personajes_estado[p_id] = {
                "hp":          hp_max,
                "hostil":      p.get("condicion_hostil") == "siempre",
                "muerto":      False,
                "drops_dados": False,
                "buffs":       [],
            }

    def _peso_inventario(self, estado: EstadoJuego) -> float:
        return sum(
            self.items.get(i, {}).get("peso", 0)
            for i in estado.jugador.inventario
            if self.items.get(i, {}).get("peso", 0) < PESO_INTRANSPORTABLE
        )

    def _tiene_llave_universal(self, estado: EstadoJuego) -> bool:
        llave_id = self.config.get("llave_universal_id")
        return bool(llave_id and llave_id in estado.jugador.inventario)

    def _buscar_item_parcial(self, nombre_partial: str,
                              lista_ids: list[str]) -> str | list[str] | None:
        coincidencias = [
            i for i in lista_ids
            if nombre_partial.lower() in
               self.items.get(i, {}).get("nombre", "").lower()
        ]
        if not coincidencias:
            return None
        if len(coincidencias) == 1:
            return coincidencias[0]
        return coincidencias

    def _buscar_personaje_parcial(self, nombre_partial: str,
                                   lista_ids: list[str]) -> str | None:
        coincidencias = [
            p for p in lista_ids
            if nombre_partial.lower() in
               self.personajes.get(p, {}).get("nombre", "").lower()
        ]
        if not coincidencias:
            return None
        if len(coincidencias) == 1:
            return coincidencias[0]
        self._imprimir("  ❓ Hay varios que coinciden:")
        for idx, p_id in enumerate(coincidencias, 1):
            self._imprimir(f"    [{idx}] {self.personajes[p_id]['nombre']}")
        elec = self._preguntar()
        if elec.isdigit():
            idx = int(elec) - 1
            if 0 <= idx < len(coincidencias):
                return coincidencias[idx]
        return None

    def _resolver_item(self, nombre_partial: str,
                        lista_ids: list[str]) -> str | None:
        resultado = self._buscar_item_parcial(nombre_partial, lista_ids)
        if resultado is None:
            return None
        if isinstance(resultado, list):
            self._imprimir("  ❓ Hay varios objetos que coinciden:")
            for idx, i_id in enumerate(resultado, 1):
                self._imprimir(f"    [{idx}] {self.items[i_id]['nombre']}")
            elec = self._preguntar()
            if elec.isdigit():
                idx = int(elec) - 1
                if 0 <= idx < len(resultado):
                    return resultado[idx]
            return None
        return resultado

    # ══════════════════════════════════════════════════════════════════════════
    # MOVIMIENTO
    # ══════════════════════════════════════════════════════════════════════════

    ALIASES_DIR = {
        "n": "norte", "s": "sur", "e": "este", "o": "oeste",
        "w": "oeste", "a": "arriba", "b": "abajo",
        "up": "arriba", "down": "abajo",
        "north": "norte", "south": "sur", "east": "este", "west": "oeste",
    }

    def _mover(self, estado: EstadoJuego, direccion: str):
        if estado.escena not in self.escenas:
            self._imprimir("  ❌ Error interno: escena actual no existe.")
            return

        escena     = self.escenas[estado.escena]
        conexiones = escena.get("conexiones", {})
        direccion  = self.ALIASES_DIR.get(direccion, direccion)

        if not direccion or direccion not in conexiones:
            self._imprimir("  ❌ No puedes ir en esa dirección.")
            return

        # Soporte para conexiones como string O como dict con condiciones
        destino_raw = conexiones[direccion]
        if isinstance(destino_raw, dict):
            destino = destino_raw.get("destino", "")
            req_flags = destino_raw.get("requiere_flags", {})
            if not self._verificar_flags(estado, req_flags):
                msg = destino_raw.get("mensaje_bloqueado", "El camino está bloqueado.")
                if self._tiene_llave_universal(estado) and destino_raw.get("abre_con_llave_universal", True):
                    llave_id   = self.config["llave_universal_id"]
                    llave_name = self.items.get(llave_id, {}).get("nombre", "la llave")
                    self._imprimir(f"  🗝️  Usas {llave_name}. La puerta cede.")
                else:
                    self._imprimir(f"  🔒 {msg}")
                    return
        else:
            destino = destino_raw
            # Formato antiguo: conexiones_bloqueadas separadas
            bloqueo = escena.get("conexiones_bloqueadas", {}).get(direccion)
            if bloqueo and not self._verificar_flags(estado, bloqueo.get("requiere_flags", {})):
                if self._tiene_llave_universal(estado) and bloqueo.get("abre_con_llave_universal", True):
                    llave_id   = self.config["llave_universal_id"]
                    llave_name = self.items.get(llave_id, {}).get("nombre", "la llave")
                    self._imprimir(f"  🗝️  Usas {llave_name}. La puerta cede.")
                else:
                    self._imprimir(f"  🔒 {bloqueo.get('mensaje', 'El camino está bloqueado.')}")
                    return

        estado.escena = destino
        self._avanzar_turno(estado)
        self._describir_escena(estado)

    # ══════════════════════════════════════════════════════════════════════════
    # DESCRIPCIÓN DE ESCENA
    # ══════════════════════════════════════════════════════════════════════════

    def _describir_escena(self, estado: EstadoJuego):
        id_escena = estado.escena
        escena    = self.escenas.get(id_escena)

        if not escena:
            self._imprimir(f"  ❌ Error: escena '{id_escena}' no existe.")
            estado.escena = (estado.visitadas[-1] if estado.visitadas
                             else self.config["escena_inicial"])
            return

        if not self._verificar_flags(estado, escena.get("requiere_flags", {})):
            self._imprimir("  🔒 Algo bloquea el paso.")
            estado.escena = (estado.visitadas[-1] if estado.visitadas
                             else self.config["escena_inicial"])
            return

        # Música de la escena
        musica_escena = escena.get("musica")
        if musica_escena:
            self.audio.reproducir_musica(musica_escena)
        # Si no hay música definida en la escena, la música actual sigue sonando

        self._limpiar()
        self._encabezado(escena["nombre"])

        if self._on_imagen and "imagen" in escena:
            self._emitir_imagen(escena["imagen"])

        self._imprimir_lento(escena["descripcion"])

        for cond in escena.get("descripciones_extra", []):
            if self._verificar_flags(estado, cond.get("requiere_flags", {})):
                self._imprimir()
                self._imprimir_lento(f"  {cond['texto']}")

        if id_escena not in estado.visitadas:
            pv = escena.get("primer_visita", "")
            if pv:
                self._imprimir()
                self._imprimir_lento(f"  ✨ {pv}")
            estado.visitadas.append(id_escena)

        items_vis = self._items_en_escena(estado, id_escena)
        if items_vis:
            nombres = ", ".join(
                self.items.get(i, {}).get("nombre", i) for i in items_vis
            )
            self._imprimir(f"\n  🔍 Objetos: {nombres}")

        npcs_vis = self._personajes_en_escena(estado, id_escena)
        if npcs_vis:
            nombres = ", ".join(
                self.personajes.get(p, {}).get("nombre", p) for p in npcs_vis
            )
            self._imprimir(f"  👤 Personajes: {nombres}")

        salidas = list(escena.get("conexiones", {}).keys())
        if salidas:
            self._imprimir(f"  🚪 Salidas: {', '.join(salidas)}")

        ciclo_icon = "🌙" if estado.ciclo == "noche" else "☀️"
        self._imprimir(f"\n  {ciclo_icon} Turno {estado.turno}")

    # ══════════════════════════════════════════════════════════════════════════
    # INVENTARIO Y EXAMEN
    # ══════════════════════════════════════════════════════════════════════════

    def _mostrar_inventario(self, estado: EstadoJuego):
        j = estado.jugador
        self._imprimir(f"  Oro: {j.oro} 💰  |  Peso: "
                       f"{self._peso_inventario(estado):.1f}/{self.config['peso_max_inventario']:.0f} kg")
        if not j.inventario:
            self._imprimir("  (Vacío)")
            return
        self._imprimir()
        for i_id in j.inventario:
            item       = self.items.get(i_id, {})
            nombre     = item.get("nombre", i_id)
            desc_breve = item.get("descripcion_corta", item.get("descripcion", ""))[:60]
            peso       = item.get("peso", 0)
            slot       = j.equipo.slot_de(i_id)
            eq_tag     = f" [{slot} equipado]" if slot else ""
            self._imprimir(f"  • {nombre:<28} {peso:.1f}kg{eq_tag}")
            if desc_breve:
                self._imprimir(f"      {desc_breve}")

    def _examinar_item(self, estado: EstadoJuego, nombre_partial: str):
        id_escena = estado.escena
        candidato = self._resolver_item(nombre_partial,
                                         self._items_en_escena(estado, id_escena))
        if candidato:
            self._mostrar_detalle_item(self.items[candidato])
            return
        candidato = self._resolver_item(nombre_partial, estado.jugador.inventario)
        if candidato:
            self._imprimir("  (en tu inventario)")
            self._mostrar_detalle_item(self.items[candidato])
            return
        self._imprimir(f"  ❌ No ves '{nombre_partial}' aquí ni en tu inventario.")

    def _mostrar_detalle_item(self, item: dict):
        self._imprimir(f"\n  🔍 {item['nombre']}")
        self._separador("─")
        self._imprimir_lento(f"  {item.get('descripcion','')}")
        tipo = item.get("tipo", "")
        if tipo:
            self._imprimir(f"  Tipo: {tipo}  |  Peso: {item.get('peso',0):.1f} kg  "
                           f"|  Valor: {item.get('valor',0)} oro")
        stats = item.get("stats", {})
        if stats:
            self._imprimir("  Stats:")
            for k, v in stats.items():
                self._imprimir(f"    {k}: {v}")
        efecto = item.get("efecto")
        if efecto and item.get("usable"):
            self._imprimir(f"  Uso: {efecto.get('mensaje', efecto.get('tipo',''))}")

    def _mirar_personaje(self, estado: EstadoJuego, nombre_partial: str):
        id_escena = estado.escena
        presentes = self._personajes_en_escena(estado, id_escena)
        p_id = self._buscar_personaje_parcial(nombre_partial, presentes)
        if not p_id:
            self._imprimir(f"  ❌ No ves a '{nombre_partial}' aquí.")
            return
        p     = self.personajes.get(p_id, {})
        p_est = estado.personajes_estado.get(p_id, {})
        self._imprimir(f"\n  👁️  {p['nombre']}")
        self._separador("─")
        self._imprimir_lento(f"  {p.get('descripcion','')}")
        tipo = p.get("tipo", "neutral")
        if p_est.get("hostil"):
            tipo_txt = "⚔️  Hostil"
        elif tipo == "amistoso":
            tipo_txt = "😊 Amistoso"
        else:
            tipo_txt = "😐 Neutral"
        self._imprimir(f"  {tipo_txt}")
        if p_est:
            hp_max = p.get("hp_max", p.get("hp", 1))
            hp_bar = _barra(p_est.get("hp", hp_max), hp_max, 10)
            self._imprimir(f"  HP: [{hp_bar}]")

    # ══════════════════════════════════════════════════════════════════════════
    # TOMAR / DEJAR / USAR / EQUIPAR
    # ══════════════════════════════════════════════════════════════════════════

    def _tomar_item(self, estado: EstadoJuego, nombre_partial: str):
        id_escena = estado.escena
        presentes = self._items_en_escena(estado, id_escena)
        encontrado = self._resolver_item(nombre_partial, presentes)

        if not encontrado:
            self._imprimir(f"  ❌ No ves '{nombre_partial}' aquí.")
            return

        item = self.items[encontrado]
        if item.get("peso", 0) >= PESO_INTRANSPORTABLE:
            self._imprimir(f"  ❌ {item['nombre']} no se puede tomar.")
            return

        peso_max    = self.config["peso_max_inventario"]
        peso_actual = self._peso_inventario(estado)
        peso_item   = item.get("peso", 0)
        if peso_actual + peso_item > peso_max:
            self._imprimir(f"  ❌ Demasiado peso. "
                           f"({peso_actual:.1f}+{peso_item:.1f} > {peso_max:.0f} kg)")
            return

        estado.jugador.inventario.append(encontrado)
        # Registrar el ítem como recogido para que no vuelva a aparecer en la escena
        removidos = estado.items_escena.setdefault(id_escena, [])
        if encontrado not in removidos:
            removidos.append(encontrado)
        restante = peso_max - peso_actual - peso_item
        self._imprimir(f"  ✅ Tomaste: {item['nombre']}  ({restante:.1f} kg libres)")
        self._emitir_sonido(item.get("sonido_tomar"))
        self._activar_flags(estado, item.get("flags_al_tomar", {}))
        self._avanzar_turno(estado)

    def _dejar_item(self, estado: EstadoJuego, nombre_partial: str):
        j = estado.jugador
        encontrado = self._resolver_item(nombre_partial, j.inventario)
        if not encontrado:
            self._imprimir(f"  ❌ No tienes '{nombre_partial}'.")
            return

        # Si está equipado en cualquier slot, desequipar antes de soltar
        slot = j.equipo.slot_de(encontrado)
        if slot:
            self._imprimir(f"  🔄 Desequipas {self.items[encontrado]['nombre']} primero.")
            self._aplicar_desequipar(estado, encontrado)

        j.inventario.remove(encontrado)
        id_escena = estado.escena
        # Quitar de la lista de removidos para que vuelva a ser visible en la escena
        removidos = estado.items_escena.get(id_escena, [])
        if encontrado in removidos:
            removidos.remove(encontrado)
        self._imprimir(f"  📦 Dejaste {self.items[encontrado]['nombre']} en el suelo.")
        self._avanzar_turno(estado)

    def _usar_item(self, estado: EstadoJuego, nombre_partial: str,
                   en_combate: bool = False) -> bool:
        j = estado.jugador
        encontrado = self._resolver_item(nombre_partial, j.inventario)
        if not encontrado:
            self._imprimir(f"  ❌ No tienes '{nombre_partial}'.")
            return False

        item = self.items[encontrado]
        if not item.get("usable"):
            self._imprimir(f"  ❌ {item['nombre']} no se puede usar directamente.")
            return False

        efecto = item.get("efecto", {})
        tipo   = efecto.get("tipo")
        usado  = self._aplicar_efecto_item(estado, item, efecto, tipo)

        if usado:
            self._emitir_sonido(item.get("sonido_usar"))
            j.inventario.remove(encontrado)
            self._activar_flags(estado, item.get("flags_al_usar", {}))
            if not en_combate:
                self._avanzar_turno(estado)

        return usado

    def _aplicar_efecto_item(self, estado: EstadoJuego,
                              item: dict, efecto: dict, tipo: str) -> bool:
        j = estado.jugador

        if tipo == "curar":
            cantidad = efecto["cantidad"]
            if cantidad < 0:
                j.recibir_daño(-cantidad)
                self._imprimir(f"  💥 {efecto['mensaje']}")
            else:
                recuperado = j.ganar_hp(cantidad)
                self._imprimir(f"  💚 {efecto['mensaje']} (+{recuperado} HP)")
            return True

        elif tipo == "mana":
            recuperado = j.ganar_mana(efecto["cantidad"])
            self._imprimir(f"  💙 {efecto['mensaje']} (+{recuperado} maná)")
            return True

        elif tipo == "curar_total":
            j.hp   = j.hp_max
            j.mana = j.mana_max
            self._imprimir(f"  ✨ {efecto['mensaje']}")
            return True

        elif tipo == "aprender_hechizo":
            h_id = efecto["hechizo"]
            if h_id in j.hechizos:
                self._imprimir("  ℹ️  Ya conoces ese hechizo.")
                return False
            j.hechizos.append(h_id)
            self._imprimir(f"  📖 {efecto['mensaje']}")
            return True

        elif tipo == "activar_flag":
            self._activar_flags(estado, efecto.get("flags", {}))
            self._imprimir(f"  ✨ {efecto.get('mensaje','...')}")
            return True

        elif tipo == "abrir_contenedor":
            req = item.get("requiere")
            if req and req not in j.inventario and not self._tiene_llave_universal(estado):
                nombre_req = self.items.get(req, {}).get("nombre", "una llave")
                self._imprimir(f"  🔒 Necesitas {nombre_req} para abrirlo.")
                return False
            for drop_id in item.get("contiene", []):
                j.inventario.append(drop_id)
                nombre_drop = self.items.get(drop_id, {}).get("nombre", drop_id)
                self._imprimir(f"  📦 Encontraste: {nombre_drop}")
            self._imprimir(f"  ✅ {efecto.get('mensaje','Abriste el contenedor.')}")
            return True

        else:
            self._imprimir(f"  ℹ️  {item['nombre']}: {item.get('descripcion','')}")
            return False

    def _equipar_item(self, estado: EstadoJuego, nombre_partial: str):
        j = estado.jugador
        encontrado = self._resolver_item(nombre_partial, j.inventario)
        if not encontrado:
            self._imprimir(f"  ❌ No tienes '{nombre_partial}'.")
            return

        item = self.items[encontrado]
        tipo = item.get("tipo")

        # Determinar en qué slot va el ítem
        # Buscar el slot correcto según tipo del ítem
        slots_config = self.config.get("slots_equipo", ["arma", "accesorio"])

        # Mapeo tipo → slot (configurable con "slot" en el JSON del ítem)
        slot_destino = item.get("slot")  # slot explícito en el JSON del ítem
        if not slot_destino:
            if tipo in ("arma", "arma_magica"):
                slot_destino = "arma" if "arma" in slots_config else None
            elif tipo == "accesorio":
                slot_destino = "accesorio" if "accesorio" in slots_config else None
            elif tipo == "armadura":
                slot_destino = "armadura" if "armadura" in slots_config else None
            elif tipo == "anillo":
                slot_destino = "anillo" if "anillo" in slots_config else None

        if not slot_destino or slot_destino not in slots_config:
            self._imprimir(f"  ❌ {item['nombre']} no se puede equipar.")
            return

        # Desequipar lo que hubiera en ese slot
        actual = j.equipo.get(slot_destino)
        if actual:
            nombre_ant = self.items.get(actual, {}).get("nombre", "")
            self._imprimir(f"  🔄 Desequipaste: {nombre_ant}")
            self._aplicar_desequipar(estado, actual)

        # Equipar
        j.equipo.set(slot_destino, encontrado)
        stats = item.get("stats", {})

        if tipo in ("arma", "arma_magica"):
            j.ataque = j.ataque_base + stats.get("daño_base", 0)
            if "magia_bonus" in stats:
                j.mana_max = min(j.mana_max + stats["magia_bonus"] * 2, 200)
            self._imprimir(f"  ⚔️  Equipaste {item['nombre']}. Ataque: {j.ataque}")
        elif tipo == "accesorio":
            if "magia_bonus" in stats:
                j.mana_max = min(j.mana_max + stats["magia_bonus"], 200)
            if "suerte_bonus" in stats:
                estado.flags["suerte_bonus"] = (
                    estado.flags.get("suerte_bonus", 0) + stats["suerte_bonus"]
                )
            self._imprimir(f"  💍 Equipaste {item['nombre']}.")
        elif tipo == "armadura":
            if "defensa_bonus" in stats:
                j.defensa += stats["defensa_bonus"]
            if "hp_bonus" in stats:
                j.hp_max = min(j.hp_max + stats["hp_bonus"], 999)
            self._imprimir(f"  🛡️  Equipaste {item['nombre']}. Defensa: {j.defensa}")
        else:
            # Tipo genérico: aplicar cualquier stat bonus
            for stat, val in stats.items():
                if hasattr(j, stat):
                    setattr(j, stat, getattr(j, stat) + val)
            self._imprimir(f"  ✅ Equipaste {item['nombre']}.")

    def _aplicar_desequipar(self, estado: EstadoJuego, item_id: str):
        """
        Revierte los stats de un ítem al desequiparlo.
        Usa hp_max_base / mana_max_base como piso, nunca valores hardcodeados.
        """
        j     = estado.jugador
        item  = self.items.get(item_id, {})
        stats = item.get("stats", {})
        tipo  = item.get("tipo")
        slot  = j.equipo.slot_de(item_id)

        if slot:
            j.equipo.set(slot, None)

        if tipo in ("arma", "arma_magica"):
            j.ataque = j.ataque_base
            if "magia_bonus" in stats:
                j.mana_max = max(j.mana_max_base,
                                 j.mana_max - stats["magia_bonus"] * 2)

        elif tipo == "accesorio":
            if "magia_bonus" in stats:
                j.mana_max = max(j.mana_max_base,
                                 j.mana_max - stats["magia_bonus"])
            if "suerte_bonus" in stats:
                estado.flags["suerte_bonus"] = max(
                    0, estado.flags.get("suerte_bonus", 0) - stats["suerte_bonus"]
                )

        elif tipo == "armadura":
            if "defensa_bonus" in stats:
                j.defensa = max(0, j.defensa - stats["defensa_bonus"])
            if "hp_bonus" in stats:
                j.hp_max = max(j.hp_max_base, j.hp_max - stats["hp_bonus"])

        else:
            # Tipo genérico: revertir stats
            for stat, val in stats.items():
                if hasattr(j, stat):
                    setattr(j, stat, getattr(j, stat) - val)

    def _desequipar_por_nombre(self, estado: EstadoJuego, nombre_partial: str):
        j = estado.jugador
        equipados = j.equipo.equipados()
        encontrado = self._resolver_item(nombre_partial, equipados)
        if not encontrado:
            self._imprimir(f"  ❌ No tienes equipado '{nombre_partial}'.")
            return
        nombre = self.items.get(encontrado, {}).get("nombre", encontrado)
        self._aplicar_desequipar(estado, encontrado)
        self._imprimir(f"  🔄 Desequipaste {nombre}.")

    # ══════════════════════════════════════════════════════════════════════════
    # ESTADO DEL JUGADOR
    # ══════════════════════════════════════════════════════════════════════════

    def _mostrar_estado_jugador(self, estado: EstadoJuego):
        j = estado.jugador
        self._encabezado(f"Estado — {j.nombre}")

        hp_bar    = _barra(j.hp,   j.hp_max,   20)
        mana_bar  = _barra(j.mana, j.mana_max, 20)
        miedo_bar = _barra_miedo(j.miedo)

        self._imprimir(f"  HP:      [{hp_bar}] {j.hp}/{j.hp_max}")
        self._imprimir(f"  Maná:    [{mana_bar}] {j.mana}/{j.mana_max}")
        self._imprimir(f"  Miedo:   {miedo_bar}")
        self._imprimir()
        self._imprimir(f"  Ataque:  {j.ataque}   Defensa: {j.defensa}")
        self._imprimir(f"  Nivel:   {j.nivel}   EXP: {j.exp}/{j.exp_para_subir}")
        self._imprimir(f"  Oro:     {j.oro} 💰")
        self._imprimir(f"  Turno:   {estado.turno}   Ciclo: {estado.ciclo}")

        # Mostrar todos los slots de equipo
        self._imprimir()
        for slot, item_id in j.equipo.slots.items():
            nombre = self.items.get(item_id, {}).get("nombre", "(ninguno)") if item_id else "(ninguno)"
            self._imprimir(f"  {slot.capitalize():<12} {nombre}")

        if j.buffs:
            self._imprimir("\n  Efectos activos:")
            for b in j.buffs:
                self._imprimir(f"    ✨ {b.nombre} — {b.turnos} turno(s) restante(s)")
        else:
            self._imprimir("\n  Sin efectos activos.")

    # ══════════════════════════════════════════════════════════════════════════
    # DIÁLOGO Y QUESTS
    # ══════════════════════════════════════════════════════════════════════════

    def _hablar_con(self, estado: EstadoJuego, nombre_partial: str):
        id_escena = estado.escena
        presentes = self._personajes_en_escena(estado, id_escena)
        encontrado = self._buscar_personaje_parcial(nombre_partial, presentes)

        if not encontrado:
            self._imprimir(f"  ❌ No ves a '{nombre_partial}' aquí.")
            return

        self._init_personaje(estado, encontrado)
        p     = self.personajes[encontrado]
        p_est = estado.personajes_estado[encontrado]

        if p_est["hostil"]:
            self._imprimir(f"  ⚔️  {p['nombre']} no quiere hablar. ¡Ataca!")
            return

        dialogo = p.get("dialogo", {})
        dialogo_mostrado = False

        for cond in p.get("dialogos_condicionales", []):
            if self._verificar_flags(estado, cond.get("requiere_flags", {})):
                self._imprimir(f"\n  💬 {p['nombre']}:")
                self._imprimir_lento(f"  {cond['texto']}")
                self._activar_flags(estado, cond.get("flags_al_hablar", {}))
                dialogo_mostrado = True
                break

        if not dialogo_mostrado:
            self._imprimir(f"\n  💬 {p['nombre']}:")
            self._imprimir_lento(f"  {dialogo.get('saludo','...')}")

        self._subir_miedo(estado, p.get("miedo_al_hablar", 0))

        quest_data = p.get("quest")
        if quest_data:
            self._procesar_quest(estado, p, quest_data, dialogo)

        self._avanzar_turno(estado)

    def _procesar_quest(self, estado: EstadoJuego, p: dict,
                         quest_data: dict, dialogo: dict):
        q_id        = quest_data["id"]
        completadas = estado.quests.completadas

        if q_id in completadas:
            return

        if quest_data.get("pasos"):
            self._procesar_quest_multistep(estado, p, quest_data, dialogo)
            return

        j       = estado.jugador
        req     = quest_data.get("requiere")
        activas = [q["id"] for q in estado.quests.activas]

        if req and req in j.inventario:
            self._imprimir(f"\n  ✨ {dialogo.get('quest_completa','¡Gracias!')}")
            j.inventario.remove(req)
            self._entregar_recompensa(estado, quest_data)
            completadas.append(q_id)
            estado.quests.activas = [q for q in estado.quests.activas
                                     if q["id"] != q_id]
            self._activar_flags(estado, quest_data.get("flags_al_completar", {}))
        elif q_id not in activas:
            self._imprimir(f"\n  📜 {dialogo.get('amistoso','...')}")
            estado.quests.activas.append({"id": q_id, "paso": 0})

    def _procesar_quest_multistep(self, estado: EstadoJuego, p: dict,
                                   quest_data: dict, dialogo: dict):
        j     = estado.jugador
        q_id  = quest_data["id"]
        pasos = quest_data["pasos"]

        quest_activa = next(
            (q for q in estado.quests.activas if q.get("id") == q_id),
            None
        )
        if not quest_activa:
            self._imprimir(
                f"\n  📜 {pasos[0].get('dialogo_inicio', dialogo.get('amistoso','...'))}"
            )
            estado.quests.activas.append({"id": q_id, "paso": 0})
            return

        paso_num = quest_activa["paso"]
        if paso_num >= len(pasos):
            return

        paso = pasos[paso_num]
        req  = paso.get("requiere")

        if req and req in j.inventario:
            self._imprimir(f"\n  ✨ {paso.get('dialogo_completar','¡Bien hecho!')}")
            j.inventario.remove(req)
            self._entregar_recompensa(estado, paso)
            self._activar_flags(estado, paso.get("flags_al_completar", {}))
            quest_activa["paso"] += 1

            if quest_activa["paso"] >= len(pasos):
                self._imprimir(f"\n  🏆 ¡Misión completada: {q_id}!")
                estado.quests.completadas.append(q_id)
                estado.quests.activas.remove(quest_activa)
                self._activar_flags(estado, quest_data.get("flags_al_completar", {}))
            else:
                sig = pasos[quest_activa["paso"]]
                self._imprimir(f"\n  📜 {sig.get('dialogo_inicio','Continúa...')}")
        else:
            self._imprimir(
                f"\n  📜 {paso.get('dialogo_pendiente', dialogo.get('amistoso','...'))}"
            )

    def _entregar_recompensa(self, estado: EstadoJuego, datos: dict):
        j = estado.jugador
        if (r_item := datos.get("recompensa_item")) and r_item in self.items:
            j.inventario.append(r_item)
            self._imprimir(f"  🎁 Obtuviste: {self.items[r_item]['nombre']}")
        if ((r_h := datos.get("recompensa_hechizo")) and
                r_h in self.hechizos and r_h not in j.hechizos):
            j.hechizos.append(r_h)
            self._imprimir(f"  📖 Aprendiste: {self.hechizos[r_h]['nombre']}")
        if r_oro := datos.get("recompensa_oro", 0):
            j.oro += r_oro
            self._imprimir(f"  💰 Recibiste {r_oro} de oro.")
        if r_exp := datos.get("recompensa_exp", 0):
            j.exp += r_exp
            self._imprimir(f"  ✨ Ganaste {r_exp} EXP.")
            self._revisar_subida_nivel(estado)

    def _mostrar_quests(self, estado: EstadoJuego):
        self._encabezado("Misiones")
        activas     = estado.quests.activas
        completadas = estado.quests.completadas
        if not activas and not completadas:
            self._imprimir("  (Ninguna misión todavía)")
        for q in activas:
            q_id = q["id"]
            paso = q.get("paso", 0)
            p_data = next(
                (pnpc for pnpc in self.personajes.values()
                 if pnpc.get("quest", {}).get("id") == q_id),
                None
            )
            npc_nombre = p_data.get("nombre", "") if p_data else ""
            pasos_data = p_data.get("quest", {}).get("pasos") if p_data else None
            if pasos_data and paso < len(pasos_data):
                desc = pasos_data[paso].get("descripcion", "...")
                npc_txt = f" [{npc_nombre}]" if npc_nombre else ""
                self._imprimir(f"  🔹 {q_id}{npc_txt}  paso {paso+1}/{len(pasos_data)}: {desc}")
            else:
                npc_txt = f" [{npc_nombre}]" if npc_nombre else ""
                self._imprimir(f"  🔹 {q_id}{npc_txt}  — En progreso")
        for q in completadas:
            self._imprimir(f"  ✅ {q}")

    # ══════════════════════════════════════════════════════════════════════════
    # HECHIZOS FUERA DE COMBATE
    # ══════════════════════════════════════════════════════════════════════════

    def _listar_hechizos_libres(self, estado: EstadoJuego):
        j = estado.jugador
        self._imprimir("  📖 Hechizos fuera de combate:")
        for h_id in j.hechizos:
            h = self.hechizos.get(h_id, {})
            if (h.get("tipo") in ("curacion", "buff", "defensa", "intercambio_hp_mana")
                    and j.nivel >= h.get("requiere_nivel", 1)):
                costo = h.get("mana_costo", 0)
                self._imprimir(f"    • {h['nombre']} ({costo}mp) — {h.get('descripcion','')}")

    def _lanzar_hechizo_libre(self, estado: EstadoJuego, nombre_partial: str):
        j = estado.jugador
        encontrado = next(
            (h_id for h_id in j.hechizos
             if nombre_partial.lower() in
                self.hechizos.get(h_id, {}).get("nombre", "").lower()),
            None
        )
        if not encontrado:
            self._imprimir(f"  ❌ No conoces '{nombre_partial}'.")
            return

        h    = self.hechizos[encontrado]
        tipo = h.get("tipo")

        if tipo not in ("curacion", "buff", "defensa", "intercambio_hp_mana"):
            self._imprimir(f"  ❌ {h['nombre']} solo puede usarse en combate.")
            return

        if j.nivel < h.get("requiere_nivel", 1):
            self._imprimir(
                f"  ❌ Necesitas nivel {h['requiere_nivel']} para usar {h['nombre']}."
            )
            return

        efecto = h.get("efecto", {})
        if not self._pagar_costo_hechizo(j, h, efecto):
            return

        self._emitir_sonido(h.get("sonido"))
        self._imprimir(f"\n  ✨ {efecto.get('mensaje_uso','Canalizas magia...')}")
        self._aplicar_efecto_hechizo(estado, h, tipo, efecto, None, None)
        self._avanzar_turno(estado)

    # ══════════════════════════════════════════════════════════════════════════
    # COMBATE
    # ══════════════════════════════════════════════════════════════════════════

    def _atacar_personaje(self, estado: EstadoJuego, nombre_partial: str):
        id_escena = estado.escena
        presentes = self._personajes_en_escena(estado, id_escena)
        encontrado = self._buscar_personaje_parcial(nombre_partial, presentes)

        if not encontrado:
            self._imprimir(f"  ❌ No hay nadie llamado '{nombre_partial}' aquí.")
            return

        self._init_personaje(estado, encontrado)
        p_est = estado.personajes_estado[encontrado]
        p     = self.personajes[encontrado]

        if not p_est["hostil"]:
            if p.get("condicion_hostil") == "atacar":
                p_est["hostil"] = True
                self._imprimir(f"  😤 ¡{p['nombre']} se pone hostil!")
                self._subir_miedo(estado, 10)
            else:
                self._imprimir(f"  😐 {p['nombre']} no reacciona a tu agresión.")
                return

        self._combate(estado, encontrado)

    def _combate(self, estado: EstadoJuego, p_id: str):
        j     = estado.jugador
        p     = self.personajes[p_id]
        p_est = estado.personajes_estado[p_id]

        # Música de combate del enemigo (si tiene) o la de la escena sigue
        sonido_combate = p.get("sonido_combate")
        musica_combate = p.get("musica_combate")
        if musica_combate:
            self.audio.reproducir_musica(musica_combate)
        self._emitir_sonido(sonido_combate)

        self._encabezado(f"⚔️  COMBATE — {p['nombre']}")
        self._imprimir_lento(f"  {p.get('descripcion','')}")
        self._subir_miedo(estado, p.get("miedo_al_combatir", 5))

        turno_combate = 0
        consume_turno = True

        while j.hp > 0 and p_est["hp"] > 0:
            turno_combate += 1
            self._tick_buffs_jugador(j)

            self._imprimir(f"\n  ─── Turno {turno_combate} ───")
            hp_bar_p = _barra(p_est["hp"], p.get("hp_max", p.get("hp", 1)), 15)
            hp_bar_j = _barra(j.hp, j.hp_max, 15)
            self._imprimir(
                f"  {p['nombre']:<22} [{hp_bar_p}] {p_est['hp']}/{p.get('hp_max', p.get('hp', 1))}"
            )
            if p_est.get("buffs"):
                self._imprimir(f"    efectos enemigo: {', '.join(p_est['buffs'])}")
            self._imprimir(
                f"  {j.nombre:<22} [{hp_bar_j}] {j.hp}/{j.hp_max}  "
                f"💧{j.mana}/{j.mana_max}"
            )
            if j.buffs:
                self._imprimir(f"    efectos tuyos: {', '.join(b.nombre for b in j.buffs)}")

            self._imprimir()
            self._imprimir("  [1] Atacar físicamente")
            self._imprimir("  [2] Lanzar hechizo")
            self._imprimir("  [3] Usar ítem           (no consume turno enemigo)")
            self._imprimir("  [4] Intentar huir")

            accion = self._preguntar()
            consume_turno = True

            if accion == "1":
                self._turno_ataque_fisico(j, p, p_est)
            elif accion == "2":
                self._turno_hechizo(estado, p, p_est)
            elif accion == "3":
                self._turno_usar_item_combate(estado)
                consume_turno = False
            elif accion == "4":
                prob = (self.config.get("prob_huir_base", 0.4) +
                        estado.flags.get("suerte_bonus", 0) * 0.005)
                if random.random() < prob:
                    self._imprimir("  🏃 ¡Conseguiste huir!")
                    # Volver a música de la escena
                    musica_escena = self.escenas.get(estado.escena, {}).get("musica")
                    if musica_escena:
                        self.audio.reproducir_musica(musica_escena)
                    return
                self._imprimir("  ❌ ¡No pudiste escapar!")
            else:
                self._imprimir("  ❓ Opción no reconocida.")
                consume_turno = False
                continue

            if consume_turno:
                self._avanzar_turno(estado)

            if consume_turno and p_est["hp"] > 0:
                self._turno_enemigo(j, p, p_est)

            if j.hp <= 0:
                self._sonido_config("muerte")
                raise _SenalMuerte()

        if p_est["hp"] <= 0:
            self._victoria_combate(estado, p_id)
            # Volver a música de la escena tras combate
            musica_escena = self.escenas.get(estado.escena, {}).get("musica")
            if musica_escena:
                self.audio.reproducir_musica(musica_escena)

    def _tick_buffs_jugador(self, j: Jugador):
        activos = []
        for b in j.buffs:
            b.turnos -= 1
            if b.turnos > 0:
                activos.append(b)
            else:
                self._imprimir(f"  ⌛ El efecto '{b.nombre}' terminó.")
        j.buffs = activos

    def _evasion_jugador(self, j: Jugador) -> float:
        base = 0.05
        for b in j.buffs:
            base += b.efecto.get("evasion_bonus", 0)
        return min(base, 0.80)

    # ── Cálculos de daño extraídos para testabilidad ───────────────────────

    def _calcular_daño_fisico(self, j: Jugador, p: dict) -> int:
        return max(1, j.ataque + random.randint(0, 5) - p["defensa"])

    def _calcular_daño_magico(self, efecto: dict, bonus_magia: int) -> int:
        base = efecto.get("daño_base", 10) + bonus_magia
        var  = efecto.get("daño_var", 5)
        return max(1, base + random.randint(0, var))

    def _bonus_magia_jugador(self, j: Jugador) -> int:
        acc = j.equipo.accesorio
        return (self.items.get(acc, {}).get("stats", {}).get("magia_bonus", 0)
                if acc else 0)

    # ── Turnos de combate ──────────────────────────────────────────────────

    def _turno_ataque_fisico(self, j: Jugador, p: dict, p_est: dict):
        if random.random() < 0.08:
            self._imprimir(f"  💨 {p['nombre']} esquiva tu ataque.")
            return
        daño = self._calcular_daño_fisico(j, p)
        p_est["hp"] = max(0, p_est["hp"] - daño)
        self._imprimir(f"  ⚔️  Atacas a {p['nombre']} causando {daño} de daño.")

    def _turno_hechizo(self, estado: EstadoJuego, p: dict, p_est: dict):
        j = estado.jugador
        hechizos = [
            h_id for h_id in j.hechizos
            if j.nivel >= self.hechizos.get(h_id, {}).get("requiere_nivel", 1)
        ]
        if not hechizos:
            self._imprimir("  ❌ No conoces ningún hechizo.")
            return

        self._imprimir("\n  📖 Hechizos disponibles:")
        for idx, h_id in enumerate(hechizos, 1):
            h = self.hechizos[h_id]
            costo = h.get("mana_costo", 0)
            self._imprimir(f"    [{idx}] {h['nombre']} ({costo}mp) — {h.get('descripcion','')}")
        self._imprimir("    [0] Cancelar")

        elec = self._preguntar()
        if not elec.isdigit() or int(elec) == 0:
            return
        idx = int(elec) - 1
        if not (0 <= idx < len(hechizos)):
            return

        h_id   = hechizos[idx]
        h      = self.hechizos[h_id]
        tipo   = h.get("tipo")
        efecto = h.get("efecto", {})

        if not self._pagar_costo_hechizo(j, h, efecto):
            return

        self._emitir_sonido(h.get("sonido"))
        self._imprimir(f"\n  ✨ {efecto.get('mensaje_uso','Canalizas magia...')}")
        self._aplicar_efecto_hechizo(estado, h, tipo, efecto, p, p_est)

    def _pagar_costo_hechizo(self, j: Jugador, h: dict, efecto: dict) -> bool:
        costo = h.get("mana_costo", 0)

        if h.get("tipo") == "intercambio_hp_mana":
            hp_costo = efecto.get("hp_costo", 0)
            if j.hp <= hp_costo:
                self._imprimir("  ❌ No tienes suficiente HP.")
                return False
            mana_ganado = efecto.get("mana_ganado", 0)
            j.hp   = max(1, j.hp - hp_costo)
            j.mana = min(j.mana + mana_ganado, j.mana_max)
            self._imprimir(
                f"  🔄 Sacrificas {hp_costo} HP y recuperas {mana_ganado} de maná."
            )
            return True

        if j.mana < costo:
            self._imprimir(f"  ❌ Maná insuficiente ({costo} necesario, {j.mana} disponible).")
            return False
        j.mana -= costo
        return True

    def _aplicar_efecto_hechizo(self, estado: EstadoJuego, h: dict, tipo: str,
                                  efecto: dict, p: dict | None, p_est: dict | None):
        j = estado.jugador
        bonus_magia = self._bonus_magia_jugador(j)

        if tipo == "ataque":
            if not p or not p_est:
                return
            golpes = efecto.get("golpes", 1)
            for _ in range(golpes):
                daño = self._calcular_daño_magico(efecto, bonus_magia)
                p_est["hp"] = max(0, p_est["hp"] - daño)
                self._imprimir(f"  🔥 Causas {daño} de daño mágico a {p['nombre']}.")

        elif tipo == "curacion":
            recuperado = j.ganar_hp(efecto.get("curacion_base", 20) + bonus_magia)
            self._imprimir(f"  💚 Recuperas {recuperado} HP.")

        elif tipo == "buff":
            buff_data = efecto.get("buff", {})
            b = Buff(
                nombre=buff_data.get("nombre", h["nombre"]),
                id=buff_data.get("id", h.get("id", "buff")),
                turnos=buff_data.get("turnos", 3),
                efecto=buff_data.get("efecto", {}),
            )
            j.buffs.append(b)
            self._imprimir(f"  ✨ {b.nombre} activado por {b.turnos} turno(s).")

        elif tipo == "defensa":
            buff_data = efecto.get("buff", {})
            b = Buff(
                nombre=buff_data.get("nombre", "Escudo Mágico"),
                id=buff_data.get("id", "escudo_magico"),
                turnos=buff_data.get("turnos", 2),
                efecto=buff_data,
            )
            j.buffs.append(b)
            absorcion = buff_data.get("absorcion", 0)
            self._imprimir(f"  🛡️  {b.nombre} (absorbe {absorcion} daño) — {b.turnos} turno(s).")

        elif tipo == "debuff":
            if p_est is not None:
                estado_debuff = efecto.get("estado", "maldito")
                for _ in range(efecto.get("turnos", 1)):
                    p_est["buffs"].append(estado_debuff)
                msg = (efecto.get("mensaje", "")
                       .replace("{objetivo}", p["nombre"] if p else ""))
                self._imprimir(f"  🌑 {msg}")

        elif tipo == "drenar":
            if not p or not p_est:
                return
            daño = self._calcular_daño_magico(efecto, bonus_magia)
            p_est["hp"] = max(0, p_est["hp"] - daño)
            recuperado  = j.ganar_hp(int(daño * efecto.get("absorcion_pct", 0.5)))
            self._imprimir(
                f"  🩸 Drenas {daño} HP de {p['nombre']} y recuperas {recuperado}."
            )

        elif tipo == "intercambio_hp_mana":
            pass  # gestionado en _pagar_costo_hechizo

    def _turno_usar_item_combate(self, estado: EstadoJuego):
        j = estado.jugador
        usables = [
            i for i in j.inventario
            if self.items.get(i, {}).get("usable") and
               self.items[i].get("efecto", {}).get("tipo") in
               ("curar", "mana", "curar_total")
        ]
        if not usables:
            self._imprimir("  ❌ No tienes ítems usables ahora.")
            return
        self._imprimir("\n  🎒 Ítems usables:")
        for idx, i_id in enumerate(usables, 1):
            item = self.items[i_id]
            self._imprimir(f"    [{idx}] {item['nombre']} — {item['descripcion']}")
        self._imprimir("    [0] Cancelar")
        elec = self._preguntar()
        if elec.isdigit() and 1 <= int(elec) <= len(usables):
            self._usar_item(estado,
                            self.items[usables[int(elec)-1]]["nombre"],
                            en_combate=True)

    def _turno_enemigo(self, j: Jugador, p: dict, p_est: dict):
        if "congelado" in p_est.get("buffs", []):
            self._imprimir(f"  ❄️  {p['nombre']} está congelado y no puede actuar.")
            p_est["buffs"].remove("congelado")
            return

        ataque_base = p["ataque"]
        if "maldito" in p_est.get("buffs", []):
            ataque_base = int(ataque_base * 0.7)
            p_est["buffs"].remove("maldito")

        if random.random() < self._evasion_jugador(j):
            self._imprimir(f"  💨 Esquivas el ataque de {p['nombre']}.")
            return

        daño = max(1, ataque_base + random.randint(0, 4) - j.defensa)

        # Absorción de daño: cualquier buff con absorcion > 0 actúa como escudo
        for b in j.buffs:
            absorcion = b.efecto.get("absorcion", 0)
            if absorcion > 0:
                absorbido = min(daño, absorcion)
                daño -= absorbido
                if absorbido > 0:
                    self._imprimir(f"  🛡️  {b.nombre} absorbe {absorbido} de daño.")
                break

        j.recibir_daño(daño)
        dialogo = p.get("dialogo", {})
        if p_est["hp"] < p.get("hp_max", p.get("hp", 1)) * 0.3 and "herido" in dialogo:
            self._imprimir(f"  💬 {p['nombre']}: {dialogo['herido']}")
        self._imprimir(f"  🦇 {p['nombre']} te ataca causando {daño} de daño.")

    def _victoria_combate(self, estado: EstadoJuego, p_id: str):
        p     = self.personajes[p_id]
        p_est = estado.personajes_estado[p_id]
        p_est["muerto"] = True
        p_est["hostil"] = False

        self._emitir_sonido(p.get("sonido_muerte"))
        self._sonido_config("victoria")

        exp = p.get("exp", 0)
        self._imprimir(f"\n  🏆 ¡Derrotaste a {p['nombre']}!")
        self._imprimir(f"  ✨ +{exp} EXP")
        estado.jugador.exp += exp
        self._revisar_subida_nivel(estado)

        if not p_est.get("drops_dados") and p.get("drops"):
            for drop_id in p["drops"]:
                estado.jugador.inventario.append(drop_id)
                nombre_drop = self.items.get(drop_id, {}).get("nombre", drop_id)
                self._imprimir(f"  📦 Obtuviste: {nombre_drop}")
            p_est["drops_dados"] = True

        self._activar_flags(estado, p.get("flags_al_morir", {}))
        estado.jugador.miedo = max(0, estado.jugador.miedo - 15)
        self._pausa()

    def _revisar_subida_nivel(self, estado: EstadoJuego):
        j = estado.jugador
        while j.exp >= j.exp_para_subir:
            j.exp           -= j.exp_para_subir
            j.nivel         += 1
            j.hp_max        += 10
            j.hp_max_base   += 10
            j.mana_max      += 8
            j.mana_max_base += 8
            j.ataque_base   += 2
            j.defensa       += 1
            j.hp             = j.hp_max
            j.mana           = j.mana_max
            j.exp_para_subir = int(j.exp_para_subir * 1.5)

            # Recalcular ataque desde la base + bonus del arma equipada
            arma_id = j.equipo.arma
            if arma_id:
                arma_stats = self.items.get(arma_id, {}).get("stats", {})
                j.ataque = j.ataque_base + arma_stats.get("daño_base", 0)
            else:
                j.ataque = j.ataque_base

            self._sonido_config("nivel_up")
            self._imprimir(f"\n  🌟 ¡NIVEL {j.nivel}! HP y Maná restaurados.")
            for h_id, h in self.hechizos.items():
                if (h.get("aprendido_por_defecto") and
                        h_id not in j.hechizos and
                        j.nivel >= h.get("requiere_nivel", 1)):
                    j.hechizos.append(h_id)
                    self._imprimir(f"  📖 ¡Aprendiste: {h['nombre']}!")

    def _pantalla_muerte(self, estado: EstadoJuego) -> bool:
        self._limpiar()
        self._separador("★")
        self._imprimir("\n  💀  HAS MUERTO  💀")
        self._imprimir("\n  El mundo reclama otra alma...")
        self._separador("★")
        self._imprimir("\n  [1] Cargar partida guardada")
        self._imprimir("  [2] Volver al menú principal")
        opc = self._preguntar()
        if opc == "1":
            self._imprimir("\n  Partidas disponibles:")
            nombres = self._listar_partidas()
            if nombres:
                n   = self._preguntar("  Nombre de partida: ") or "partida1"
                est = self._cargar_partida(n)
                if est:
                    estado.__dict__.update(est.__dict__)
                    self._describir_escena(estado)
                    return True
        return False

    # ══════════════════════════════════════════════════════════════════════════
    # TIENDA
    # ══════════════════════════════════════════════════════════════════════════

    def _comprar_item(self, estado: EstadoJuego, nombre_partial: str):
        id_escena = estado.escena
        presentes = self._personajes_en_escena(estado, id_escena)
        vendedor  = next(
            (p_id for p_id in presentes
             if "tienda" in self.personajes.get(p_id, {})),
            None
        )
        if not vendedor:
            self._imprimir("  ❌ No hay ningún vendedor aquí.")
            return

        tienda = self.personajes[vendedor]["tienda"]
        j      = estado.jugador

        if not nombre_partial:
            self._imprimir(f"\n  🛒 Tienda de {self.personajes[vendedor]['nombre']}:")
            for entrada in tienda:
                item = self.items.get(entrada["item"], {})
                self._imprimir(f"    • {item.get('nombre','?'):<28} {entrada['precio']} oro")
            return

        entrada = next(
            (e for e in tienda
             if nombre_partial.lower() in
                self.items.get(e["item"], {}).get("nombre", "").lower()),
            None
        )
        if not entrada:
            self._imprimir(f"  ❌ El vendedor no tiene '{nombre_partial}'.")
            return

        item   = self.items[entrada["item"]]
        precio = entrada["precio"]
        if j.oro < precio:
            self._imprimir(f"  ❌ No tienes suficiente oro. "
                           f"({precio} necesario, {j.oro} disponible)")
            return

        peso_max    = self.config["peso_max_inventario"]
        peso_actual = self._peso_inventario(estado)
        if peso_actual + item.get("peso", 0) > peso_max:
            self._imprimir(f"  ❌ Demasiado peso para llevar {item['nombre']}.")
            return

        j.oro -= precio
        j.inventario.append(entrada["item"])
        self._sonido_config("compra")
        self._imprimir(f"  ✅ Compraste {item['nombre']} por {precio} oro. "
                       f"Te quedan {j.oro} oro.")

    # ══════════════════════════════════════════════════════════════════════════
    # GUARDADO Y CARGA
    # ══════════════════════════════════════════════════════════════════════════

    def _guardar_partida(self, estado: EstadoJuego, nombre: str = "partida1"):
        os.makedirs(self.saves_dir, exist_ok=True)
        path = os.path.join(self.saves_dir, f"{nombre}.json")
        try:
            datos = estado.asdict()
            datos["_guardado_en"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
            if nombre != "autosave":
                self._sonido_config("guardar")
                self._imprimir(f"  💾 Partida guardada como '{nombre}'.")
        except OSError as e:
            self._imprimir(f"  ❌ Error al guardar: {e}")

    def _cargar_partida(self, nombre: str = "partida1") -> EstadoJuego | None:
        path = os.path.join(self.saves_dir, f"{nombre}.json")
        if not os.path.exists(path):
            self._imprimir(f"  ❌ No existe la partida '{nombre}'.")
            return None
        try:
            with open(path, encoding="utf-8") as f:
                datos = json.load(f)
            slots_config = self.config.get("slots_equipo", ["arma", "accesorio"])
            return EstadoJuego.desde_dict(datos, slots_config)
        except (json.JSONDecodeError, KeyError, OSError) as e:
            self._imprimir(f"  ❌ Error al cargar la partida: {e}")
            return None

    def _listar_partidas(self) -> list[str]:
        saves = glob.glob(os.path.join(self.saves_dir, "*.json"))
        saves = [s for s in saves if "autosave" not in s]
        if not saves:
            self._imprimir("  (No hay partidas guardadas)")
            return []
        nombres = sorted(os.path.splitext(os.path.basename(s))[0] for s in saves)
        for n in nombres:
            path = os.path.join(self.saves_dir, f"{n}.json")
            try:
                with open(path, encoding="utf-8") as f:
                    datos = json.load(f)
                ts      = datos.get("_guardado_en", "")
                jugador = datos.get("jugador", {}).get("nombre", "?")
                nivel   = datos.get("jugador", {}).get("nivel", 1)
                turno   = datos.get("turno", 0)
                info    = f"  • {n:<20} {jugador} Nv{nivel} T{turno}"
                if ts:
                    info += f"  [{ts}]"
                self._imprimir(info)
            except Exception:
                self._imprimir(f"  • {n}")
        return nombres

    # ══════════════════════════════════════════════════════════════════════════
    # DEBUG
    # ══════════════════════════════════════════════════════════════════════════

    def _comando_debug(self, estado: EstadoJuego, args: str):
        if args == "flags":
            self._imprimir(f"  Flags: {estado.flags}")
        elif args == "turno":
            self._imprimir(f"  Turno: {estado.turno}  Ciclo: {estado.ciclo}")
        elif args == "final":
            fid = self._detectar_final(estado)
            self._imprimir(f"  Final detectado: {fid or 'ninguno'}")
        elif args == "estado":
            import pprint
            pprint.pprint(estado.asdict())
        elif args == "inventario":
            self._imprimir(f"  Inventario: {estado.jugador.inventario}")
        elif args == "config":
            import pprint
            pprint.pprint(self.config)
        elif args == "audio":
            self._imprimir(f"  Audio disponible: {self.audio.disponible}")
            self._imprimir(f"  Música actual: {getattr(self.audio, '_musica_actual', 'N/A')}")
        elif args.startswith("flag "):
            partes2 = args.split()
            if len(partes2) >= 3:
                k, v = partes2[1], partes2[2]
                val  = True if v == "true" else (False if v == "false" else v)
                self._activar_flags(estado, {k: val})
                self._imprimir(f"  Flag '{k}' = {val}")
        elif args.startswith("give "):
            item_id = args.split(None, 1)[1]
            if item_id not in self.items:
                self._imprimir(f"  Item '{item_id}' no existe.")
                return
            item        = self.items[item_id]
            peso_max    = self.config["peso_max_inventario"]
            peso_actual = self._peso_inventario(estado)
            peso_item   = item.get("peso", 0)
            if peso_item < PESO_INTRANSPORTABLE and peso_actual + peso_item > peso_max:
                resp = self._preguntar(
                    f"  ⚠️  Excede el límite de peso. ¿Añadir igualmente? [s/n]: "
                )
                if resp.lower() != "s":
                    return
            estado.jugador.inventario.append(item_id)
            self._imprimir(f"  Añadido: {item['nombre']}")
        elif args.startswith("goto "):
            escena_id = args.split(None, 1)[1]
            if escena_id in self.escenas:
                estado.escena = escena_id
                self._describir_escena(estado)
            else:
                self._imprimir(f"  Escena '{escena_id}' no existe.")
        elif args.startswith("heal"):
            estado.jugador.hp   = estado.jugador.hp_max
            estado.jugador.mana = estado.jugador.mana_max
            self._imprimir("  HP y Maná restaurados al máximo.")
        elif args.startswith("oro "):
            try:
                cantidad = int(args.split()[1])
                estado.jugador.oro += cantidad
                self._imprimir(f"  Oro: {estado.jugador.oro}")
            except (ValueError, IndexError):
                self._imprimir("  Uso: debug oro <cantidad>")
        elif args.startswith("sonido "):
            ruta = args.split(None, 1)[1]
            self._emitir_sonido(ruta)
            self._imprimir(f"  🔊 Reproduciendo: {ruta}")
        elif args.startswith("musica "):
            ruta = args.split(None, 1)[1]
            self.audio.reproducir_musica(ruta)
            self._imprimir(f"  🎵 Música: {ruta}")
        else:
            self._imprimir("  debug flags | turno | final | estado | inventario | config | audio")
            self._imprimir("  debug flag <k> <v> | give <item_id> | goto <escena_id>")
            self._imprimir("  debug heal | debug oro <cantidad>")
            self._imprimir("  debug sonido <ruta> | debug musica <ruta>")

    # ══════════════════════════════════════════════════════════════════════════
    # AYUDA
    # ══════════════════════════════════════════════════════════════════════════

    def _mostrar_ayuda(self):
        self._encabezado("Comandos disponibles")
        cmds = [
            ("Mover",        "norte/sur/este/oeste  · n/s/e/o  · ir norte"),
            ("Mirar",        "mirar  (sin args: redescribe la escena)"),
            ("Mirar NPC",    "mirar [personaje]  — describe sin hablar"),
            ("Examinar",     "examinar [objeto]  — detalle sin tomar"),
            ("Inventario",   "inventario  (o: inv, i)"),
            ("Tomar",        "tomar [objeto]"),
            ("Dejar",        "dejar [objeto]  — desequipa si está equipado"),
            ("Usar",         "usar [objeto]"),
            ("Equipar",      "equipar [objeto]"),
            ("Desequipar",   "desequipar [objeto]"),
            ("Hechizo",      "lanzar [nombre]  — fuera de combate"),
            ("Hablar",       "hablar [personaje]"),
            ("Atacar",       "atacar [personaje]"),
            ("Comprar",      "comprar / comprar [objeto]  — en tiendas"),
            ("Estado",       "estado  — stats, buffs, equipo"),
            ("Misiones",     "quests  (o: q)"),
            ("Audio",        "audio [musica|efectos <vol>] | [on|off]"),
            ("Guardar",      "guardar [nombre]"),
            ("Cargar",       "cargar [nombre]"),
            ("Salir",        "salir  — vuelve al menú (ofrece guardar)"),
        ]
        for titulo, desc in cmds:
            self._imprimir(f"  {titulo:<14} → {desc}")

        if self._comandos_extra:
            self._imprimir()
            self._imprimir("  Comandos adicionales:")
            for verbos, _ in self._comandos_extra:
                self._imprimir(f"  {verbos[0]:<14} → comando personalizado")


# ─── UTILIDADES ───────────────────────────────────────────────────────────────
def _barra(actual: int, maximo: int, largo: int = 20,
           lleno: str = "█", vacio: str = "░") -> str:
    if maximo <= 0:
        return vacio * largo
    relleno = int((actual / maximo) * largo)
    return lleno * relleno + vacio * (largo - relleno)


def _barra_miedo(valor: int) -> str:
    segmentos = int((valor / 100) * 15)
    if valor >= 75:   icono = "😰"
    elif valor >= 50: icono = "😨"
    elif valor >= 25: icono = "😟"
    else:             icono = "😐"
    return f"{'▓' * segmentos}{'░' * (15 - segmentos)} {valor}/100 {icono}"


# ─── PUNTO DE ENTRADA ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    Motor().ejecutar()
