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
    assert page.get_by_text('Olá, Carlos Demo',exact=True).is_visible()
    assert page.locator('#flow-blocks .flow-block').count()==0
    enter(page)
    expect(page.locator('#flow-blocks .flow-block')).to_have_count(3)
    assert '/api/v1/sessao/entrar' in page.locator('#flow-blocks').inner_text()
    assert '/api/v1/clientes/1/contas' in page.locator('#flow-blocks').inner_text()
    assert page.locator('#offer-notice').count()==0
    assert page.get_by_role('button',name='Depositar',exact=True).is_visible()
    assert '1000.00' in page.locator('#response-json').inner_text()

def test_ca84_ca85_deposit_withdraw_and_pix(page):
    enter(page)
    page.get_by_role('button',name='Depositar',exact=True).click()
    page.get_by_role('button',name='Confirmar depósito',exact=True).click()
    page.get_by_role('button',name='Voltar ao início',exact=True).click()
    expect(page.locator('.balance strong')).to_contain_text('1.050,00')
    page.get_by_role('button',name='Sacar',exact=True).click()
    page.get_by_role('button',name='Confirmar saque',exact=True).click()
    page.get_by_role('button',name='Voltar ao início',exact=True).click()
    page.get_by_role('button',name='Pix',exact=True).click()
    page.get_by_role('button',name='Conferir destinatário',exact=True).click()
    page.get_by_role('button',name='Sim, confirmar Pix',exact=True).click()
    page.get_by_role('button',name='Ver extrato',exact=True).click()
    expect(page.locator('.phone-body')).to_contain_text('975,00')
    expect(page.locator('.phone-body')).to_contain_text('Pix enviado')

def test_ca83_ca86_without_account_can_read_cards_and_loans(page):
    page.get_by_role('button',name='Trocar',exact=True).click()
    page.locator('[data-client="3"]').click();enter(page)
    expect(page.get_by_role('button',name='Pix',exact=True)).to_be_disabled()
    page.get_by_role('button',name='Cartões',exact=True).click()
    expect(page.locator('.phone-body')).to_contain_text('5.000,00')
    page.get_by_role('button',name='Voltar',exact=True).first.click()
    page.get_by_role('button',name='Empréstimos',exact=True).click()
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
