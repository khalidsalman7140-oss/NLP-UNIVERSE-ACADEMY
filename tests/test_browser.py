from playwright.sync_api import sync_playwright,expect
import time,os
BASE=os.environ.get('NLP_TEST_URL','http://127.0.0.1:8000')

def test_workflow():
 with sync_playwright() as p:
  browser=p.chromium.launch(args=['--no-sandbox'])
  desktop=browser.new_context(viewport={'width':1440,'height':900},accept_downloads=True)
  phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
  page=desktop.new_page(); student=phone.new_page(); errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)));student.on('pageerror',lambda e:errors.append(str(e)))
  def go(name):
   page.goto(BASE+'/#'+name);expect(page.locator('h1')).to_be_visible()
  page.goto(BASE);expect(page.locator('h1')).to_contain_text('NLP UNIVERSE')
  nav=page.locator('#nav a').evaluate_all('(es)=>es.map(x=>x.hash.slice(1))');assert len(nav)==32
  for name in nav: go(name)
  assert not errors,errors
  expect(page.locator('.owner')).to_be_visible();assert page.locator('.owner').evaluate('(x)=>x.complete && x.naturalWidth > 10')
  expect(page.get_by_role('link',name='Telegram',exact=False)).to_have_attribute('href','https://t.me/tqgskek')
  page.locator('#share').click();expect(page.locator('dialog a')).to_contain_text(BASE);expect(page.locator('dialog img')).to_be_visible();page.locator('#closemodal').click()
  page.locator('#install').click()
  if page.locator('dialog').is_visible(): page.locator('#closemodal').click()
  page.locator('#lang').click();expect(page.locator('html')).to_have_attribute('dir','ltr');page.locator('#lang').click()
  go('lab');page.locator('#source').fill('أُحبّ، اللغة!');expect(page.locator('#pipeline')).to_contain_text('أحب');page.locator('#stop').check();expect(page.locator('#pipeline')).to_contain_text('Stopwords')
  go('python');page.locator('#pyreset').click();page.locator('#pyrun').click();expect(page.locator('#pyresult')).to_contain_text('0.705',timeout=15000)
  page.locator('#pymode').select_option('bow');page.locator('#pyrun').click();expect(page.locator('#pyresult')).to_contain_text('1.000',timeout=15000)
  page.locator('#pymode').select_option('tokens');page.locator('#pyrun').click();expect(page.locator('#pyresult .chip').first).to_have_text('الذكاء',timeout=15000)
  go('text');before=page.locator('#models').inner_text();page.locator('#repeat').click();assert before!=page.locator('#models').inner_text();page.locator('#adddoc').click();assert 'مثال جديد' in page.locator('#docs').input_value()
  go('compare');expect(page.locator('#models h2')).to_have_count(7)
  go('transform');page.locator('#causal').check();assert page.locator('progress').nth(1).get_attribute('value')=='0'
  go('embedding');page.locator('#word3d').select_option(index=1);expect(page.locator('#vec table')).to_be_visible();page.locator('#plus3d').click();page.locator('#left3d').click()
  go('ling');page.locator('#lingmode').select_option('syntax');page.locator('[data-i="0"]').drag_to(page.locator('[data-i="2"]'));expect(page.locator('[data-i="0"]')).to_have_text('الطالب');page.locator('[data-i="0"]').focus();page.keyboard.press('Enter');page.locator('[data-i="1"]').focus();page.keyboard.press('Enter');expect(page.locator('.feedback')).to_contain_text('صحيح')
  go('arabic');expect(page.locator('#arout')).to_contain_text('ك ت ب');page.locator('#arword').fill('غيرمعروفة');expect(page.locator('#arout')).to_contain_text('لا تحليل')
  go('sim');assert page.locator('#probs table').is_visible();page.locator('#x1').focus();page.keyboard.press('ArrowRight');expect(page.locator('#net')).to_contain_text('0.9')
  go('discovery');page.locator('#dshow').click();expect(page.locator('#danswer')).to_contain_text('حاول');page.locator('#sense1').click();expect(page.locator('#danswer')).to_contain_text('صحيح')
  go('quiz');page.locator('#answer0').click();page.reload();expect(page.locator('#score')).to_contain_text('1 من 9')
  go('arena');page.locator('#team').select_option('a');page.locator('#answer0').click();expect(page.locator('#score')).to_contain_text('A: 10')
  go('teacher');page.locator('#ask').fill('BERT');page.locator('#askrun').click();expect(page.locator('#teacheranswer')).to_contain_text('BERT')
  go('agents');page.locator('#joint').click();expect(page.locator('#agentout h3')).to_have_count(4,timeout=15000)
  go('presenter');page.locator('#step').click();expect(page.locator('#cinema')).to_contain_text('2/5');page.locator('#clock').click();expect(page.locator('#timer')).not_to_contain_text('00:00',timeout=4500);page.locator('#project').click();assert 'present' in page.locator('body').get_attribute('class');page.locator('#project').click();b=page.locator('#board');b.scroll_into_view_if_needed();r=b.bounding_box();page.mouse.move(r['x']+50,r['y']+50);page.mouse.down();page.mouse.move(r['x']+125,r['y']+90,steps=5);page.mouse.up();
  with page.expect_download() as d: page.locator('#saveboard').click()
  assert d.value.suggested_filename=='nlp-whiteboard.png'
  go('students');page.locator('details summary').click();page.locator('#host').click();expect(page.locator('#roomshare img')).to_be_visible();url=page.locator('#roomshare a').get_attribute('href');student.goto(url);expect(student.locator('#studentview')).to_contain_text('بانتظار');page.locator('#sendq').click();expect(student.locator('[data-opt="0"]')).to_be_visible(timeout=13000);student.locator('[data-opt="0"]').tap();expect(page.locator('#liveout table tbody tr').first).to_contain_text('1.000',timeout=13000)
  student.locator('#menu').tap();expect(student.locator('#sidebar')).to_be_visible();student.locator('#nav a[href="#ling"]').tap();student.locator('#lingmode').select_option('syntax');student.locator('[data-i="0"]').tap();student.locator('[data-i="2"]').tap();expect(student.locator('[data-i="0"]')).to_have_text('الطالب');assert student.locator('body').evaluate('(el)=>el.scrollWidth <= innerWidth+1')
  page.evaluate('navigator.serviceWorker.ready');page.wait_for_function('!!navigator.serviceWorker.controller');desktop.set_offline(True);go('text');page.reload();expect(page.locator('#models h2').first).to_be_visible();desktop.set_offline(False)
  assert not errors,errors
  browser.close()
