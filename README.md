# Proyecto Final de Compiladores

Compilador educativo para un lenguaje tipo C, desarrollado en **Python puro**, sin PLY, ANTLR, Flex ni otras bibliotecas de análisis. Recibe un archivo de código fuente, realiza los análisis léxico, sintáctico y semántico, genera código intermedio en cuádruplos y produce ensamblador MIPS para **MARS 4.5**.

## Integrantes

- Alexis Eduardo Arévalo Valenzuela — AV22-I04-001
- Kerim Selim Melhado Handarl — HM21-I04-001
- Julio Alexander Rivera Aguilar — RA22-I04-001

## Manual de usuario

### Requisitos

- Python 3.8 o superior. El compilador utiliza la biblioteca estándar de Python.
- Java y el archivo `Mars4_5.jar` para ejecutar los programas MIPS.

### Compilar un programa

Abrir CMD en la carpeta que contiene `main.py` y ejecutar:

```bash
python main.py tests/caso_valido.txt
```

Si el programa pasa las verificaciones, se genera `tests/caso_valido.asm`. El comando devuelve código de salida 0 si la compilación terminó correctamente y 1 si encontró errores.

Opciones de visualización (pueden combinarse):

| Opción | Qué muestra |
|---|---|
| `--tokens` | Lista de tokens y posiciones (Fase 1). |
| `--ast` | Árbol de sintaxis abstracta (Fase 2). |
| `--tabla` | Tabla de símbolos. |
| `--intermedio` | Código de tres direcciones en forma legible. |
| `--cuadruplos` | Tabla de cuádruplos (Fase 4A). |
| `--asm` | Código ensamblador MIPS generado (Fase 4B). |
| `-o archivo.asm` o `--salida archivo.asm` | Ruta de salida del ensamblador. |

Ejemplo de recorrido por las fases:

```bash
python main.py tests/caso_valido.txt --tokens --ast --tabla --intermedio --cuadruplos --asm
```

### Ejecutar en MARS

**Desde consola**, estando en la carpeta donde se encuentra `Mars4_5.jar` o indicando su ruta completa:

```bash
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

El argumento `nc` evita el aviso de copyright de MARS. Si `Mars4_5.jar` está en otra carpeta, sustituir su nombre por la ruta correspondiente.

**Desde la interfaz gráfica:** abrir MARS 4.5, seleccionar **File > Open**, elegir el archivo `.asm`, ejecutar **Assemble (F3)** y después **Run (F5)**. La salida aparece en **Run I/O**.

### Pruebas automáticas

```bash
python -m unittest pruebas.py -v
```

## Estructura del proyecto

```text
main.py                    Punto de entrada y opciones de consola
lexer.py                   Fase 1: análisis léxico
sintactico.py              Fase 2: análisis sintáctico y AST
semantico.py               Fase 3: ámbitos, símbolos y tipos
intermedio.py              Fase 4A: cuádruplos
mips.py                    Fase 4B: generación MIPS
compilador.py              Entrada alternativa del compilador
pruebas.py                 Pruebas automáticas
GRAMATICA.md               Gramática empleada por el analizador
ejemplos/                  Ejemplos adicionales de código fuente
  errores_lexicos.txt      Errores léxicos
  errores_sintacticos_varios.txt  Errores sintácticos
  error_sintactico.txt
  funciones_y_for.txt
  if_sin_llaves.txt
  valido.txt
.gitignore                 Exclusión de cachés y entornos virtuales
tests/
  caso_valido.txt          Promedio de tres notas mediante una función
  caso_valido.asm          MIPS generado para ese programa
  caso_valido_cuadruplos.txt  Salida de sus cuádruplos
  caso_recursion.txt       Factorial recursivo con ciclo while e if
  caso_recursion.asm       MIPS generado para ese programa
  caso_error_division.txt División entre cero
  caso_error_division.asm MIPS generado para ese programa
  ciclos.txt               Ejemplo de ciclos y condiciones
  ciclos.asm               Ensamblador del ejemplo de ciclos
  errores_semanticos.txt   Ejemplo de errores semánticos
  float_y_cadena.txt       Ejemplo de flotantes y cadenas
  capturas/
    caso valido.png
    caso de recursion.png
    caso_error_division.png
    Compilacion caso valido.png
    Compilacion caso valido 2.png
