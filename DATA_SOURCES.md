# Fuentes de datos
| Fuente | Contenido | Acceso | Licencia | Fecha de consulta |
|---|---|---|---|---|
| CONAE SAOCOM | Humedad de suelo (Pampa Húmeda) | https://www.argentina.gob.ar/productos-saocom | Verificar condiciones | 2026-12-29 (solo resultado de búsqueda) |
| Sentinel-2 (Copernicus) | Óptico: vegetación y agua | Copernicus Data Space, a verificar | Verificar | Sin consultar |
| Clima (a elegir, p. ej. SMN o INTA) | Lluvia y temperatura | A definir | A definir | Sin consultar |
| Campo (colaborador) | Lotes, siembra, observaciones, rinde | Con permiso | Acuerdo con el titular | Pendiente |
| Sentinel-1 (Copernicus) | Radar: anegamiento | Copernicus Data Space, a verificar | Verificar | (Futura) |

Antes de usar una fuente: comprobar cobertura en la zona, frecuencia, resolución y licencia.

# Fuentes de datos
| Fuente | Contenido | Acceso | Licencia | Fecha de consulta |
|---|---|---|---|---|
| CONAE SAOCOM | Humedad de suelo (Pampa Húmeda) | https://www.argentina.gob.ar/productos-saocom | Verificar condiciones | 2026-12-29 (solo resultado de búsqueda) |
| Sentinel-2 (Copernicus) | Óptico: vegetación y agua | Copernicus Data Space, a verificar | Verificar | Sin consultar |
| Sentinel-1 (Copernicus) | Radar: anegamiento | Copernicus Data Space, a verificar | Verificar | Sin consultar |
| Clima (a elegir, p. ej. SMN o INTA) | Lluvia y temperatura | A definir | A definir | Sin consultar |
| Campo (colaborador) | Lotes, siembra, observaciones, rinde | Con permiso | Acuerdo con el titular | Pendiente |

Antes de usar una fuente: comprobar cobertura en la zona, frecuencia, resolución y licencia.

## Sentinel-2 L2A en uso
Catálogo Earth Search (https://github.com/element84/earth-search), colección `sentinel-2-l2a`,
consultado el 2026-12-29. El servicio no garantiza disponibilidad. Atribución: "Contiene datos
Copernicus Sentinel modificados". Verificar las condiciones oficiales antes de redistribuir.
Si `earthsearch:boa_offset_applied` es verdadero, no se vuelve a aplicar el desplazamiento.
Pendiente: conexión real verificada y cobertura 2018/19.

## SAOCOM PSM en uso
GeoCatálogo de CONAE, descarga manual. Píxel de ~1 km. 0 sin dato, 255 máscara. Atribución: "Producto SAOCOM® - ©CONAE - año de adquisición. Todos los derechos reservados".

## Sentinel-1 RTC
Planetary Computer, colección `sentinel-1-rtc` (CC BY 4.0; Catalyst y Microsoft). La página
oficial indica que requiere cuenta: el permiso anónimo puede dejar de funcionar. Consultado el
2026-12-30. Conexión real pendiente de verificar.

## Descarga de SAOCOM
Desde geodescargas.conae.gov.ar, por fecha (PSM y, si no existe, PSMKR).
