"""Roles de datos personalizados que comparten el modelo de la cuadrícula y su delegado.

El modelo ('MediaGridModel') y el delegado ('ThumbnailsDelegate') se hablan solo a través
de estos roles, de modo que ninguno de los dos necesita conocer al otro.

Los dos primeros ('ROLE_RATING' y 'ROLE_FLAGGED') mantienen los valores que tenían en el
prototipo ('core/workers/thumbnail_worker.py').

1.9.0 'ROLE_GROUP_COUNT': la segunda insignia de un grupo, a la derecha de la primera (en
      una obra con varias versiones o partes, cuántas son: «2»).
1.8.0 'ROLE_TITLE_KEEP': lo que no se recorta de un título (el episodio; VID 3.4c).
1.7.0 'ROLE_IS_TITLE': el nombre de la tarjeta es un título (el de la obra de un vídeo),
      no el nombre de un archivo (VID 3.4).
1.6.0 'ROLE_GROUP_LABEL': la tarjeta de un grupo (un álbum: «13 canciones»; MUS 5.3).
1.5.0 'ROLE_TRACK_OUTLINE': el recorrido de un track, para dibujarlo en su tarjeta.
1.4.0 'ROLE_HAS_LOCATION': si el elemento tiene coordenadas (la chincheta de la tira del mapa).
"""

__version__ = "1.9.0"
__all__ = [
    "ROLE_AVAILABILITY",
    "ROLE_COLOR_LABEL",
    "ROLE_DURATION",
    "ROLE_FLAG",
    "ROLE_FLAGGED",
    "ROLE_GROUP_COUNT",
    "ROLE_GROUP_LABEL",
    "ROLE_HAS_LOCATION",
    "ROLE_IS_TITLE",
    "ROLE_LIBRARY",
    "ROLE_MEDIA_ID",
    "ROLE_MEDIA_TYPE",
    "ROLE_QUICK_SELECTION",
    "ROLE_RATING",
    "ROLE_THUMBNAIL_STATUS",
    "ROLE_TITLE_KEEP",
    "ROLE_TRACK_OUTLINE",
]

# Librerías de terceros (Qt)
from qtpy.QtCore import Qt

_USER = Qt.ItemDataRole.UserRole

ROLE_RATING = _USER + 1  # int 0-5
ROLE_FLAGGED = _USER + 2  # bool: True si la marca es "marcada" (compatibilidad con el prototipo)
ROLE_FLAG = _USER + 3  # int: -1 rechazada, 0 sin marca, 1 marcada (como Lightroom)
ROLE_COLOR_LABEL = _USER + 4  # str canónico ('red'...'purple') o None
ROLE_MEDIA_ID = _USER + 5  # int: 'media_items.id' del elemento
# int: si el archivo está en disco: 0 disponible, 1 ausente, 2 ubicación desconectada
# (AVAILABLE, MISSING y OFFLINE de 'core.catalog.media_queries')
ROLE_AVAILABILITY = _USER + 6
# bool: si el elemento está en la "Selección rápida" (el círculo de la tarjeta)
ROLE_QUICK_SELECTION = _USER + 7
# Para el marcador de las tarjetas sin miniatura y la insignia de duración (paso 4a):
# str: tipo de medio ('photo', 'video', 'audio', 'ebook', 'track')
ROLE_MEDIA_TYPE = _USER + 8
# float o None: duración en segundos (vídeo y audio)
ROLE_DURATION = _USER + 9
# str o None: biblioteca ('image', 'video'...; None = sin clasificar)
ROLE_LIBRARY = _USER + 10
# int: estado de la miniatura (0 pendiente, 1 lista, 2 error)
ROLE_THUMBNAIL_STATUS = _USER + 11
# bool: si tiene coordenadas (latitud y longitud; la chincheta de la tira del mapa)
ROLE_HAS_LOCATION = _USER + 12
# El recorrido de un track, ya encajado para dibujarlo en su tarjeta ('TrackOutline', de
# 'ui_helpers/helpers/track_outline.py'); None si no es un track o no tiene contorno
ROLE_TRACK_OUTLINE = _USER + 13
# str o None: la tarjeta representa a un grupo (un álbum de la vista de álbumes): lo que va
# en la insignia en lugar de la duración («13 canciones»). None en una tarjeta de un archivo.
# Su nombre es el del grupo (el álbum: sin extensión) y su texto emergente, el 'ToolTipRole'
ROLE_GROUP_LABEL = _USER + 14
# bool: el nombre de la tarjeta ('DisplayRole') es un título, no el nombre de un archivo: el
# de la obra de un vídeo («Lucky · S01E01»; 'video_cards.py', VID 3.4). Se dibuja sin
# extensión y recortado por el final, y lleva texto emergente ('ToolTipRole')
ROLE_IS_TITLE = _USER + 15
# (int, int) o None: lo que el delegado no recorta nunca de un título ('ROLE_IS_TITLE'):
# el episodio, con su separador delante (« · S01E01»; 'video_cards.episode_span',
# VID 3.4c), como posiciones de inicio y fin en el texto ('DisplayRole')
ROLE_TITLE_KEEP = _USER + 16
# str o None: la segunda insignia de un grupo, a la derecha de la de 'ROLE_GROUP_LABEL',
# en la esquina: en una obra con varias versiones, partes o archivos, cuántos son («2»;
# 'work_cards.card_count'). None si no la lleva (un archivo, una serie, un álbum)
ROLE_GROUP_COUNT = _USER + 17
