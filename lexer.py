import re
from typing import List, Tuple, NamedTuple

# ESTRUCTURAS DE DATOS
class Token(NamedTuple):

    type: str
    value: str
    line: int
    column: int

class LexicalError(NamedTuple):

    message: str
    char: str
    line: int
    column: int

# ANALIZADOR LÉXICO
class Lexer:

    # PATRONES DE TOKENS
    TOKEN_SPECIFICATION = [

        ('NEWLINE',             r'\n'),
        ('SKIP',                r'[ \t\r]+'),
        ('COMMENT_SINGLE',      r'//[^\n]*'),
        ('COMMENT_MULTI',       r'/\*[\s\S]*?\*/'),
        ('UNTERMINATED_COMMENT', r'/\*[\s\S]*\Z'),

        ('STRING_LITERAL',      r'"(?:\\[^\n]|[^"\\\n])*"|\'(?:\\[^\n]|[^\'\\\n])*\''),
        ('UNTERMINATED_STRING', r'"(?:\\[^\n]|[^"\\\n])*|\'(?:\\[^\n]|[^\'\\\n])*'),
        ('FLOAT_LITERAL',       r'(?:\d+\.\d+|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+'),
        ('INT_LITERAL',         r'\d+'),

        ('KEYWORD', r'\b(?:int|float|double|char|boolean|str|string|void|if|else|while|for|return|print|true|false)\b'),
        ('ID',                  r'[A-Za-z_][A-Za-z0-9_]*'),

        ('OP_REL',              r'==|!=|<=|>=|<>|<|>'),
        ('OP_ASSIGN',           r'='),
        ('OP_LOGIC',            r'&&|\|\||!'),
        ('OP_ARITH',            r'[+\-*/%]'),

        ('DELIM_SEMICOLON',     r';'),
        ('DELIM_COMMA',         r','),
        ('DELIM_LPAREN',        r'\('),
        ('DELIM_RPAREN',        r'\)'),
        ('DELIM_LBRACE',        r'\{'),
        ('DELIM_RBRACE',        r'\}'),
        ('DELIM_LBRACKET',      r'\['),
        ('DELIM_RBRACKET',      r'\]'),
        ('DELIM_COLON',         r':'),

        ('MISMATCH',            r'.'),
    ]

    # PALABRAS RESERVADAS
    KEYWORD_MAP = {
        'int': 'PR_INT',
        'float': 'PR_FLOAT',
        'double': 'PR_DOUBLE',
        'char': 'PR_CHAR',
        'boolean': 'PR_BOOLEAN',
        'str': 'PR_STR',
        'string': 'PR_STRING',
        'void': 'PR_VOID',
        'if': 'PR_IF',
        'else': 'PR_ELSE',
        'while': 'PR_WHILE',
        'for': 'PR_FOR',
        'return': 'PR_RETURN',
        'print': 'PR_PRINT',
        'true': 'PR_TRUE',
        'false': 'PR_FALSE',
    }

    def __init__(self, code: str):
        self.code = code
        tok_regex = '|'.join(
            f'(?P<{nombre}>{patron})'
            for nombre, patron in self.TOKEN_SPECIFICATION
        )
        self.regex = re.compile(tok_regex)

    # RECONOCIMIENTO DE TOKENS
    def tokenize(self) -> Tuple[List[Token], List[LexicalError]]:

        tokens: List[Token] = []
        errors: List[LexicalError] = []
        line_num = 1
        line_start = 0

        for mo in self.regex.finditer(self.code):
            kind = mo.lastgroup
            value = mo.group()
            position = mo.start()
            col_num = position - line_start + 1

            if kind == 'NEWLINE':
                line_num += 1
                line_start = mo.end()
                continue

            if kind in ('SKIP', 'COMMENT_SINGLE'):
                continue

            if kind in ('COMMENT_MULTI', 'UNTERMINATED_COMMENT'):
                if kind == 'UNTERMINATED_COMMENT':
                    errors.append(LexicalError(
                        'Comentario multilínea sin cerrar', value, line_num, col_num
                    ))

                line_count = value.count('\n')
                if line_count:
                    line_num += line_count
                    line_start = position + value.rfind('\n') + 1
                continue

            if kind == 'KEYWORD':
                kind = self.KEYWORD_MAP[value]
            elif kind == 'UNTERMINATED_STRING':
                errors.append(LexicalError(
                    'Cadena de texto sin cerrar', value, line_num, col_num
                ))
                continue
            elif kind == 'MISMATCH':
                errors.append(LexicalError(
                    'Carácter no reconocido', value, line_num, col_num
                ))
                continue

            tokens.append(Token(kind, value, line_num, col_num))

        return tokens, errors

# LISTA DE TOKENS
def analizar_lexicamente(codigo_fuente: str) -> List[Tuple[str, str]]:
    tokens, errores = Lexer(codigo_fuente).tokenize()
    if errores:
        error = errores[0]
        raise SyntaxError(
            f"Error léxico: {error.message} {error.char!r} "
            f"en línea {error.line}, columna {error.column}"
        )
    return [(token.type, token.value) for token in tokens]

# PRUEBAS
if __name__ == '__main__':
    ejemplos = [
        (
            'Ejemplo 1: código válido',
            'int contador = 10;\n'
            'float precio = 25.75;\n'
            'if (contador >= 5) {\n'
            '    print("Correcto");\n'
            '}'
        ),
        (
            'Ejemplo 2: código con errores',
            '// Comentario de una línea\n'
            'int x = 3;\n'
            'mensaje = "Texto sin cerrar\n'
            'x = 4 @ 2;\n'
            '/* Comentario sin cerrar'
        ),
    ]

    for titulo, codigo in ejemplos:
        print(f'\n--- {titulo} ---')
        print(codigo)
        tokens, errores = Lexer(codigo).tokenize()

        print('\nTOKENS:')
        for token in tokens:
            print(f'  ({token.type}, {token.value!r})'
                  f'  [línea {token.line}, columna {token.column}]')

        print('\nERRORES:')
        if not errores:
            print('  Ninguno')
        for error in errores:
            print(f'  {error.message}: {error.char!r}'
                  f'  [línea {error.line}, columna {error.column}]')
