"""Jornadas renderizadas com a base simples e servidor HTTP real."""
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright,expect

@pytest.fixture(scope='module')
def browser():
    with sync_playwright() as p:
        browser=p.chromium.launch()
        try:yield browser
        finally:browser.close()

@pytest.fixture
def page(browser,demo):
    page=browser.new_page(viewport={'width':1920,'height':1080})
    page.set_default_timeout(10000)
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(demo.url);page.wait_for_function('state.clients.length === 3')
    try:yield page
    finally:
        assert errors==[]
        page.close()

def enter(page):
    page.get_by_role('button',name='Entrar',exact=True).click()
    page.locator('.home-top').wait_for()

def test_ca83_ca87_login_has_real_http_children_and_no_offer_notice(page):
    assert page.get_by_text('Olá, Carlos Devedor',exact=True).is_visible()
    assert page.locator('#flow-blocks .flow-block').count()==0
    enter(page)
    expect(page.locator('#flow-blocks .flow-block')).to_have_count(3)
    assert '/api/v1/sessao/entrar' in page.locator('#flow-blocks').inner_text()
    assert '/api/v1/clientes/1/contas' in page.locator('#flow-blocks').inner_text()
    assert page.locator('#offer-notice').count()==0
    assert page.get_by_role('button',name='Depositar',exact=True).count()==0
    assert page.get_by_role('button',name='Sacar',exact=True).count()==0
    expect(page.locator('.quick-actions button')).to_have_count(4)
    assert '1000.00' in page.locator('#response-json').inner_text()

def test_ca91_menu_without_deposit_withdraw_and_pix_flow(page):
    enter(page)
    page.locator('#home-menu').click()
    expect(page.locator('.menu-row span')).to_have_text(['Início','Meu perfil','Minhas contas','Extrato','Pix','Cartões e limites','Empréstimos e parcelas'])
    page.locator('.menu-row[data-action="pix"]').click()
    page.get_by_role('button',name='Conferir destinatário',exact=True).click()
    page.get_by_role('button',name='Sim, confirmar Pix',exact=True).click()
    page.get_by_role('button',name='Ver extrato',exact=True).click()
    expect(page.locator('.phone-body')).to_contain_text('975,00')
    expect(page.locator('.phone-body')).to_contain_text('Pix enviado')

def test_ca83_ca86_without_account_can_read_cards_and_loans(page, without_account):
    page.get_by_role('button',name='Trocar',exact=True).click()
    page.locator('[data-client="3"]').click();enter(page)
    expect(page.get_by_role('button',name='Pix',exact=True)).to_be_disabled()
    page.get_by_role('button',name='Cartões',exact=True).click()
    expect(page.locator('.phone-body')).to_contain_text('5.000,00')
    page.get_by_role('button',name='Voltar',exact=True).first.click()
    page.get_by_role('button',name='Empréstimos',exact=True).click()
    page.locator('[data-action="contracts"]').click()
    page.get_by_role('button',name='Visualizar parcelas ›',exact=True).click()
    expect(page.locator('.phone-body .contract-item')).to_have_count(3)
    page.get_by_role('button',name='Voltar',exact=True).first.click()
    expect(page.locator('.phone-body')).to_contain_text('Sem conta de destino')

def test_ca83_multiple_accounts_and_local_android(page):
    enter(page)
    page.get_by_role('button',name='Minhas contas',exact=True).click()
    page.locator('[data-account="2"]').click()
    expect(page.locator('.balance')).to_contain_text('500,00')
    page.get_by_role('button',name='Home — Área de Trabalho',exact=True).click()
    assert page.locator('.desktop-apps button').count()==1
    page.get_by_role('button',name='Banestes',exact=True).click()
    expect(page.locator('.home-top')).to_contain_text('900002-0')

def test_ca87_history_inspection_and_reset(page):
    enter(page)
    expect(page.locator('#flow-blocks .flow-block')).to_have_count(3)
    page.locator('.tools summary').click();page.locator('#open-history').click()
    before=page.locator('#flow-blocks').inner_text()
    page.locator('[data-history]').last.click()
    assert page.locator('#flow-blocks').inner_text()==before
    page.locator('.tools summary').click();page.get_by_role('button',name='Resetar Demo',exact=True).click()
    page.get_by_role('button',name='Confirmar reinício',exact=True).click()
    page.get_by_role('button',name='Entrar',exact=True).wait_for()
    assert page.locator('#flow-blocks .flow-block').count()==0
    assert page.locator('#response-card').is_hidden()
    assert page.locator('#history-count').text_content()=='0 chamadas'

