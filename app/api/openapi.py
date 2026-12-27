"""Transporte HTTP · openapi."""
from fastapi.openapi.utils import get_openapi
from fastapi.routing import iter_route_contexts

def configure_openapi(app):

    def openapi_30():
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(title=app.title, version=app.version, openapi_version='3.0.3', routes=app.routes)

        def convert(value):
            if isinstance(value, list):
                return [convert(v) for v in value]
            if not isinstance(value, dict):
                return value
            value = {k: convert(v) for k, v in value.items()}
            if value.get('type') == 'null':
                # OpenAPI 3.0 has nullable instead of the JSON Schema null type.
                value.update(type='object', nullable=True, enum=[None])
            if 'propertyNames' in value:
                names = value.pop('propertyNames')['enum']
                item_schema = value.get('additionalProperties', {})
                value['properties'] = {name: dict(item_schema) for name in names}
                value['additionalProperties'] = False
            for boundary, base in [('exclusiveMinimum', 'minimum'), ('exclusiveMaximum', 'maximum')]:
                if boundary in value and (not isinstance(value[boundary], bool)):
                    value[base] = value[boundary]
                    value[boundary] = True
            if 'const' in value:
                value['enum'] = [value.pop('const')]
            if 'anyOf' in value:
                alternatives = value['anyOf']
                non_null = [v for v in alternatives if not (v.get('type') == 'null' or (v.get('nullable') and v.get('enum') == [None]))]
                if len(non_null) != len(alternatives):
                    value['nullable'] = True
                    value.pop('anyOf')
                    if len(non_null) == 1:
                        value.update(non_null[0])
                    else:
                        value['anyOf'] = non_null
            return value
        from app.api.documentation import enrich_openapi
        # A inclusão de routers pode ser adiada; não presumir uma lista plana de rotas.
        app.openapi_schema = enrich_openapi(convert(schema), iter_route_contexts(app.routes))
        from app.infrastructure.http.documentation import documentar_servicos
        documentar_servicos(app.openapi_schema)
        return app.openapi_schema
    app.openapi = openapi_30
