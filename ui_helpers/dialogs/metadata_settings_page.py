"""Página «Metadatos» de la ventana de opciones: escribir los cambios también en los
archivos y los avisos «Edición múltiple» y «Metadatos modificados».

La crea 'SettingsDialog' ('settings_dialog.py', en 'PAGES'); hereda de 'SettingsPage'
('settings_page.py').

1.0.0 Primera versión (30/11/2026; docs/PENDIENTE.md, GEN 23.1): sacada tal cual de
      'settings_dialog.py'; su historia anterior, en la de ese archivo (hasta la 1.9.1).
"""

__version__ = "1.0.0"
__all__ = ["MetadataPage"]

# Librerías estándar
from typing import Any

# Librerías de terceros (Qt)
from qtpy.QtWidgets import QCheckBox, QWidget

# Módulos del proyecto
from config.app_constants import (
    SETTING_CONFIRM_MULTI_EDIT,
    SETTING_CONFIRM_UNAPPLIED_EDIT,
    SETTING_WRITE_USER_DATA_TO_FILES,
    AppIcons,
)
from ui_helpers.dialogs.settings_page import SettingsPage


class MetadataPage(SettingsPage):
    """Sección "Metadatos": guardar los cambios también en los archivos y preguntar antes de
    poner el mismo metadato a varios archivos que lo tienen distinto."""

    title = "Metadatos"
    icon = AppIcons.LIB_IMAGE

    def __init__(self, config: Any, context: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(config, context, parent)

        self.check_write_files = QCheckBox("Escribir los cambios en los archivos")
        self.body.addWidget(self.check_write_files)
        self.body.addWidget(
            self.make_help_label(
                "La valoración, la marca, la etiqueta de color, las palabras clave y los "
                "metadatos editados en el inspector (título, pie, ubicación...) se guardan "
                "también fuera del catálogo, para no perderlos si hay que volver a crearlo:"
                "<ul>"
                "<li><b>JPEG, TIFF, PNG, WebP, DNG, HEIC</b>: dentro del propio archivo (XMP), "
                "como Lightroom.</li>"
                "<li><b>RAW</b> (CR2, CR3, NEF, ARW...): en un archivo <i>.xmp</i> junto "
                "al original.</li>"
                "<li><b>Vídeo, audio, libros...</b>: en un único archivo oculto por carpeta "
                "(<i>.arca.json</i>).</li>"
                "</ul>"
                "Solo se modifican esas etiquetas; la imagen y el resto de metadatos no se tocan. "
                "Si se desactiva, los cambios quedan en el catálogo y se escribirán al "
                "volver a activarla."
            )
        )

        self.check_confirm_multi_edit = QCheckBox(
            "Preguntar antes de cambiar varios archivos con valores distintos"
        )
        self.body.addWidget(self.check_confirm_multi_edit)
        self.body.addWidget(
            self.make_help_label(
                "Al editar en el inspector un metadato (título, pie, ubicación...) de varios "
                "archivos que lo tienen distinto (<i>Varios</i>), se pide confirmación antes "
                "de poner a todos el mismo valor. Es el aviso <b>Edición múltiple</b>: su "
                "casilla <i>No volver a mostrar</i> desactiva esta opción."
            )
        )

        # El aviso «Metadatos modificados» (GEN 22; textos del autor)
        self.check_confirm_unapplied_edit = QCheckBox(
            "Preguntar antes de guardar metadatos modificados al salir del editor"
        )
        self.body.addWidget(self.check_confirm_unapplied_edit)
        self.body.addWidget(
            self.make_help_label(
                "Si se modifica un metadato en el editor y, sin pulsar Intro ni Tab, se hace "
                "clic fuera de él (en otra tarjeta, en la barra, en el mapa...), se pregunta si "
                "se guarda el cambio."
            )
        )

    def load(self) -> None:
        self._load_bool(SETTING_WRITE_USER_DATA_TO_FILES, self.check_write_files, True)
        self._load_bool(SETTING_CONFIRM_MULTI_EDIT, self.check_confirm_multi_edit, True)
        self._load_bool(
            SETTING_CONFIRM_UNAPPLIED_EDIT, self.check_confirm_unapplied_edit, True
        )

    def save(self) -> set[str]:
        changed = self._save_bool(SETTING_WRITE_USER_DATA_TO_FILES, self.check_write_files)
        changed |= self._save_bool(SETTING_CONFIRM_MULTI_EDIT, self.check_confirm_multi_edit)
        changed |= self._save_bool(
            SETTING_CONFIRM_UNAPPLIED_EDIT, self.check_confirm_unapplied_edit
        )
        return changed
