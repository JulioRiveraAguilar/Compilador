# Compilador — Fases 1 a 4

Proyecto educativo en Python organizado según las plantillas compartidas
por el catedrático.

| Archivo | Función |
|---|---|
| `lexer.py` | Tokens y errores léxicos |
| `sintactico.py` | Analizador descendente recursivo y AST |
| `semantico.py` | Tabla de símbolos, ámbitos y verificación de tipos |
| `intermedio.py` | Código de tres direcciones y cuádruplos |
| `mips.py` | Ensamblador MIPS32 para MARS |
| `main.py` | Integración y ejecución de las cuatro fases |
| `compilador.py` | Entrada alternativa equivalente a `main.py` |
| `pruebas.py` | Pruebas automáticas |
| `GRAMATICA.md` | Gramática usada por el proyecto |
| `tests/` | Ejemplos para validar las cuatro fases |
| `ejemplos/` | Ejemplos de las fases anteriores |

## Ejecución

Usar Python 3.8 o superior, desde la carpeta del proyecto. No se necesitan
paquetes adicionales de Python.

```bat
python main.py tests/caso_valido.txt
python main.py tests/caso_valido.txt --tokens --ast --tabla --intermedio --cuadruplos
python main.py tests/ciclos.txt --cuadruplos
python main.py tests/errores_semanticos.txt
python main.py tests/float_y_cadena.txt
python -m unittest pruebas.py -v
```

El resultado exitoso genera un archivo `.asm` junto al código fuente. Para
elegir otra ruta:

```bat
python main.py tests/caso_valido.txt -o salida.asm
```

Para ejecutar el ensamblador en **MARS 4.5**, instala Java y descarga el
simulador desde https://github.com/dpetersanderson/MARS/releases. Coloca
`Mars4_5.jar` en la carpeta del proyecto y ejecuta:

```bat
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

`tests/caso_valido.txt` calcula el factorial de 4 y el programa MIPS debe
imprimir `24` si el simulador ejecuta el ensamblador correctamente.

## Alcance

La Fase 3 incluye declaraciones, ámbitos, sombreado, tipos, funciones,
argumentos, retornos y detección de errores sin cascadas innecesarias.

La Fase 4 incluye cuádruplos y MIPS. La plantilla del catedrático exige
operadores MIPS con enteros; adicionalmente esta versión contempla algunas
operaciones con flotantes y cadenas.

`main.py` no venía incluido en los ZIP de las Fases 3 y 4, aunque sus README
lo mencionan; se creó aquí para integrar las cuatro fases. Tampoco se recibió
un `GRAMATICA.md` oficial; las reglas implementadas están documentadas en el
archivo adjunto.

Las pruebas incluidas validan los resultados de Python y la estructura del
código MIPS generado. La ejecución real del ensamblador en MARS debe
verificarse en el equipo donde se instale el simulador.
