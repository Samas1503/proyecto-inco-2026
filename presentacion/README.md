# Presentación — Defensa Trabajo de Campo

**Sistema Basado en Conocimiento para optimización de inventarios en un restaurante familiar.**
Grupo 02 · Inteligencia del Conocimiento · FI-UNJu · 2026

## Cómo abrir

Doble clic en `index.html` — funciona en cualquier navegador moderno, **100 % offline**
(tipografías, GSAP e ilustraciones SVG van embebidas en el mismo archivo; ~278 KB, cero red).

Para pantalla completa: abrir el archivo y pulsar `F` (o F11 del navegador).
El deck se escala solo a un lienzo de 1920×1080 en cualquier monitor/proyector.

## Controles

| Acción | Tecla / gesto |
|---|---|
| Siguiente | `→` `↓` `Espacio` `Enter` `AvPág` · clic · swipe izquierda |
| Anterior | `←` `↑` `RePág` · swipe derecha |
| Primera / última | `Home` / `End` |
| Pantalla completa | `F` |

La barra inferior muestra el progreso; `NN / 14` indica la slide actual.
Cada slide lleva la insignia del presentador (P1–P6) en la esquina superior izquierda.

## Reparto de presentación (≤ 10 min)

| Slides | Presentador | Contenido | Tiempo |
|---|---|---|---|
| 1–3 | **P1** · El problema | Portada · el dominio ("todo en una cabeza") · doble riesgo faltantes/mermas | ~2 min |
| 4–5 | **P2** · La educción | Una experta, tres técnicas · selección del área (insumos) | ~1.5 min |
| 6–8 | **P3** · La formalización | 66 proposiciones · 30 reglas en 5 módulos · ciclo del motor | ~2 min |
| 9–10 | **P4** · La implementación | Python + experta · encadenamiento en vivo (slide estrella) | ~2 min |
| 11–12 | **P5** · Explicación y validación | Módulo de explicación · los 3 casos verificados | ~1.5 min |
| 13–14 | **P6** · Cierre | Limitaciones y crecimiento real del sistema · agradecimiento | ~1 min |

> **Slide 10 (estrella):** al entrar, la traza de encadenamiento hacia adelante se
> anima sola (~8 s): hechos M/W → conflicto → disparos R5, R6, R10 → punto fijo.
> Conviene entrar a la slide y dejar correr la animación mientras se narra.

## Accesibilidad

`prefers-reduced-motion` respetado: sin transiciones animadas ni coreografía —
cada slide aparece directamente en su estado final (la slide 10 muestra el resultado completo).
