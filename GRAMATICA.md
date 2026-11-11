# Gramática del lenguaje

```text
programa        -> sentencia*
sentencia       -> declaracion | funcion | asignacion | llamada ';'
                 | imprimir | if | while | for | retorno | bloque

tipo            -> 'int' | 'float' | 'double' | 'char' | 'boolean' | 'str'
declaracion     -> tipo declarador (',' declarador)* ';'
declarador      -> ID ('=' expresion)?
funcion         -> tipo ID '(' parametros? ')' bloque
parametros      -> parametro (',' parametro)*
parametro       -> tipo ID
asignacion      -> ID '=' expresion ';'
llamada         -> ID '(' argumentos? ')'
argumentos      -> expresion (',' expresion)*
imprimir        -> 'print' '(' expresion ')' ';'
if              -> 'if' '(' expresion ')' sentencia ('else' sentencia)?
while           -> 'while' '(' expresion ')' sentencia
for             -> 'for' '(' inicializacion expresion? ';' expresion? ')' sentencia
inicializacion  -> declaracion | expresion ';' | ';'
retorno         -> 'return' expresion? ';'
bloque          -> '{' sentencia* '}'

expresion       -> asignacion_exp
asignacion_exp  -> logica_or ('=' asignacion_exp)?
logica_or       -> logica_and ('||' logica_and)*
logica_and      -> igualdad ('&&' igualdad)*
igualdad        -> relacional (('==' | '!=' | '<>') relacional)*
relacional      -> aditiva (('<' | '<=' | '>' | '>=') aditiva)*
aditiva         -> multiplicativa (('+' | '-') multiplicativa)*
multiplicativa  -> unaria (('*' | '/' | '%') unaria)*
unaria          -> ('!' | '+' | '-') unaria | primaria
primaria        -> INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL
                 | 'true' | 'false' | llamada | ID | '(' expresion ')'
```

La asignacion en una expresion requiere un identificador a la izquierda.
Las funciones utilizan un tipo de retorno y un bloque de instrucciones.
Esta es la gramatica que implementa el proyecto, basada en las construcciones de la plantilla.