def test_ca88_responsive_fonts_and_inert_json(page):
    for width,height in [(1920,1080),(1440,900),(1280,720),(390,844)]:
        page.set_viewport_size({'width':width,'height':height})
        assert page.locator('.phone').is_visible()
        assert page.locator('body').evaluate('(e)=>e.scrollWidth')<=width+1
    assert 'Nunito' in page.locator('body').evaluate('(e)=>getComputedStyle(e).fontFamily')
    page.evaluate("document.querySelector('#response-json').innerHTML=highlight({texto:'<img src=x onerror=alert(1)>'})")
    assert page.locator('#response-json img').count()==0


def test_ca89_01_switch_profiles_and_inspect_loans(page):
    phone = page.locator('#screen')
    profiles = [
        ('Carlos Devedor', '1.000,00', 'Em atraso', ['Atrasada', 'Pendente', 'Pendente']),
        ('Mariana Boa Pagadora', '2.000,00', 'Quitado', ['Paga'] * 3),
        ('Pedro Poupador', '50.000,00', None, []),
    ]
    for name, balance, status, installments in profiles:
        page.get_by_role('button', name='Trocar', exact=True).click()
        expect(phone.locator('.account-option strong')).to_have_text([p[0] for p in profiles])
        phone.get_by_text(name, exact=True).click()
        expect(phone.locator('.login-details')).to_contain_text(name)
        enter(page)
        expect(phone.locator('.identity')).to_contain_text(name)
        expect(phone.locator('.balance strong')).to_contain_text(balance)
        expect(page.locator('#flow-blocks .flow-block strong')).to_have_text(
            ['Entrada', 'Entrada → Clientes', 'Entrada → Contas'])
        phone.get_by_role('button', name='Empréstimos', exact=True).click()
        phone.locator('[data-action="contracts"]').click()
        if status:
            expect(phone.locator('.loan-status')).to_have_text(status)
            phone.get_by_role('button', name='Visualizar parcelas ›').click()
            expect(phone.locator('.loan-status')).to_have_text(installments)
            expect(phone.get_by_text('Pago em', exact=False)).to_have_count(3 if status == 'Quitado' else 0)
            phone.get_by_role('button', name='Voltar', exact=True).click()
        else:
            expect(phone).to_contain_text('Nenhum empréstimo cadastrado.')
            expect(phone.locator('[data-loan]')).to_have_count(0)
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Sair', exact=True).click()


def test_reset_reloads_previous_demo_names(page, demo):
    with demo.database.transaction() as db:
        db.execute("UPDATE clientes SET nome_completo='Carlos Demo' WHERE id_cliente=1")
    page.reload()
    expect(page.locator('.login-details')).to_contain_text('Carlos Demo')
    page.locator('.tools summary').click()
    page.get_by_role('button', name='Resetar Demo', exact=True).click()
    page.get_by_role('button', name='Confirmar reinício', exact=True).click()
    expect(page.locator('.login-details')).to_contain_text('Carlos Devedor')


def test_ca93_01_pix_hides_logged_in_client_keys(page):
    phone = page.locator('#screen')
    expected = [
        ('Carlos Devedor', ['mariana.demo@example.invalid', 'pedro.demo@example.invalid'], 'carlos.demo@example.invalid'),
        ('Mariana Boa Pagadora', ['carlos.demo@example.invalid', 'pedro.demo@example.invalid'], 'mariana.demo@example.invalid'),
        ('Pedro Poupador', ['carlos.demo@example.invalid', 'mariana.demo@example.invalid'], 'pedro.demo@example.invalid'),
    ]
    for name, options, own_key in expected:
        page.get_by_role('button', name='Trocar', exact=True).click()
        phone.get_by_text(name, exact=True).click()
        enter(page)
        phone.get_by_role('button', name='Pix', exact=True).click()
        expect(phone.locator('select[name="key"] option')).to_have_text(options)
        phone.get_by_role('button', name='Minhas chaves Pix', exact=True).click()
        expect(phone.locator('.phone-body')).to_contain_text(own_key)
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Sair', exact=True).click()


