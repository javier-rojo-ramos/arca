"""Candado de un catálogo abierto: que no lo abran dos instancias del programa (AUD 2.1).

Este módulo NO depende de Qt. Mientras un catálogo está abierto, la instancia que lo abrió
tiene bloqueado el archivo 'catalogo.lock' de su carpeta con el bloqueo del sistema
('msvcrt.locking' en Windows, 'fcntl.flock' en macOS y Linux). Otra instancia que intente
abrirlo no puede bloquearlo, y 'catalog_opener.open_catalog' no lo abre:

    lock = CatalogLock(catalog_directory)
    if not lock.acquire():          # False: lo tiene otra instancia
        ...
    lock.release()                  # al cerrar el catálogo ('CatalogDatabaseManager.shutdown')

Por qué el bloqueo del sistema y no «que exista el archivo»: el sistema lo suelta solo al
terminar el proceso, también si la aplicación se cierra mal o se cuelga y se mata; un
archivo que bastara con que existiera se quedaría tras un cierre inesperado y habría que
borrarlo a mano. Por lo mismo, el archivo NO se borra al soltarlo (vacío, no molesta):
borrarlo dejaría un hueco en el que dos instancias podrían bloquear archivos distintos con
el mismo nombre.

Dentro de una misma instancia tampoco se puede coger dos veces (cada 'CatalogLock' abre su
propio descriptor): para volver a abrir el catálogo abierto, habría que soltarlo antes.

1.0.0 Primera versión (03/12/2026; docs/AUDITORIA.md, AUD 2.1).

Prueba rápida (desde la raíz del proyecto; lanza un segundo proceso que coge el candado):
    python -m core.catalog.catalog_lock
"""

__version__ = "1.0.0"
__all__ = ["LOCK_FILENAME", "CatalogLock"]

# Librerías estándar
import errno
import os
import sys
from pathlib import Path

# Librerías de terceros
from loguru import logger

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

# El archivo del candado, en la carpeta del catálogo (junto a 'catalogo.db')
LOCK_FILENAME = "catalogo.lock"

# Errores con los que el sistema dice «lo tiene otro»: en Windows, EACCES
# ('msvcrt.locking'); en macOS y Linux, EWOULDBLOCK, que es EAGAIN ('fcntl.flock')
_BUSY_ERRNOS = frozenset({errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK})


class CatalogLock:
    """El candado de la carpeta de un catálogo (ver el docstring del archivo)."""

    def __init__(self, catalog_directory: str | Path) -> None:
        """Prepara el candado (todavía no toca el disco).

        Args:
            catalog_directory: Carpeta del catálogo (la que contiene 'catalogo.db').
        """
        self.path = Path(catalog_directory) / LOCK_FILENAME
        self._fd: int | None = None

    @property
    def is_held(self) -> bool:
        """True mientras esta instancia tiene el candado."""
        return self._fd is not None

    def acquire(self) -> bool:
        """Coge el candado, sin esperar.

        Returns:
            True si ya es de este objeto (o lo era); False si lo tiene otra instancia.

        Raises:
            OSError: Si no se puede crear o abrir el archivo (la carpeta no existe, sin
                permiso para escribir en ella...).
        """
        if self._fd is not None:
            return True
        # 'os.open' crea el descriptor sin heredar (PEP 446): un programa lanzado desde la
        # aplicación (ExifTool) no se queda con el candado
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            _lock(fd)
        except OSError as error:
            os.close(fd)
            if error.errno in _BUSY_ERRNOS:
                return False
            raise
        self._fd = fd
        return True

    def release(self) -> None:
        """Suelta el candado (si no lo tiene, no hace nada). El archivo se queda."""
        if self._fd is None:
            return
        fd, self._fd = self._fd, None
        try:
            _unlock(fd)
        except OSError as error:
            # Al cerrar el descriptor, el sistema lo suelta igualmente
            logger.warning(f"No se pudo soltar el candado del catálogo «{self.path}»: {error}")
        finally:
            os.close(fd)


def _lock(fd: int) -> None:
    """Bloquea el archivo sin esperar (OSError si lo tiene otro)."""
    if sys.platform == "win32":
        # Bloquea el primer byte (desde la posición actual, la 0: el descriptor es nuevo)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(fd: int) -> None:
    """Suelta el bloqueo de '_lock'."""
    if sys.platform == "win32":
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_UN)


if __name__ == "__main__":
    # Autoprueba en una carpeta temporal; un segundo proceso hace de «otra instancia».
    # Desde la raíz del proyecto:  python -m core.catalog.catalog_lock
    import subprocess
    import tempfile
    import time

    # El hijo coge el candado, lo dice y espera a que lo maten
    child_code = (
        "import sys, time\n"
        "from core.catalog.catalog_lock import CatalogLock\n"
        "assert CatalogLock(sys.argv[1]).acquire()\n"
        "print('con candado', flush=True)\n"
        "time.sleep(60)\n"
    )
    project_root = Path(__file__).resolve().parents[2]

    with tempfile.TemporaryDirectory(prefix="arca_catalog_lock_") as tmp:
        folder = Path(tmp)

        # 1. Se coge y se suelta; el archivo, vacío, se queda
        first = CatalogLock(folder)
        assert first.acquire() and first.is_held
        assert first.acquire()  # ya era suyo
        assert first.path.is_file() and first.path.stat().st_size == 0

        # 2. Otro candado de la misma carpeta (también en esta instancia) no lo coge
        #    hasta que el primero lo suelta
        second = CatalogLock(folder)
        assert not second.acquire() and not second.is_held
        first.release()
        assert not first.is_held and first.path.is_file()
        first.release()  # soltarlo otra vez no hace nada
        assert second.acquire()
        second.release()
        print("1. Un candado por carpeta: el segundo espera a que el primero lo suelte")

        # 3. Otra instancia (un proceso aparte) con el candado: aquí no se coge; al morir
        #    de golpe (sin soltarlo), el sistema lo suelta
        child = subprocess.Popen(
            [sys.executable, "-c", child_code, str(folder)],
            cwd=project_root, stdout=subprocess.PIPE, text=True,
        )  # fmt: skip
        try:
            assert child.stdout is not None
            assert child.stdout.readline().strip() == "con candado"
            here = CatalogLock(folder)
            assert not here.acquire()
        finally:
            child.kill()
            child.wait()
        deadline = time.monotonic() + 5
        while not here.acquire() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert here.is_held, "el sistema debía soltar el candado del proceso muerto"
        here.release()
        print("2. Otra instancia lo tiene: no se coge; al morir sin soltarlo, queda libre")

        # 4. Una carpeta que no existe: OSError (no es «lo tiene otro»)
        try:
            CatalogLock(folder / "no existe").acquire()
        except OSError:
            pass
        else:
            raise AssertionError("debía fallar: la carpeta no existe")
        print("3. Carpeta que no existe: error, no «abierto en otra instancia»")

    print("Autoprueba finalizada correctamente.")
