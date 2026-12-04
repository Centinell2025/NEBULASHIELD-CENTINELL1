# Nebula Shield

Prototipo de seguridad en la nube y redes de Beacon of the Eagle LLC.

Abre [index.html](index.html) en el navegador para usar la demo. Guarda el HTML localmente si estás viendo el código desde GitHub. La aplicación funciona con JavaScript sin depender de servicios externos.

## Plano arquitectónico A-01

| Nivel | Recinto | Función | Estado |
| --- | --- | --- | --- |
| Azotea | Observabilidad | Métricas, alertas y salud de los colectores. | Propuesto |
| Planta 3 | Centro de control | Inventario, indicadores y hallazgos por activo. | Disponible |
| Planta 2 | Sala de evaluación | Reglas de acceso público, cifrado y registro de auditoría. | Disponible |
| Planta 1 | Recepción | Importación y validación de JSON. Colectores de solo lectura en una fase posterior. | JSON disponible |
| Cimientos | Modelo de activos | Contrato de datos. Persistencia, aislamiento por organización y roles en una fase posterior. | Modelo disponible |

El inventario recorre la recepción, la evaluación y el centro de control. La azotea queda reservada para observabilidad.

## Inventario JSON

Cada activo debe incluir `name`, `kind` (`storage`, `database` o `compute`), `region` y los valores booleanos `public`, `encrypted` y `logging`.

```json
[
  {"name":"Operations database","kind":"database","region":"us-east-1","public":false,"encrypted":true,"logging":true}
]
```

Las reglas dependen de los atributos declarados en el archivo. La aplicación opera localmente en el navegador.

## Consola de operaciones

- **Hallazgos.** Filtra por activo, región o regla incumplida.
- **Nube y redes.** Agrupa los activos del inventario por región y tipo.
- **Incidentes.** Registra el título y la severidad, resuelve casos y vuelve a abrirlos.
- **Auditoría.** Consulta los últimos 200 eventos de operación en este navegador.
- **Reportes.** Exporta en JSON el inventario activo, los hallazgos, los incidentes y la actividad.

El inventario importado dura hasta que se recarga la página. Los incidentes y la actividad se guardan en el almacenamiento local del navegador cuando está disponible. La consola funciona como prototipo de una sola sesión de navegador, con datos sintéticos al abrirla.

## Ejecutar la versión full stack

Con Python 3.10 o posterior, abre una terminal en el repositorio y ejecuta:

```sh
python server.py
```

Abre http://127.0.0.1:8080. El bloque **Espacio de trabajo en SQLite** permite cargar y guardar el inventario, los incidentes y la actividad. Al iniciar con una revisión existente, carga esa copia antes de editarla. Cada guardado crea una revisión y la API rechaza escrituras sobre revisiones antiguas.

| Ruta | Función |
| --- | --- |
| `GET /api/health` | Estado y revisión |
| `GET /api/workspace` | Leer copia persistida |
| `PUT /api/workspace` | Guardar con validación y control de revisión |

El servidor escucha únicamente en la interfaz local. Esta versión usa un espacio de trabajo por base de datos y aún requiere autenticación, autorización y aislamiento por organización para desplegarse como servicio multiempresa. GitHub Pages mantiene la versión estática y los datos sintéticos.
