import argparse
from pathlib import Path

from lexer import Lexer
from sintactico import Parser
from semantico import SemanticAnalyzer, format_table
from intermedio import IntermediateCodeGenerator, format_code, format_quads
from mips import MipsGenerator


# COMPILADOR

def compile_source(source: str):
    tokens, lexical_errors = Lexer(source).tokenize()
    if lexical_errors:
        return {'tokens': tokens, 'lexical_errors': lexical_errors}
    ast, syntax_errors = Parser(tokens).parse()
    if syntax_errors:
        return {'tokens': tokens, 'ast': ast, 'syntax_errors': syntax_errors}
    analyzer = SemanticAnalyzer()
    table, semantic_errors = analyzer.analyze(ast)
    if semantic_errors:
        return {'tokens': tokens, 'ast': ast, 'table': table, 'semantic_errors': semantic_errors}
    generator = IntermediateCodeGenerator()
    code = generator.generate(ast)
    assembly = MipsGenerator(code, generator.types, generator.return_types).generate()
    return {'tokens': tokens, 'ast': ast, 'table': table, 'code': code, 'assembly': assembly}


def main():
    parser = argparse.ArgumentParser(description='Compilador educativo de cuatro fases')
    parser.add_argument('archivo', nargs='?', default='tests/caso_valido.txt')
    parser.add_argument('--tokens', action='store_true')
    parser.add_argument('--ast', action='store_true')
    parser.add_argument('--tabla', action='store_true')
    parser.add_argument('--intermedio', action='store_true')
    parser.add_argument('--cuadruplos', action='store_true')
    parser.add_argument('--asm', action='store_true')
    parser.add_argument('--salida', '-o', help='Ruta del archivo .asm resultante')
    args = parser.parse_args()
    source_path = Path(args.archivo)
    if not source_path.is_file():
        print(f'No se encontró el archivo: {source_path}')
        return 1
    result = compile_source(source_path.read_text(encoding='utf-8'))
    print('ANÁLISIS LÉXICO')
    if args.tokens:
        for token in result['tokens']:
            print(f'  {token.type:<19} {token.value!r} [línea {token.line}, columna {token.column}]')
    if result.get('lexical_errors'):
        for err in result['lexical_errors']:
            print(f'  Error: {err.message}: {err.char!r} [línea {err.line}, columna {err.column}]')
        return 1
    print(f"  Correcto: {len(result['tokens'])} tokens reconocidos.")
    print('\nANÁLISIS SINTÁCTICO')
    if result.get('syntax_errors'):
        for err in result['syntax_errors']:
            print(f'  Error: {err.message} [línea {err.line}, columna {err.column}]')
        return 1
    print(f"  Correcto: {len(result['ast'].children)} sentencias principales.")
    if args.ast:
        print(result['ast'].pretty())
    print('\nANÁLISIS SEMÁNTICO')
    if result.get('semantic_errors'):
        for err in result['semantic_errors']:
            print(f'  Error: {err.message} [línea {err.line}, columna {err.column}]')
        if args.tabla:
            print(format_table(result['table']))
        return 1
    print('  Correcto: sin errores semánticos.')
    if args.tabla:
        print(format_table(result['table']))
    print('\nCÓDIGO INTERMEDIO')
    print(f"  {len(result['code'])} cuádruplos generados.")
    if args.intermedio:
        print(format_code(result['code']))
    if args.cuadruplos:
        print(format_quads(result['code']))
    output_path = Path(args.salida) if args.salida else source_path.with_suffix('.asm')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(result['assembly'], encoding='utf-8')
    print('\nCÓDIGO MIPS')
    print(f'  Archivo generado: {output_path}')
    if args.asm:
        print(result['assembly'], end='' if result['assembly'].endswith('\n') else '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
