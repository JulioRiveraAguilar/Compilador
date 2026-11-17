# Compilador - Análisis léxico y sintáctico

Proyecto en Python 3.8 o superior. No requiere librerías externas.

## Archivos

- `lexer.py`: analizador léxico.
- `sintactico.py`: analizador sintáctico descendente recursivo y árbol AST.
- `compilador.py`: ejecuta ambos analizadores.
- `GRAMATICA.md`: gramática utilizada por el proyecto.
- `pruebas.py`: pruebas automáticas.
- `ejemplos/`: archivos para comprobar el funcionamiento.

## Ejecución

Abrir una terminal en la carpeta del proyecto y ejecutar:

```bash
python compilador.py
```

Para ver los tokens y el árbol sintáctico:

```bash
python compilador.py ejemplos/valido.txt --tokens --ast
```

Para probar funciones, llamadas, `for` y `return`:

```bash
python compilador.py ejemplos/funciones_y_for.txt --ast
```

Para probar la detección de errores:

```bash
python compilador.py ejemplos/errores_lexicos.txt
python compilador.py ejemplos/error_sintactico.txt
python compilador.py ejemplos/errores_sintacticos_varios.txt
```

Para ejecutar las pruebas automáticas:

```bash
python -m unittest pruebas.py -v
```
