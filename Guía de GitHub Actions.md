# GitHub Actions aplicado a mi proyecto (uniformes escolares)

**Enrique Martínez — 22121275**

Mi proyecto tiene un servidor Django (`backend/`) y una app Flutter (`app/`) que hoy corre en la web. Aquí anoto qué
trae un workflow de GitHub Actions y qué cambiaría para compilar la app en web, escritorio y móvil.

> El repositorio todavía no tiene `.github/workflows/`: es el diseño, no lo he ejecutado en GitHub.

## 1. Para qué sirve

Antes se usaba un servidor aparte (Jenkins, TeamCity) que había que configurar a mano y conectar al código. Con GitHub
Actions basta un archivo YAML dentro del repositorio: cuando pasa algo (un `push`, un pull request) GitHub prepara una
máquina limpia y corre los pasos. Para mi proyecto sirve para probar y compilar cada vez que subo cambios.

## 2. Elementos del YAML

- `name`: nombre del workflow en la pestaña Actions.
- `on`: qué eventos lo disparan (`push`, `pull_request`, un tag, o el botón manual `workflow_dispatch`).
- `jobs`: las tareas. Cada una corre en su propia máquina y, si no hay `needs`, en paralelo.
- `runs-on`: el sistema de esa máquina (`ubuntu-latest`, `windows-latest`, `macos-latest`).
- `steps`: los pasos de una tarea, en orden. Si uno falla, los demás no corren.
- `uses`: usa una Action ya hecha, con su versión (`actions/checkout@v4`).
- `with`: los datos que recibe esa Action.
- `run`: un comando mío.
- `defaults.run.working-directory`: la carpeta donde corren los `run`. La necesito porque mi proyecto no está en la
  raíz.
- `strategy.matrix`: repite una tarea con varias combinaciones (por ejemplo un sistema por plataforma).
- `if`: un paso corre solo si se cumple una condición.

## 3. El archivo para mi proyecto

Va en `.github/workflows/ci.yml`, en la raíz del repositorio. Hace dos tareas: probar el servidor y probar y compilar la
app.

```yaml
name: CI uniformes

on: [push, pull_request, workflow_dispatch]

jobs:
  servidor:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: proyectos/proyecto1-uniformes
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r requirements.txt
      - run: python manage.py test
        working-directory: proyectos/proyecto1-uniformes/backend

  app:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: proyectos/proyecto1-uniformes/app
    steps:
      - uses: actions/checkout@v4
      - uses: subosito/flutter-action@v2
      - run: flutter pub get
      - run: flutter analyze
      - run: flutter test
      - run: flutter build web --release
      - uses: actions/upload-artifact@v4
        with:
          name: app-web
          path: proyectos/proyecto1-uniformes/app/build/web
```

Con `on`, corre al subir código, al abrir un pull request o con el botón. Después descarga el código, instala Python o
Flutter, prueba, compila y guarda la web para poder descargarla. Si algo falla, el commit sale con una cruz roja.

## 4. Qué cambia para otras plataformas

El servidor y el código Flutter no cambian. Solo cambian la máquina, el comando y la carpeta del resultado.

| Plataforma | `runs-on` | Comando | Resultado (dentro de `app/`) |
|---|---|---|---|
| Web | `ubuntu-latest` | `flutter build web` | `build/web` |
| Android | `ubuntu-latest` | `flutter build apk` | `build/app/outputs/flutter-apk/app-release.apk` |
| Windows | `windows-latest` | `flutter build windows` | `build/windows/x64/runner/Release` |
| Linux | `ubuntu-latest` | `flutter build linux` | `build/linux/x64/release/bundle` |
| macOS | `macos-latest` | `flutter build macos` | `build/macos/Build/Products/Release` |
| iOS | `macos-latest` | `flutter build ios --no-codesign` | `build/ios/iphoneos` |

Para generar varias al mismo tiempo no hace falta copiar la tarea: se usa `strategy.matrix`, que lanza una tarea por
cada fila.

```yaml
jobs:
  compilar:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        include:
          - { os: ubuntu-latest, comando: flutter build apk }
          - { os: windows-latest, comando: flutter build windows }
          - { os: macos-latest, comando: flutter build macos }
    steps:
      - uses: actions/checkout@v4
      - uses: subosito/flutter-action@v2
      - run: ${{ matrix.comando }}
        working-directory: proyectos/proyecto1-uniformes/app
```

Detalles propios de mi proyecto:

- Hoy `app/` solo tiene la carpeta `web/`. Las demás se crean con `flutter create --platforms=android,windows .` (o la
  plataforma que sea).
- En Linux hay que instalar antes `clang`, `cmake`, `ninja-build`, `pkg-config` y `libgtk-3-dev`.
- En Android hay que agregar el permiso de internet, y para subirla a Play Store firmarla.
- La app usa `http://127.0.0.1:8000`, que en un celular sería el propio celular. Hay que pasar la dirección real al
  compilar: `flutter build apk --dart-define=URL_BASE=${{ vars.URL_BASE }}`, y guardar `URL_BASE` en Settings → Secrets
  and variables → Actions → Variables.

## 5. Actions que usaría y su alcance

- `actions/checkout`: descarga el código en la máquina. Sin ella no hay archivos.
- `actions/setup-python`: instala Python. No instala las dependencias, eso lo hace `pip` en un `run`.
- `subosito/flutter-action`: instala Flutter. Solo lo prepara, los comandos se escriben aparte.
- `actions/upload-artifact` y `download-artifact`: guardan el resultado para descargarlo, o lo pasan de una tarea a
  otra. Es temporal.
- `softprops/action-gh-release`: publica una versión en GitHub con sus archivos. No sube nada a Play Store ni a App
  Store.
- `docker/build-push-action`: arma y publica una imagen, pero no la pone a correr en un servidor.

Lo que Actions no hace: desplegar el servidor Django ni subir la app a las tiendas. Solo prueba, compila y deja los
archivos.
