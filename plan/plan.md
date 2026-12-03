# Sección «Rendimiento» del panel de administración

Una nueva pestaña del panel que muestra en tiempo real cuánto del servidor (VPS) se está usando y cuánto queda libre.
Avisa en el panel y por correo cuando un recurso se acerca al límite, para decidir a tiempo si hace falta un upgrade.

## Para quién

Solo para el administrador de OnBuySolutions. Los clientes no ven esta sección ni sus datos.

## Funciones principales

**Recursos del servidor en tiempo real**
- CPU: porcentaje de uso total, número de núcleos y carga del sistema.
- Memoria: usada, libre y total, más el uso de memoria de intercambio.
- Disco: espacio usado, libre y total.
- Tráfico de red: datos enviados y recibidos por segundo, y total acumulado.
- Tiempo que lleva encendido el servidor.

**Consumo por componente**
- CPU y memoria que usan por separado la aplicación, la base de datos y el servidor web.
- Si en el VPS no se puede identificar alguno de los componentes, aparece como «no disponible» en lugar de mostrar un número inventado.

**Espacio que ocupan los datos**
- Tamaño de la base de datos, de los archivos subidos por clientes y de los respaldos.
- Qué parte del disco ocupa cada uno.

**Actividad de la aplicación**
- Solicitudes atendidas por minuto.
- Tiempo de respuesta promedio y el de las solicitudes más lentas.
- Cantidad y porcentaje de errores.

**Historial de 7 días**
- Gráficos de CPU, memoria, disco, red y actividad.
- Selector de periodo: última hora, 24 horas o 7 días.
- Se guarda una medición por minuto; lo anterior a 7 días se borra automáticamente.
- Máximo y promedio de cada recurso en el periodo elegido.

**Avisos de cercanía al límite**
- Dos niveles por recurso: «Atención» al 80 % y «Crítico» al 90 %.
- CPU y memoria avisan solo si el nivel se mantiene 10 minutos seguidos, para no alertar por picos momentáneos. El disco avisa de inmediato.
- Aviso visible en la sección y una marca en la pestaña «Rendimiento» mientras dure el problema.
- Correo al administrador cuando un recurso entra en «Atención» o «Crítico», con el recurso, el valor actual y el límite.
- Un correo por recurso al entrar en cada nivel; si el problema continúa, un recordatorio como máximo cada 6 horas.
- Lista de los avisos de los últimos 7 días con fecha, recurso y duración.

## Recorrido de uso

1. El administrador entra al panel y abre la pestaña «Rendimiento».
2. Arriba ve el estado general: «Normal», «Atención» o «Crítico», y qué recurso lo causa.
3. Debajo ve las tarjetas de CPU, memoria, disco y red, que se actualizan solas cada 5 segundos.
4. Más abajo consulta el consumo por componente, el espacio de los datos y la actividad de la aplicación.
5. Cambia el periodo de los gráficos para ver la tendencia de la última hora, día o semana.
6. Si un recurso se acerca al límite sin que esté en el panel, recibe un correo y entra a revisar.

## Aspecto y sensación

- Mismo estilo oscuro del panel actual, con los colores ya usados en la aplicación.
- Tarjetas grandes con el porcentaje y una barra de uso; verde en normal, ámbar en atención y rojo en crítico.
- Gráficos de líneas simples, legibles de un vistazo.
- Indicador «En vivo» con la hora de la última actualización.
- Adaptado a móvil, tablet y escritorio, igual que el resto del panel.
- La actualización automática se detiene cuando la sección no está abierta, para no gastar recursos del propio servidor.

## Fases de implementación

**Fase 1: MVP (lo que se construye ahora)**
- Pestaña «Rendimiento» solo para el administrador.
- Recursos en tiempo real: CPU, memoria, disco, red y tiempo encendido.
- Consumo por componente, espacio de los datos y actividad de la aplicación.
- Historial de 7 días con gráficos y selector de periodo.
- Avisos en el panel y por correo con los niveles de 80 % y 90 %.

**Fase 2 (no se construye ahora)**
- Niveles de aviso editables desde Configuración.
- Estimación de cuántos días faltan para llenar el disco según la tendencia.
- Recomendación de upgrade basada en los máximos de la semana.

**Fase 3 (no se construye ahora)**
- Resumen semanal por correo con el uso del servidor.
- Exportación del historial a un archivo.
- Vigilancia desde fuera del servidor, que avise aunque el VPS esté caído por completo.

## Supuestos

- Los números reales del VPS se verán después de actualizar el servidor con el script de actualización habitual. En la vista previa de desarrollo se muestran los recursos del entorno de pruebas, no los del VPS.
- La vigilancia funciona desde dentro del mismo servidor. Si el VPS se cae por completo, no puede enviar correo; eso queda para la Fase 3.
- Los correos se envían con la cuenta de correo ya configurada en la aplicación y llegan al correo del administrador. Si esa cuenta no está configurada, el aviso se muestra solo en el panel y la sección lo indica.
- Los niveles de aviso son fijos en esta fase: 80 % y 90 %.
- El tráfico de red y la actividad de la aplicación se muestran pero no generan avisos, porque no tienen un límite fijo.
- La actividad de la aplicación cuenta solo las solicitudes que atiende la aplicación, no las que el servidor web resuelve por su cuenta.
- El historial se registra mientras la aplicación está en marcha; si se detiene, ese tramo aparece vacío en los gráficos.
- El historial de 7 días ocupa poco espacio y no afecta al rendimiento del servidor.
- No se agregan servicios externos de monitoreo ni costos adicionales.