```

Las evidencias de ejecución en MARS 4.5 y del código intermedio se encuentran en `tests/capturas/` y se muestran en la sección Casos de prueba.

## Resumen de las fases

```text
Código fuente → Lexer → Tokens → Parser → AST → Semántico
                                                ↓
                                      AST decorado + símbolos
                                                ↓
                                      Código intermedio
                                                ↓
                                         Cuádruplos
                                                ↓
                                      Ensamblador MIPS → MARS
```

| Fase | Entrada | Salida | Comprobación principal |
|---|---|---|---|
| 1. Léxico | Código fuente | Tokens | Caracteres no reconocidos, cadenas o comentarios sin cerrar. |
| 2. Sintáctico | Tokens | AST | Estructura del programa y recuperación de errores en modo pánico. |
| 3. Semántico | AST | AST decorado y tabla de símbolos | Declaraciones, ámbitos, compatibilidad de tipos, funciones y `return`. |
| 4A. Intermedio | AST decorado | Cuádruplos | Traducción de expresiones, `if`, `while`, `for`, llamadas y retornos. |
| 4B. MIPS | Cuádruplos | Archivo `.asm` | Traducción a ensamblador y comprobaciones en ejecución. |

Las fases posteriores no se generan si se detectan errores en una fase anterior.

## Fase 1: Análisis léxico

`lexer.py` implementa la clase `Lexer`. Su lista `TOKEN_SPECIFICATION` define los patrones con expresiones regulares del módulo `re`, organizados por prioridad. `tokenize()` devuelve tokens con tipo, lexema, línea y columna, y una lista de errores léxicos.

| Categoría | Tokens o ejemplos |
|---|---|
| Palabras reservadas | `int`, `float`, `void`, `if`, `else`, `while`, `for`, `return`, `print`, `true`, `false` y otros tipos. |
| Identificadores | `ID` |
| Literales | `INT_LITERAL`, `FLOAT_LITERAL`, `STRING_LITERAL` |
| Operadores | `OP_ARITH`, `OP_REL`, `OP_ASSIGN`, `OP_LOGIC` |
| Delimitadores | Paréntesis, llaves, corchetes, coma y punto y coma. |
| Elementos ignorados | Espacios y comentarios `// ...` y `/* ... */`. |

Se reportan los errores de carácter desconocido, cadena sin cerrar y comentario multilínea sin cerrar; el analizador puede continuar buscando otros errores léxicos.

Para observarlos:

```bash
python main.py ejemplos/errores_lexicos.txt --tokens
```

## Fase 2: Análisis sintáctico

`sintactico.py` contiene la clase `Parser`, que utiliza **descenso recursivo** para reconocer declaraciones, funciones, parámetros, llamadas, expresiones, bloques, `if/else`, `while`, `for` y `return`. Construye un árbol de sintaxis abstracta mediante nodos `ASTNode`.

El método `parse()` recorre el programa y, cuando encuentra un error, la función `synchronize()` aplica recuperación en **modo pánico** para continuar hasta un punto de sincronización, como `;`, `}` o el inicio de otra sentencia.

```bash
python main.py tests/caso_valido.txt --ast
python main.py ejemplos/errores_sintacticos_varios.txt --ast
```

El documento `GRAMATICA.md` describe la gramática utilizada en este proyecto.

## Fase 3: Análisis semántico

`semantico.py` implementa `SemanticAnalyzer` y `SymbolTable`. La tabla permite abrir y cerrar ámbitos, declarar símbolos y buscar identificadores desde el ámbito actual hacia los exteriores. Se registran las funciones antes de recorrer sus cuerpos para admitir llamadas recursivas.

Entre las comprobaciones se encuentran: variables no declaradas, redeclaraciones, asignaciones incompatibles, operaciones con tipos incompatibles, cantidad o tipos incorrectos de argumentos y valores de retorno incorrectos.

Los visitantes del analizador asignan `node.type` a las expresiones. El AST decorado se utiliza internamente para generar el código intermedio. En la versión actual, `--ast` imprime el árbol sintáctico sin mostrar las anotaciones de tipo de las expresiones; `--tabla` permite consultar los símbolos registrados y sus tipos.

