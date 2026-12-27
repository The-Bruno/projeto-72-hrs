"""Classificação de consultas técnicas definida pelo servidor, compartilhada com OpenAPI."""
TECHNICAL_READ_OPERATIONS = frozenset({'health', 'state', 'accounts', 'rules', 'events', 'index', 'docs', 'openapi'})

def is_technical_operation(method, operation_name):
    if operation_name in {'documentacao_catalogo','documentacao_fluxograma','documentacao_pdf',
                          'documentacao_contratos','motor_cenario_didatico'}:
        return True
    return method == 'GET' and operation_name in TECHNICAL_READ_OPERATIONS
