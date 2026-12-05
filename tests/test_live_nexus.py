import os,time,secrets
from playwright.sync_api import sync_playwright,expect
BASE=os.getenv('NLP_NEXUS_URL','http://127.0.0.1:8010')

def test_live_nexus():
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']); sid=secrets.token_hex(3)
  host=b.new_context(viewport={'width':1440,'height':900},accept_downloads=True).new_page()
  phones=[b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True).new_page() for _ in range(2)]
  def go(page,route): page.goto(BASE+'/#'+route);expect(page.locator('h1')).to_be_visible()
  go(host,'home');expect(host.locator('#nx-space')).to_have_attribute('data-renderer','webgl',timeout=10000)
  host.locator('#nx-space').focus();host.keyboard.press('ArrowRight');expect(host.locator('#nx-selected')).to_contain_text('الرموز');host.keyboard.press('Enter');expect(host.locator('#source')).to_be_visible()
  go(host,'account');host.locator('#acname').fill('teacher'+sid);host.locator('#acpass').fill('test-password-937');host.locator('#ackey').fill(os.environ['NLP_TEST_HOST']);host.locator('#register').click();expect(host.locator('#me')).to_contain_text('presenter')
  go(host,'arena-live');host.locator('details summary').click();host.locator('#arena-mode').select_option('teams');host.locator('#createarena').click();expect(host.locator('#startround')).to_be_visible();arena=host.url.split('#',1)[1];assert host.locator('#arena-board img').evaluate('(i)=>i.complete || i.src.includes("/api/qr")')
  for i,phone in enumerate(phones):
   go(phone,'account');phone.locator('#acname').fill(f'phone{i}{sid}');phone.locator('#acpass').fill('test-password-937');phone.locator('#register').tap();expect(phone.locator('#me')).to_contain_text('student');go(phone,arena);phone.locator('#arena-team').select_option('AB'[i]);phone.locator('#joinarena').press('Enter');expect(phone.locator('#ar-ranking')).to_contain_text(f'phone{i}{sid}')
  host.locator('#asec').fill('22');host.locator('#startround').click()
  for i,phone in enumerate(phones): phone.locator('#vote-'+str(1 if i==0 else 0)).press('Enter',timeout=15000)
  expect(host.locator('#ar-time')).to_contain_text('2 votes');expect(host.locator('#ar-ranking')).to_contain_text('FIRST LIGHT',timeout=35000)
  ph=phones[0];go(ph,'models');ph.locator('#datafile').set_input_files({'name':'sample.txt','mimeType':'text/plain','buffer':b'language models learn from data\nmodels learn language context\ncontext helps models'})
  ph.locator('#m-word').fill('models');ph.locator('#modelcompare').tap();expect(ph.locator('#modelresult h2')).to_have_count(3,timeout=35000)
  ph.locator('#model-save').tap();expect(ph.locator('#modelresult')).to_contain_text('حُفظت');go(ph,'projects');ph.locator('#share-code').fill(arena.split('/')[1]);ph.locator('#share-0').tap();expect(ph.locator('#ps-0')).to_contain_text('تمت المشاركة');expect(host.locator('#shared-0')).to_be_visible(timeout=8000);host.locator('#shared-0').click();expect(host.locator('#fork')).to_be_visible()
  go(host,'models');host.locator('#engine').select_option('bert');host.locator('#example').click();host.locator('#modelrun').click();expect(host.locator('#att-heat')).to_be_visible(timeout=35000);host.locator('[data-qt="1"]').click();expect(host.locator('#att-values table')).to_be_visible()
  go(host,'agents-ai');expect(host.locator('#provider')).to_have_value('builtin');host.locator('#callagent').click();expect(host.locator('#crewout h3')).to_contain_text('SmolLM2',timeout=22000)
  b.close()
