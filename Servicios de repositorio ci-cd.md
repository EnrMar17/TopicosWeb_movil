# Servicios para alojar repositorios y CD

**Enrique Martínez — 22121275**

## ¿Para qué sirven las Actions?

Sirven para que, al subir cambios, el proyecto se pruebe, se construya el ejecutable y después se haga el deploy, sin
hacerlo a mano.

- **CI** (integración continua): cada cambio se prueba y se construye automáticamente.
- **CD** (entrega o despliegue continuo): lo construido se publica de forma automática y constante.

## GitHub, GitLab y Bitbucket

**GitHub**
- Tiene GitHub Actions y muchas Actions ya hechas.
- Es gratis en repositorios públicos; los privados tienen un límite al mes.

**GitLab**
- No usa GitHub Actions, tiene su propio **GitLab CI/CD**.
- El plan gratis da 400 minutos al mes.
- Se puede instalar en un servidor propio.

**Bitbucket**
- No usa GitHub Actions, tiene **Bitbucket Pipelines**.
- El plan gratis da 50 minutos al mes y hasta 5 usuarios.
- Se integra con Jira.

## Otros servicios que alojan repositorios

- **Azure DevOps:** de Microsoft, usa Azure Pipelines.
- **AWS CodeCommit:** de Amazon, se combina con CodePipeline.
- **Codeberg:** sin fines de lucro, su CI gratis es limitado.
- **Gitea y Forgejo:** para servidor propio, con Actions muy parecidas a las de GitHub.
- **SourceHut:** sencillo, con su propio servicio para construir proyectos.
- **SourceForge:** se usa sobre todo para compartir descargas.

## Estrategias de CD si no hay Actions

- **Usar el CI de la plataforma:** como GitLab CI/CD, Pipelines o Azure Pipelines.
- **Runner propio:** una computadora propia ejecuta los pasos; sirve cuando se acaban los minutos gratis.
- **Usar una herramienta externa:** Jenkins o CircleCI se conectan al repositorio y corren con cada cambio.
- **Auto-deploy del hosting:** Render, Netlify o Vercel publican solos cuando detectan un cambio.
- **Git hooks:** el servidor ejecuta un script al recibir un push.
- **Revisión periódica:** el servidor consulta el repositorio cada cierto tiempo y se actualiza.
- **Espejo en GitHub:** se copia el repositorio a GitHub para aprovechar sus Actions.
- **Script manual:** una persona corre un script que construye y publica.

## Pasos para llegar al deploy

1. Se suben los cambios.
2. Se corren las pruebas.
3. Se construye el ejecutable.
4. Se hace el deploy al servidor o a la tienda.

## Conclusión

GitHub no es la única opción. GitLab, Bitbucket y Azure DevOps tienen su propia herramienta, y cuando un servicio no la
tiene se puede usar algo externo como Jenkins o el auto-deploy del hosting.
