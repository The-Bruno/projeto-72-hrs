"""Relógio único da demonstração.

agora()       data de negócio (simulada): vencimentos, carência, validade e ordem dos eventos.
agora_real()  hora real do servidor: usada só em `registrado_em`, como prova de quando foi gravado.

O deslocamento fica salvo na tabela `relogio_demo`; reiniciar o servidor não volta no tempo.
Vale para o processo inteiro, porque a demonstração roda um banco por processo.
"""
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone

BASE = datetime(2027, 7, 1, 9, 41, 0, tzinfo=timezone.utc)
_horas = 0


def definir(horas):
    global _horas
    _horas = int(horas)


def horas():
    return _horas


def agora():
    return BASE + timedelta(hours=_horas)


def iso(momento):
    return momento.isoformat().replace('+00:00', 'Z')


def agora_iso():
    return iso(agora())


def agora_real():
    return iso(datetime.now(timezone.utc))


def hoje():
    return agora().date()


def somar_meses(dia, meses):
    total = dia.year * 12 + dia.month - 1 + meses
    ano, mes = divmod(total, 12)
    return date(ano, mes + 1, min(dia.day, monthrange(ano, mes + 1)[1]))


def fim_do_mes(dia):
    return dia.replace(day=monthrange(dia.year, dia.month)[1])


def fim_do_mes_anterior(dia):
    return dia.replace(day=1) - timedelta(days=1)


def fechamentos_entre(inicio, fim):
    """Últimos dias de mês em inicio <= dia < fim: os meses que fecharam nesse intervalo."""
    dias = []
    dia = fim_do_mes(inicio)
    while dia < fim:
        dias.append(dia)
        dia = fim_do_mes(dia + timedelta(days=1))
    return dias


def dias_desde(texto):
    """Dias corridos entre uma data gravada (AAAA-MM-DD) e hoje; zero se vazia ou futura."""
    if not texto:
        return 0
    return max(0, (hoje() - date.fromisoformat(texto[:10])).days)