```bash
python main.py tests/caso_valido.txt --ast --tabla
python main.py tests/errores_semanticos.txt --tabla
```

La compatibilidad permite, por ejemplo, promover `int` a `float`; en cambio, asignar un `float` a un `int` genera error. Un tipo `error` evita repetir errores derivados de una misma expresión incorrecta.

## Fase 4A: Código intermedio

`intermedio.py` transforma el AST decorado en instrucciones de tres direcciones representadas como cuádruplos `(op, arg1, arg2, resultado)`. Para organizar el flujo utiliza temporales (`__t1`, `__t2`, etc.) y etiquetas (`L1`, `L2`, etc.).

### Conjunto de instrucciones

| Operación | Significado |
|---|---|
| `=` | Asignación. |
| `+`, `-`, `*`, `/` | Aritmética. |
| `<`, `>`, `<=`, `>=`, `==`, `!=` | Comparación. |
| `neg` | Menos unario. |
| `itof` | Conversión de entero a flotante. |
| `label`, `goto`, `if_false` | Etiquetas, saltos y condiciones. |
| `param`, `call` | Paso de argumentos y llamadas a funciones. |
| `return` | Retorno de una función. |
| `func`, `end_func` | Inicio y final de una función. |
| `halt` | Terminación del programa. |

### Ejemplo comentado

Código de `tests/caso_valido.txt`:

```c
int promedio(int a, int b, int c) {
    return (a + b + c) / 3;
}

int main() {
    int nota1 = 8;
    int nota2 = 9;
    int nota3 = 10;
    int resultado = promedio(nota1, nota2, nota3);
    imprimir(resultado);
    return 0;
}
```

La compilación reconoce 66 tokens, procesa 2 sentencias principales, no reporta errores semánticos y genera los siguientes 21 cuádruplos (con comentarios explicativos):

```text
#  | op       | arg1      | arg2    | resultado
---+----------+-----------+---------+----------
0  | call     | main      | 0       |             # llama a main
1  | halt     |           |         |             # termina el programa
2  | func     | promedio  | a, b, c |             # inicio de promedio
3  | +        | a         | b       | __t1        # suma parcial
4  | +        | __t1      | c       | __t2        # suma las tres notas
5  | /        | __t2      | 3       | __t3        # calcula el promedio
6  | return   | __t3      |         |             # retorna el promedio
7  | end_func |           |         |             # fin de promedio
8  | func     | main      |         |             # inicio de main
9  | =        | 8         |         | nota1
10 | =        | 9         |         | nota2
11 | =        | 10        |         | nota3
12 | param    | nota1     |         |             # primer argumento
13 | param    | nota2     |         |             # segundo argumento
14 | param    | nota3     |         |             # tercer argumento
15 | call     | promedio  | 3       | __t4        # llama a promedio
16 | =        | __t4      |         | resultado   # almacena el retorno
17 | param    | resultado |         |
18 | call     | imprimir  | 1       |             # imprime 9
19 | return   | 0         |         |
20 | end_func |           |         |             # fin de main
```

Para consultar nuevamente los cuádruplos:

```bash
python main.py tests/caso_valido.txt --cuadruplos
```

Para guardar o actualizar la salida completa en `tests/caso_valido_cuadruplos.txt`:

```bash
python main.py tests/caso_valido.txt --cuadruplos > tests/caso_valido_cuadruplos.txt
```

## Fase 4B: Código objeto MIPS

`mips.py` contiene `MipsGenerator`, que traduce los cuádruplos a instrucciones MIPS32. Las variables globales se guardan en `.data` y los parámetros, variables locales y temporales de una función se ubican en la pila respecto al registro `$fp`.

### Convención de llamadas y registro de activación

- `param`: coloca el argumento en la pila usando espacios de 8 bytes.
- `call`: realiza la llamada mediante `jal` y, al regresar, libera los argumentos; el valor de retorno entero se obtiene de `$v0`.
- `return`: coloca el resultado en el registro correspondiente y salta al epílogo de la función.
- Cada nueva llamada crea su propio registro de activación, lo que permite la recursión.

Prólogo de función empleado por el generador:

