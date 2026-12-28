"""Registro das rotas de cada squad. Rota nova entra no rotas.py do squad, sem mexer aqui."""


def register_squads(app, operations, transport, client, changed, client_ip):
    from app.squads.s1_consentimento import rotas as s1
    from app.squads.s2_perfil import rotas as s2
    from app.squads.s3_painel import rotas as s3
    from app.squads.s4_ofertas import rotas as s4
    from app.squads.s5_contratos import rotas as s5
    for module in (s1, s2, s3, s4, s5):
        app.include_router(module.build_router(operations, transport, client, changed, client_ip))
