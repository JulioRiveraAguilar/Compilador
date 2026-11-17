import argparse
from pathlib import Path

from lexer import Lexer
from sintactico import Parser

# ANÁLISIS DEL CÓDIGO
def analizar(codigo: str, mostrar_tokens: bool = False,
             mostrar_ast: bool = False) -> bool:

    print("ANÁLISIS LÉXICO")
    tokens, lexical_errors = Lexer(codigo).tokenize()

    if mostrar_tokens:
        print("\nTOKENS:")
        for token in tokens:
            print(
                f"  {token.type:<18} {token.value!r:<20} "
                f"[línea {token.line}, columna {token.column}]"
            )

    if lexical_errors:
        print("\nERRORES LÉXICOS:")
        for error in lexical_errors:
            print(
                f"  {error.message}: {error.char!r} "
                f"[línea {error.line}, columna {error.column}]"
            )
        print("\nNo se realiza el análisis sintáctico porque existen errores léxicos.")
        return False

    print(f"  Correcto: {len(tokens)} token(s) reconocido(s).")

    print("\nANÁLISIS SINTÁCTICO")
    ast, syntax_errors = Parser(tokens).parse()

    if syntax_errors:
        print("ERRORES SINTÁCTICOS:")
        for error in syntax_errors:
            print(
                f"  {error.message} "
                f"[línea {error.line}, columna {error.column}]"
            )
        print(f"  Total: {len(syntax_errors)} error(es) sintáctico(s).")
        if mostrar_ast:
            print("\nÁRBOL PARCIAL (se omiten las construcciones con errores):")
            print(ast.pretty())
        return False

    print(f"  Correcto: {len(ast.children)} sentencia(s) principal(es).")
    if mostrar_ast:
        print("\nÁRBOL DE SINTAXIS ABSTRACTA (AST):")
        print(ast.pretty())

    print("\nAnálisis finalizado: no se encontraron errores léxicos ni sintácticos.")
    return True

# EJECUCIÓN
def main() -> None:
    cli = argparse.ArgumentParser(
        description="Compiladores: análisis léxico y sintáctico"
    )
    cli.add_argument(
        "archivo", nargs="?",
        help="Archivo de código fuente que se analizará"
    )
    cli.add_argument("--tokens", action="store_true", help="Mostrar los tokens")
    cli.add_argument("--ast", action="store_true", help="Mostrar el árbol AST")
    args = cli.parse_args()

    if args.archivo:
        path = Path(args.archivo)
    else:
        path = Path(__file__).resolve().parent / "ejemplos" / "valido.txt"

    try:
        codigo = path.read_text(encoding="utf-8")
    except OSError as exc:
        cli.error(f"No se puede leer el archivo {path}: {exc}")

    print(f"Archivo: {path}\n")
    correcto = analizar(codigo, args.tokens, args.ast)
    raise SystemExit(0 if correcto else 1)

if __name__ == "__main__":
    main()