def test_ca98_01_profile_shows_employment_and_fgts(page):
    phone = page.locator('#screen')
    cases = [
        ('Carlos Devedor', 'Empregado CLT (Privado)', '4.000,00', '4.500,00', 'BANESTES', '1.200,00'),
        ('Mariana Boa Pagadora', 'Empregado Público (CLT)', '6.000,00', '18.000,00', 'BANESTES', '2.500,00'),
        ('Pedro Poupador', 'Servidor Público Estatutário', '8.000,00', 'Sem conta FGTS vinculada', 'OUTRO_BANCO', '3.800,00'),
    ]
    for name, vinculo, salario, fgts_text, sal_bank, ir_val in cases:
        page.get_by_role('button', name='Trocar', exact=True).click()
        phone.get_by_text(name, exact=True).click()
        enter(page)
        page.locator('#home-menu').click()
        phone.locator('.menu-row[data-action="profile"]').click()
        expect(phone.locator('.phone-body')).to_contain_text(vinculo)
        expect(phone.locator('.phone-body')).to_contain_text(salario)
        expect(phone.locator('.phone-body')).to_contain_text(sal_bank)
        expect(phone.locator('.phone-body')).to_contain_text(fgts_text)
        expect(phone.locator('.phone-body')).to_contain_text(ir_val)
        expect(page.locator('#flow-blocks .flow-block')).to_have_count(5)
        ext_cards = page.locator('#flow-blocks .flow-block.is-external')
        expect(ext_cards).to_have_count(2)
        expect(ext_cards.locator('.flow-external-tag')).to_have_text(['↗ EXTERNO · Caixa', '↗ EXTERNO · Receita Federal'])
        expect(page.locator('#flow-blocks .flow-connections g')).to_have_count(2)
        ext_cards.last.click()
        expect(page.locator('#origin')).to_have_text('API EXTERNA · RECEITA FEDERAL')
        expect(page.locator('#origin')).to_have_class('origin external')
        page.locator('.tools summary').click()
        page.locator('#open-history').click()
        expect(page.locator('#history-list')).to_contain_text('↗ EXTERNA')
        page.locator('#close-history').click()
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Sair', exact=True).click()


def test_ca102_01_loans_lists_modalities_menu_style_by_profile(page):
    phone = page.locator('#screen')
    cases = [
        ('Carlos Devedor', ['CONSIGNADO'], ['EMPRESTIMO_CLT', 'SAQUE_FGTS', 'CREDITO_PESSOAL', 'ANTECIPACAO_CREDITO'], False, '13º Salário disponível'),
        ('Mariana Boa Pagadora', [], ['CONSIGNADO', 'EMPRESTIMO_CLT', 'SAQUE_FGTS', 'CREDITO_PESSOAL', 'ANTECIPACAO_CREDITO'], True, '13º Salário e Restituição IR disponíveis'),
        ('Pedro Poupador', ['EMPRESTIMO_CLT', 'SAQUE_FGTS'], ['CONSIGNADO', 'CREDITO_PESSOAL', 'ANTECIPACAO_CREDITO'], False, 'Restituição IR disponível'),
    ]
    for name, disabled_codes, enabled_codes, has_diff, ant_summary in cases:
        page.get_by_role('button', name='Trocar', exact=True).click()
        phone.get_by_text(name, exact=True).click()
        enter(page)
        phone.get_by_role('button', name='Empréstimos', exact=True).click()
        expect(phone.locator('.modality-row')).to_have_count(7)
        for code in disabled_codes:
            expect(phone.locator(f'.modality-row[data-modality="{code}"]')).to_be_disabled()
        for code in enabled_codes:
            expect(phone.locator(f'.modality-row[data-modality="{code}"]')).to_be_enabled()
        expect(phone.locator('.modality-row[data-modality="ANTECIPACAO_CREDITO"]')).to_contain_text(ant_summary)
        expect(phone.locator('.modality-row .badge-new')).to_have_count(2 if has_diff else 0)
        # CA103-01 + CA106-01: abrir Empréstimos chama somente modalidades (6 blocos, incluindo Caixa + Receita), sem /emprestimos
        expect(page.locator('#flow-blocks .flow-block')).to_have_count(6)
        assert '/emprestimos' not in page.locator('#flow-blocks').inner_text()
        expect(page.locator('#flow-blocks .flow-block.is-external .flow-external-tag')).to_have_text(['↗ EXTERNO · Caixa', '↗ EXTERNO · Receita Federal'])
        # Clicar em modalidade habilitada não abre simulação nem apaga a tela
        phone.locator('.modality-row[data-modality="CREDITO_PESSOAL"]').click()
        expect(phone.locator('.modality-row')).to_have_count(7)
        # CA103-02: clicar em Meus contratos dispara /emprestimos no Fluxo em tempo real
        phone.locator('[data-action="contracts"]').click()
        expect(page.locator('#flow-blocks .flow-block')).to_have_count(1)
        assert '/emprestimos' in page.locator('#flow-blocks').inner_text()
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Voltar', exact=True).click()
        phone.get_by_role('button', name='Sair', exact=True).click()
