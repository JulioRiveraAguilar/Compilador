# Gramatica implementada

Gramatica del lenguaje educativo usado por este proyecto.Estas reglas documentan exactamente
las construcciones implementadas para integrar las fases.

```text
programa            -> sentencia*
sentencia           -> declaracion | funcion | if | while | for | return | bloque
                     | expresion ';' | ';' | print
funcion             -> tipo ID '(' parametros? ')' bloque
parametros          -> parametro (',' parametro)*
parametro           -> tipo ID
tipo                -> 'int' | 'float' | 'string' | 'void'
                     | 'double' | 'str' | 'char' | 'boolean'
declaracion         -> tipo variable (',' variable)* ';'
variable            -> ID ('=' expresion)?
if                  -> 'if' '(' expresion ')' sentencia ('else' sentencia)?
while               -> 'while' '(' expresion ')' sentencia
for                 -> 'for' '(' inicio expresion? ';' expresion? ')' sentencia
inicio              -> declaracion | expresion ';' | ';'
return              -> 'return' expresion? ';'
bloque              -> '{' sentencia* '}'
print               -> 'print' '(' argumentos? ')' ';'
argumentos          -> expresion (',' expresion)*
expresion           -> asignacion
asignacion          -> logica_or ('=' asignacion)?
logica_or           -> logica_and ('||' logica_and)*
logica_and          -> igualdad ('&&' igualdad)*
igualdad            -> relacional (('==' | '!=' | '<>') relacional)*
relacional          -> suma (('<' | '>' | '<=' | '>=') suma)*
suma                -> producto (('+' | '-') producto)*
producto            -> unaria (('*' | '/' | '%') unaria)*
unaria              -> ('+' | '-' | '!') unaria | primaria
primaria            -> INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL
                     | 'true' | 'false' | ID | ID '(' argumentos? ')'
                     | '(' expresion ')'
```

Las funciones se declaran en el ambito global. La asignacion requiere un identificador a la izquierda. `void` solamente
puede utilizarse como retorno de funcion; el analisis semantico rechaza
variables o parametros de tipo `void`.

La funcion incorporada `imprimir(...)` acepta varios argumentos y retorna
`void`. `print(...)` se trata como otra forma de invocar `imprimir(...)`.

Para mantener compatibilidad con los ejemplos anteriores, los tipos `double`,
`str`, `char` y `boolean` se normalizan a `float`, `string`, `string` e `int`,
respectivamente. Los valores `true` y `false` se representan como `1` y `0`.

Las comparaciones y las operaciones logicas devuelven `int` (`0` o `1`). Se
permite asignar `int` a `float`, pero no convertir `float` a `int` de forma
implicita. En la generacion de MIPS, `float` se representa como `double`.
