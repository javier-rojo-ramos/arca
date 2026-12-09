"""Etiqueta de una línea que recorta su texto con '…' cuando no cabe.

QLabel no recorta: si el texto es largo, ensancha el panel o se sale. Esta etiqueta guarda
el texto completo y, cada vez que cambia de ancho, muestra la parte que cabe:

    - Qt.TextElideMode.ElideRight   'Fotos y vídeos perso…'   (por defecto)
    - Qt.TextElideMode.ElideLeft    '…\\Fotos & Videos\\2024'  (rutas: se ve el final)
    - Qt.TextElideMode.ElideMiddle  'IMG_20240601…_0001.jpg'

Si se recorta y no hay un texto emergente propio, el emergente muestra el texto completo.
Con uno propio, se ve solo el propio; con 'set_full_text_first()', si se recorta, primero el
texto completo y debajo el propio (las pistas de la sección «Vídeo» del inspector: la línea
entera y si es la predeterminada).

Uso:
    label = ElidedLabel(parent, mode=Qt.TextElideMode.ElideLeft)
    label.set_full_text(r"D:\\Fotos\\2024\\Viaje")
    label.set_full_text_first()      # opcional: el texto completo, también con emergente propio

1.1.0 'set_full_text_first': recortado, el emergente lleva delante el texto completo aunque
      haya uno propio (VID 3.1a). Sin llamarlo, como antes.
1.0.1 Fuera 'full_text', sin uso (docs/AUDITORIA.md, AUD 6.1).
"""

__version__ = "1.1.0"
__all__ = ["ElidedLabel"]

# Librerías de terceros (Qt)
from qtpy.QtCore import QSize, Qt
from qtpy.QtWidgets import QLabel, QSizePolicy, QWidget


class ElidedLabel(QLabel):
    """QLabel de una línea que recorta el texto al ancho disponible (ver el módulo)."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        mode: Qt.TextElideMode = Qt.TextElideMode.ElideRight,
    ) -> None:
        super().__init__(parent)
        self._full_text = ""
        self._mode = mode
        self._own_tooltip = ""  # el que se pone desde fuera (manda sobre el automático)
        # Recortado, el texto completo delante del emergente propio ('set_full_text_first')
        self._full_text_first = False
        # Puede encoger hasta casi nada: el ancho lo decide el panel, no el texto
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(10)
        self.setTextFormat(Qt.TextFormat.PlainText)

    # -------------------------------------------------------------------------
    # API pública
    # -------------------------------------------------------------------------

    def set_full_text(self, text: str, tooltip: str = "") -> None:
        """Cambia el texto (completo) y, opcionalmente, el texto emergente propio."""
        self._full_text = text
        self._own_tooltip = tooltip
        self._update_elided()

    def set_full_text_first(self, enabled: bool = True) -> None:
        """Si el texto se recorta y hay un emergente propio, el emergente enseña primero el
        texto completo y debajo el propio (sin llamarlo, solo el propio)."""
        self._full_text_first = enabled
        self._update_elided()

    # -------------------------------------------------------------------------
    # Qt
    # -------------------------------------------------------------------------

    def resizeEvent(self, event) -> None:  # nombre de Qt
        super().resizeEvent(event)
        self._update_elided()

    def minimumSizeHint(self) -> QSize:  # nombre de Qt
        # Solo el alto: a lo ancho puede encoger (el texto se recorta)
        hint = super().minimumSizeHint()
        return QSize(10, hint.height())

    # -------------------------------------------------------------------------
    # Interno
    # -------------------------------------------------------------------------

    def _update_elided(self) -> None:
        """Muestra la parte del texto que cabe y ajusta el texto emergente."""
        available = max(0, self.contentsRect().width())
        shown = self.fontMetrics().elidedText(self._full_text, self._mode, available)
        super().setText(shown)
        elided = shown != self._full_text
        if self._own_tooltip:
            if elided and self._full_text_first:
                self.setToolTip(f"{self._full_text}\n{self._own_tooltip}")
            else:
                self.setToolTip(self._own_tooltip)
        else:
            self.setToolTip(self._full_text if elided else "")
