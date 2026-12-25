# Cenit para Android

La app es la carpeta [`web/`](../web) empaquetada con [Capacitor](https://capacitorjs.com). Se edita allá y aquí solo
se copia: no hay una segunda versión de la interfaz. Todo se calcula en el celular, sin internet.

Lo que la app tiene y la página no: avisos del sistema, el botón de volver de Android y la barra de estado del color
del cielo. `web/app.js` reconoce dónde está corriendo.

## Compilar

GitHub la compila en cada propuesta de cambios. El APK sin firmar queda en la pestaña **Actions**, como
`Cenit-android-sin-firmar`.

Para hacerlo en tu equipo necesitas Node 22, Java 21 y el SDK de Android (viene con
[Android Studio](https://developer.android.com/studio)):

```bash
npm ci
npm run sync             # copia ../web dentro del proyecto de Android
npx cap run android      # la instala en el celular conectado
npm run abrir            # o la abre en Android Studio
```

## Firmar y publicar

Un APK sin firma no se instala. Se firma con `zipalign` y `apksigner`, que vienen en las *build-tools* del SDK:

```bash
zipalign -p 4 Cenit-android-sin-firmar.apk alineado.apk
apksigner sign --ks TU-LLAVE.jks --out Cenit-android.apk alineado.apk
gh release upload v1.1.0 Cenit-android.apk
```

Guarda la llave fuera del repositorio y con respaldo. Android solo acepta una actualización firmada con la misma
llave: si se pierde, hay que desinstalar la app para poner la nueva.

En cada versión, sube `versionCode` y `versionName` en `android/app/build.gradle`.

## Qué probar en un celular

- El tamaño de letra al 130 % (Ajustes → Pantalla).
- El botón de volver con la lista de municipios abierta: primero sube un nivel y después cierra.
- El modo avión: todo sigue igual.
- Otra zona horaria: las fechas no cambian, siempre son las de Colombia.
- Cerrar y abrir la app: recuerda el municipio.

Con el celular conectado, `chrome://inspect` en el computador abre las herramientas de desarrollo de la app.

## Avisos

Son dos por cada paso cenital, la víspera a las 7:00 p. m. y dos horas antes, y quedan programados para las próximas
cuatro fechas. Usan alarmas inexactas, que no piden permisos especiales. Android puede entregarlas hasta una hora
tarde, y por eso el aviso del mismo día sale con dos horas de anticipación.
