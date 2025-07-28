# Pruebas Automatizadas del Flujo de Menús del Bot de Telegram

## Objetivo

Validar automáticamente el correcto funcionamiento de **todos los flujos de menús y navegación** del bot de Telegram, incluyendo:
- Menú principal
- Menú de comunidades autónomas
- Submenú de provincias por comunidad
- Selección de provincia
- Menú de categorías y selección de categoría
- Menú de recomendaciones
- Menú de ayuda
- Navegación de retorno (volver a principal desde submenús)
- Opciones adicionales tras recomendaciones
- Consulta personalizada tras seleccionar provincia/categoría
- Manejo de callbacks no reconocidos

## Estructura de los tests

El archivo de tests es: `test_telegram_bot_menu.py`
- Utiliza `pytest` y `pytest-asyncio` para pruebas asíncronas.
- Usa mocks para simular los objetos `Update` y los métodos de respuesta del bot.
- Verifica que los menús y mensajes generados sean los esperados en cada paso.
- Cubre exhaustivamente todos los flujos principales del bot.

## Ejecución de los tests

1. Activa el entorno virtual:
   ```powershell
   .\E_TFM\Scripts\activate
   ```
2. Desde el directorio raíz del proyecto, ejecuta:
   ```powershell
   $env:PYTHONPATH="v2.0/src"
   pytest v2.0/tests/test_telegram_bot_menu.py
   ```

## Resultados esperados
- Todos los tests deben pasar, validando:
  - Menú principal correcto y mensaje de bienvenida adecuado.
  - Menú de comunidades autónomas con todas las opciones.
  - Submenú de provincias para cada comunidad.
  - Selección de provincia y respuesta informativa.
  - Menú de categorías y selección de categoría.
  - Menú de recomendaciones y navegación.
  - Menú de ayuda y navegación.
  - Retorno a principal desde cualquier submenú.
  - Opciones tras recomendaciones.
  - Consulta personalizada tras provincia/categoría.
  - Manejo robusto de callbacks no reconocidos.

## Ejemplos de flujos cubiertos

- **Navegación:**
  1. Usuario pulsa "🗺️ Destinos" → ve comunidades autónomas.
  2. Selecciona "Andalucía" → ve provincias de Andalucía.
  3. Selecciona "Sevilla" → recibe mensaje informativo y puede volver a comunidades.
  4. Usuario pulsa "🎨 Categorías" → ve categorías principales.
  5. Selecciona "Cultura e Historia" → recibe mensaje informativo y puede volver.
  6. Usuario pulsa "🎯 Recomendaciones" → ve solo el botón Volver.
  7. Usuario pulsa "❓ Ayuda" → recibe mensaje de ayuda y menú principal.
  8. Tras recibir recomendaciones, solo aparece "Nueva búsqueda".
  9. Si el usuario envía un callback no reconocido, recibe mensaje de error claro.

- **Consulta personalizada:**
  - Tras seleccionar una provincia o categoría, el usuario puede enviar un mensaje de texto y el bot responde con el flujo de recomendaciones adecuado.

## Recomendaciones

- Mantener la estructura de carpetas estándar (`config` dentro de `src`).
- Usar siempre rutas absolutas en los imports de módulos internos.
- Ampliar la suite de tests para cubrir nuevos flujos o funcionalidades que se añadan al bot.
- Considerar agregar tests de integración con las APIs reales si el bot evoluciona.
- Documentar en el README principal cómo ejecutar los tests y la importancia de la estructura de carpetas.
- Actualizar los tests si se modifican los textos de los menús, mensajes o se añaden nuevas comunidades/provincias/categorías.

## Observaciones

- Los tests actuales garantizan que el usuario nunca vea rutas muertas ni menús sin funcionalidad.
- Los warnings de Pydantic no afectan la lógica de los tests, pero es recomendable actualizar la configuración en el futuro.

---

**Última actualización:** 22/07/2025 