"""Composition root: serviços recebem infraestrutura, nunca outro serviço."""
from app.modules.operacoes_bancarias.service import ServicoOperacoes
from app.modules.entrada import ServicoEntrada
from app.modules.consentimentos.service import ServicoConsentimentos
from app.modules.emprestimos.service import ServicoEmprestimos
from app.modules.painel_dividas.service import ServicoCapacidades
from app.modules.motor_credito.service import ServicoMotor
from app.modules.ofertas.service import ServicoOfertas
from app.modules.pix.service import ServicoPix
from app.modules.cartoes.service import ServicoCartoes
from app.modules.fontes_externas.service import ServicoExternas
from app.infrastructure.demo.service import ServicoDemo
from app.infrastructure.audit.service import ServicoAuditoria
from app.infrastructure.tracing.service import ServicoObservabilidade
from app.modules.documentacao.service import ServicoDocumentacao

class ApplicationServices:
    def __init__(self,store,transport):
        self.operacoes=ServicoOperacoes(store,transport)
        self.entrada=ServicoEntrada(store,transport)
        self.consentimentos=ServicoConsentimentos(store,transport)
        self.emprestimos=ServicoEmprestimos(store,transport)
        self.capacidades=ServicoCapacidades(store,transport)
        self.motor=ServicoMotor(store,transport)
        self.ofertas=ServicoOfertas(store,transport)
        self.pix=ServicoPix(store,transport)
        self.cartoes=ServicoCartoes(store,transport)
        self.externas=ServicoExternas(store,transport)
        self.demo=ServicoDemo(store,transport)
        self.auditoria=ServicoAuditoria(store,transport)
        self.observabilidade=ServicoObservabilidade(store,transport)
        self.documentacao=ServicoDocumentacao(store,transport)
