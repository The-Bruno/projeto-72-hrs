"""Validação estática da propriedade lógica; SQLite continua um banco compartilhado."""
import ast
import re


def violacoes(text, owner, ownership):
    tree=ast.parse(text)
    errors=[]
    table_owner={table:service for service,tables in ownership.items() for table in tables}
    for node in ast.walk(tree):
        if isinstance(node,ast.ImportFrom):
            imported=node.module or ''
            match=re.match(r'app\.modules\.([^\.]+)(?:\.|$)',imported)
            if match and match[1]!=owner:
                errors.append('import de outro domínio: '+imported)
        elif isinstance(node,ast.Import):
            for alias in node.names:
                match=re.match(r'app\.modules\.([^\.]+)(?:\.|$)',alias.name)
                if match and match[1]!=owner:errors.append('import de outro domínio: '+alias.name)
        elif isinstance(node,ast.Constant) and isinstance(node.value,str):
            value=node.value
            # Literais SQL, inclusive JOIN/subconsulta, e o nome estático de insert().
            if re.search(r'\b(SELECT|INSERT|UPDATE|DELETE|CREATE\s+VIEW)\b',value,re.I):
                for table in re.findall(r'\b(?:FROM|JOIN|INTO|UPDATE)\s+["`\[]?(\w+)',value,re.I):
                    if table in table_owner and table_owner[table]!=owner:
                        errors.append('SQL de outro domínio: '+table)
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='insert' and len(node.args)>1:
            table=node.args[1]
            if isinstance(table,ast.Constant) and table.value in table_owner and table_owner[table.value]!=owner:
                errors.append('insert de outro domínio: '+table.value)
    return errors
