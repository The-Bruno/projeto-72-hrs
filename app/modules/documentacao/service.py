"""Coordenação somente leitura. Fixtures de decisão pertencem ao Motor."""
from app.infrastructure.service import UseCases
from app.modules.documentacao.catalogo import catalogo, selecionar, VERSAO, AVISO
from app.modules.documentacao.clients import ClienteDocumentacao
from app.modules.documentacao.grafos import compor
from app.modules.documentacao.layout import paginar
from app.modules.documentacao.schemas import CenarioGraficoDTO
from app.shared.errors import require, DomainError


class ServicoDocumentacao(UseCases):
    async def listar(self,ctx,versao):
        self.validar_versao(versao)
        return dict(versao=VERSAO,aviso=AVISO,cenarios=catalogo(),formato_pagina='A3_PAISAGEM',
                    finalidade='EDUCACIONAL',fonte_minima_pt=11)

    @staticmethod
    def validar_versao(versao):
        require(not versao or versao==VERSAO,409,'VERSAO_INDISPONIVEL','Versão do catálogo indisponível.')

    async def montar(self,ctx,scenario,product=None,version=None,policy=None,contracts=None):
        self.validar_versao(version);item,product=selecionar(scenario,product)
        client=ClienteDocumentacao(self.http)
        contracts=contracts or await client.contratos(ctx)
        evaluation=await client.avaliar(ctx,scenario,product,policy)
        try:
            return CenarioGraficoDTO.model_validate(paginar(compor(item,product,evaluation,contracts))).model_dump()
        except (ValueError,OSError) as exc:
            raise DomainError(503,'DOCUMENTO_INDISPONIVEL','Não foi possível compor o documento. Tente novamente.') from exc

    async def exportar(self,ctx,body):
        from app.modules.documentacao.pdf import gerar_pdf
        self.validar_versao(body.versao_catalogo)
        require(len(set(body.cenario_ids))==len(body.cenario_ids),422,'SELECAO_INVALIDA','Não repita cenários.')
        require(set(body.modalidades)<=set(body.cenario_ids),422,'SELECAO_INVALIDA','Modalidades devem pertencer à seleção.')
        for sid in body.cenario_ids:selecionar(sid,body.modalidades.get(sid))
        contracts=await ClienteDocumentacao(self.http).contratos(ctx)
        graphs=[await self.montar(ctx,sid,body.modalidades.get(sid),contracts=contracts) for sid in body.cenario_ids]
        try:return gerar_pdf(graphs)
        except (ValueError,OSError,RuntimeError) as exc:
            raise DomainError(503,'PDF_INDISPONIVEL','Não foi possível gerar o PDF. Tente novamente.') from exc
