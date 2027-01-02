"""Offline smoke tests for the generated viewer and length calculator (Playwright)."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

OUT=Path(__file__).parent/'out'

def check_calculator(page):
    page.set_content((OUT/'Screw_check.html').read_text())
    assert page.locator('#joint option').count()==37
    for extra,counts in [(0,[307,48,0]),(1,[307,0,48]),(2,[241,8,106])]:
        page.locator(f'[data-d="{extra}"]').click()
        assert [int(page.locator('#'+k).text_content()) for k in ['ok','warn','bad']]==counts
    for i in range(37):
        page.locator('#joint').select_option(str(i))
        assert page.locator('#readout b').count()==1
        page.locator('#len').fill('100')
        expected='За пределами проверки' if page.evaluate(f'data[{i}].gap===3') else 'Винт упрётся'
        assert page.locator('#readout b').text_content()==expected,i
        page.locator('#len').fill('1')
        assert page.locator('#readout').get_attribute('class')=='warn',i
    page.locator('#joint').select_option(label='Y · Стол к кареткам')
    page.locator('#len').fill('11.7')
    assert page.locator('#readout').get_attribute('class')=='ok'
    page.locator('#depth').fill('3.2')
    assert page.locator('#readout b').text_content()=='Проверьте размеры'
    page.locator('#depth').fill('2.9')
    assert page.locator('#readout b').text_content()=='Винт упрётся'
    page.locator('#reset').click()
    page.set_viewport_size({'width':375,'height':812})
    assert page.evaluate('document.body.scrollWidth <= innerWidth')
    print('Calculator: all 37 groups, three batches, measured depths and scan boundary OK')

def check_model(page):
    page.set_content((OUT/'PCB160-Z40.html').read_text())
    page.wait_for_selector('#fallback',state='hidden',timeout=20000)
    modes=page.locator('#modes button')
    assert modes.count()==10
    for index in range(10):
        modes.nth(index).click()
        assert modes.nth(index).get_attribute('aria-pressed')=='true'
    modes.nth(3).click()
    for control in ['#dx','#qy']:
        for key,value in [('Home','-90'),('End','90')]:
            page.locator(control).press(key)
            assert page.locator(control).input_value()==value
    page.locator('#touch').click()
    assert 'Вне поля' in page.locator('#msg').text_content()
    assert page.locator('#msg').get_attribute('class')=='warn'
    page.locator('#stick').press('End')
    page.locator('#pos').press('Home')
    assert 'Стол' in page.locator('#msg').text_content()
    page.locator('#reset').click()
    assert [page.locator('#'+k).input_value() for k in ['dx','qy','pos','stick']]==['0','0','0','16']
    page.locator('#touch').click()
    assert 'Касание' in page.locator('#msg').text_content()
    page.locator('#lift').click()
    assert '5,0' in page.locator('#msg').text_content()
    page.set_viewport_size({'width':390,'height':810})
    for i in (0,3,4,8,9):
        modes.nth(i).click()
        assert page.evaluate('document.body.scrollWidth <= innerWidth')
    print('Viewer: 10 modes, XYZ, touch, lift, table and field warnings, reset and mobile width OK')

if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which('chromium'),args=['--enable-unsafe-swiftshader'])
        for check in [check_calculator,check_model]:
            page=browser.new_page(viewport={'width':1050,'height':820})
            errors=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            check(page)
            assert not errors,errors
            page.close()
        browser.close()
