# Guion P6 — Cierre + demo del prototipo (Samuel)

**Tu bloque: slides 13-14 + demo en vivo. Total: 3 a 3.5 minutos.**
Sos el cierre: lo último que escucha la cátedra es lo que más recuerda.

---

## ANTES DE EMPEZAR LA EXPO (truco importante)

El backend en la nube tiene "cold start": la primera consulta tarda 3-5 segundos
y queda mal en vivo. **Durante la parte de P4 o P5, abrí en tu máquina
https://sbc-frontend-chi.vercel.app y hacé una consulta cualquiera en el chat.**
Eso despierta el servidor y tu demo sale instantánea.

Plan B si no hay internet: la versión local en tu compu (`./frontend/ejecutar.sh`
o el ejecutable) usa el mismo backend en la nube — tampoco salva sin internet,
así que el verdadero plan B son las capturas: si todo falla, seguís hablando
con las slides y listo. No se cae la expo por eso.

---

## SLIDE 13 — Limitaciones y lo que creció (~60-75 seg)

*(P5 termina de hablar de la validación. Entrás vos:)*

> "Los tres casos coincidieron exactamente con la derivación manual. Pero un
> prototipo honesto también tiene que declarar sus límites, y nosotros los
> tenemos claros: el conocimiento salió de **una sola experta** — no hay
> validación cruzada. Las reglas son deliberadamente simples. Y el sistema
> **no aprende solo**: cada regla que ven fue educcionada, escrita y revisada
> por una persona."

*(pausa breve, cambio de tono — acá subís la energía:)*

> "Ahora — no nos quedamos ahí. Lo que empezó como el trabajo de campo hoy es
> un sistema real, desplegado, que cualquiera puede usar desde el navegador.
> Le agregamos consulta en **lenguaje natural**: no hace falta saberse los
> códigos, le contás la situación como se la contarías a la encargada.
> Un dashboard con el historial de consultas y estadísticas de uso.
> Y algo que nos enorgullece: un **constructor de reglas** donde el usuario
> puede crear reglas nuevas y el sistema le dice en vivo si contradice a las
> existentes o si mejora o empeora el motor — simulando cientos de escenarios.
>
> Y en vez de seguir contándolo, prefiero mostrarlo."

*(Pasás a la ventana del navegador con el dashboard ya abierto.)*

---

## DEMO EN VIVO (~90-120 seg)

**Regla de oro: hablás MIENTRAS carga, nunca en silencio esperando.**

### Golpe 1 — lenguaje natural (~40 seg)

En el chat escribís (tenelo copiado de antemano en el portapapeles o a mano alzada
en una nota — no improvises tipeo en vivo si podés evitarlo):

```
hace frío y vienen familias
```

Mientras carga decís:

> "Le estoy contando la situación en castellano, sin códigos. El sistema
> interpreta qué hechos reconoció — mirá que te muestra exactamente qué
> entendió y qué no — y el motor infiere."

Cuando aparece el resultado:

> "Temperatura fría, público familiar — disparó las reglas R5, R6 y R10, igual
> que el Caso 1 que validamos en papel. Y acá está lo importante para un
> sistema experto: **cada recomendación viene con su explicación** — qué regla
> la generó y con qué premisas. No es una caja negra."

### Golpe 2 — crisis (~40 seg)

```
es domingo por la tarde, las carnicerías están cerradas y no tengo carne
```

> "Ahora una crisis: domingo, negocios cerrados, sin carne. El sistema detecta
> la alerta crítica y encadena las reglas de emergencia — y noten algo fino:
> como no dijimos si los negocios cercanos están abiertos, el sistema
> **pregunta lo que le falta** en vez de adivinar. Eso sale de la estructura
> de la base de reglas, no está programado a mano."

### Golpe 3 — constructor de reglas (~30-40 seg, SOLO si vas bien de tiempo)

Abrís Knowledge → "Nueva regla" y armás rápido: antecedente las carnicerías
cerradas + domingo, consecuente cerrar temporalmente (o una contradictoria
del conocimiento actual). Mostrás el veredicto:

> "Y si la experta quiere agregar conocimiento nuevo, el sistema analiza la
> regla contra las 30 existentes — acá me está avisando que entra en conflicto
> con una regla ya establecida, el mismo tipo de conflicto que documentamos
> en el informe. Esto simuló cientos de escenarios en una fracción de segundo."

**Si el tiempo se acaba antes del golpe 3: saltalo sin drama — los dos primeros
ya demuestran todo lo esencial.**

---

## SLIDE 14 — Cierre (~30-45 seg)

*(Volvés a la presentación, última slide con el equipo:)*

> "Para cerrar. Este trabajo empezó con una pregunta simple: ¿se puede sacar
> el conocimiento de la cabeza de una persona y ponerlo a trabajar?
> La respuesta la tienen ahí corriendo. El conocimiento de Elina — años de
> oficio decidiendo qué comprar, cuándo y cuánto — hoy son 66 proposiciones
> y 30 reglas que infieren, explican y hasta admiten lo que no saben.
>
> Y hay una idea que nos llevamos nosotros como futuros ingenieros: en un
> mundo de cajas negras, un sistema que **explica cada decisión** genera algo
> que ninguna precisión alcanza por sí sola — confianza.
>
> Gracias a Elina por abrirnos su negocio y su experiencia. Gracias a ustedes
> — quedamos a disposición para preguntas."

---

## PREGUNTAS PROBABLES QUE TE PUEDEN TOCAR (con respuesta en una frase)

- **"¿Por qué no machine learning?"** → "No hay datos: el restaurante no registra
  nada. El conocimiento experto existía y era valioso — el SBC es la herramienta
  correcta para ese problema, no la moda."
- **"¿El sistema aprende?"** → "No inventa reglas solo — sería contradecir la
  metodología. Pero registra feedback real de cada recomendación y calcula una
  certeza empírica por regla: la evidencia para que el experto refine la base."
- **"¿Qué pasa si dos reglas se contradicen?"** → "Lo documentamos: R26 y R27
  compiten en crisis. Hoy el constructor de reglas detecta ese tipo de conflicto
  antes de incorporar conocimiento nuevo — lo acaban de ver en la demo."
- **"¿Escala a otros restaurantes?"** → "La base de reglas es específica de este
  dominio, pero el pipeline — educción, formalización, motor, validación — es
  replicable. Esa es la metodología de la materia."

---

## TIPS FINALES

- **Ensayá la demo 2 veces mínimo** con el cronómetro — es la parte que se
  puede estirar sin querer.
- Si una consulta tarda por cold start (no debería si la pre-calentaste):
  "aprovecho que calcula para contarles que esto corre serverless en la nube,
  gratis, y aguanta el motor completo de reglas" — convertís el defecto en dato.
- Tenés el micrófono final: cerrá fuerte y claro. "Quedamos a disposición"
  y silencio. No rellenes.
