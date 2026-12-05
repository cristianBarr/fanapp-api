# Plan de producto — FanApp San Lorenzo

## 1. Qué hacen las apps que funcionan

**App oficial del club (CASLA / sanlorenzo.app)**: socios, cuota, abonos, entradas,
novedades, calendario, tabla, videos, radio, juegos. Es la referencia a **no** copiar:
esa app ya resuelve lo institucional y tiene los datos reales del club.

**Apps de fútbol (FotMob, OneFootball)**: partidos en vivo, tablas, planteles,
estadísticas (xG), highlights, comentario en texto, noticias, alertas por equipo,
calendario de TV.

**Apps de clubes (Dépor, Atlético)**: clasificación, tienda, abono, notificaciones,
contenido y estadísticas en tiempo real.

**Conclusión**: la oportunidad no está en "otra app del club", sino en una **app de
hincha** liviana, rápida y centrada en el día de partido, con lo que la oficial hace
mal o no tiene.

## 2. MVP para publicar (v1.0)

1. **Partidos**: próximos, resultados, detalle con estadio y competición.
2. **Tabla de posiciones**.
3. **Noticias** (con imagen y categoría).
4. **Plantel** con posición y número.
5. **Cuenta**: registro/login, perfil.
6. **Notificaciones push**: gol, inicio, resultado final (FCM).
7. **Favoritos**: seguir al equipo y filtrar.

Todo esto ya tiene backend (auth, matches, posts, standings, players).
Falta: push y la app Flutter.

## 3. Después del MVP

- Predicciones / quiniela entre hinchas.
- Encuestas y votación del jugador del partido.
- Radio en vivo (stream) y podcasts.
- Estadísticas por jugador y por partido.
- Modo offline (caché local).
- Tienda: link a la oficial (no vender sin acuerdo).

## 4. Publicación en tiendas

### Google Play
- Cuenta de desarrollador: **USD 25 (pago único)**.
- Build: **AAB** firmado; target API level vigente.
- Obligatorio: **política de privacidad**, sección **Data safety**, clasificación de
  contenido, descripción y capturas.
- Se puede compilar en Windows.

### Apple App Store
- **Apple Developer Program: USD 99/año**.
- **Requiere macOS + Xcode** (o un servicio en la nube: Codemagic, GitHub Actions
  con runner macOS). Desde Windows no se puede compilar iOS.
- Revisión humana: más estricta con marcas y con apps que solo muestran contenido
  de terceros.

### Riesgo importante: marca
Usar el nombre "San Lorenzo" y el escudo en la ficha de la tienda puede ser
**rechazado por impersonación** o por uso de marca. Opciones:
- Publicar como **"App no oficial del hincha"**, sin escudo oficial, con disclaimer.
- O pedir autorización al club (lo ideal si el proyecto crece).

## 5. Backend para producción

La app móvil no puede apuntar a `localhost`. Antes de publicar:
- Desplegar la API en **GCP Cloud Run** (o Render/Railway) con PostgreSQL gestionado.
- HTTPS, variables de entorno y CORS para el dominio de la app.
- Backups y logs.

## 6. Orden de trabajo sugerido

1. Push notifications (FCM) en el backend.
2. App Flutter: partidos, tabla, noticias, plantel, login.
3. Deploy del backend en la nube.
4. Build Android + ficha en Play Console.
5. (Con Mac o CI) build iOS + App Store Connect.