```asm
addi $sp, $sp, -16
sw   $ra, 8($sp)
sw   $fp, 0($sp)
move $fp, $sp
# Si hay variables locales o temporales, se reserva su espacio.
```

Diagrama esquemático del registro de activación de `promedio(a, b, c)` según la convención descrita; las direcciones más altas están arriba:

```text
             ┌────────────────────────────┐
$fp + 32     │ a (parámetro 0)             │
$fp + 24     │ b (parámetro 1)             │
$fp + 16     │ c (parámetro 2)             │
             ├────────────────────────────┤
$fp + 8      │ $ra guardado                │
$fp + 0      │ $fp anterior                │ ← $fp
             ├────────────────────────────┤
$fp - 8      │ __t1                        │
$fp - 16     │ __t2                        │
$fp - 24     │ __t3                        │ ← $sp
             └────────────────────────────┘
```

Cada posición indicada corresponde a una ranura de 8 bytes. Los argumentos se ubican en posiciones positivas de `$fp` y los valores locales en posiciones negativas.

### Traducción de operaciones

| Cuádruplo | Instrucción MIPS característica |
|---|---|
| Suma, resta, multiplicación | `add`, `sub`, `mul` |
| División entera | Verificación de cero, `div` y `mflo` |
| Comparaciones | `slt`, `sgt`, `sle`, `sge`, `seq`, `sne` |
| Menos unario | `neg` |
| `if_false` | `beq` hacia una etiqueta |
| Llamada | `jal` |
| Retorno | `jr $ra` después de restaurar el registro |

### Errores de ejecución

El ensamblador generado contiene comprobaciones y mensajes para estos casos:

| Situación | Mensaje previsto |
|---|---|
| División entre cero | `[ERROR DE EJECUCION] Division entre cero` |
| Más de 1000 llamadas anidadas | `[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas` |
| Función no `void` que termina sin retornar | `[ERROR DE EJECUCION] La funcion 'nombre' termino sin retornar un valor` |

La división entre cero está comprobada en MARS 4.5. Los otros dos errores de ejecución deben verificarse con sus respectivos casos antes de la defensa.

## Casos de prueba

| Archivo | Propósito | Resultado obtenido en MARS 4.5 |
|---|---|---|
| `tests/caso_valido.txt` | Promedio de 8, 9 y 10 mediante una función. | `9` |
| `tests/caso_recursion.txt` | Factorial recursivo con un ciclo `while` del 1 al 5. | `1`, `2`, `6`, `24`, `120` |
| `tests/caso_error_division.txt` | División entre cero. | `Antes de dividir` y `[ERROR DE EJECUCION] Division entre cero`. |

Otros archivos disponibles:

- `ejemplos/errores_lexicos.txt`: errores léxicos.
- `ejemplos/errores_sintacticos_varios.txt`: varios errores sintácticos en una ejecución.
- `tests/errores_semanticos.txt`: ejemplo con varios errores semánticos.
- `tests/ciclos.txt`: ciclos `for`, `while` y condiciones.
- `tests/float_y_cadena.txt`: operaciones con flotantes y cadenas.

### Evidencias de ejecución y compilación

#### Caso válido: promedio de tres notas

Resultado: `9`.

![Promedio de tres notas en MARS](tests/capturas/caso%20valido.png)

#### Caso de recursión: factorial con ciclo while

Resultados: `1`, `2`, `6`, `24` y `120`.

![Factorial recursivo y ciclo while en MARS](tests/capturas/caso%20de%20recursion.png)

#### Caso de error: división entre cero

El programa imprime el mensaje de error y finaliza de forma controlada.

![División entre cero en MARS](tests/capturas/caso_error_division.png)

#### Código intermedio del caso válido

Evidencias de las fases de compilación y de la tabla completa de los 21 cuádruplos.

![Fases de compilación del caso válido](tests/capturas/Compilacion%20caso%20valido.png)

![Tabla completa de los 21 cuádruplos](tests/capturas/Compilacion%20caso%20valido%202.png)

> La gramática de `GRAMATICA.md` es la utilizada por nuestro compilador; su documentación se elaboró para este proyecto. Los resultados de los tres casos obligatorios fueron comprobados en MARS 4.5 y se documentan en las capturas anteriores.
