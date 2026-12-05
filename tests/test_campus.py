import os,secrets,subprocess
from playwright.sync_api import sync_playwright,expect
BASE=os.environ['NLP_NEXUS_URL']
def test_public_campus(tmp_path):
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']); suffix=secrets.token_hex(3)
  h=b.new_context(viewport={'width':1440,'height':900},accept_downloads=True).new_page(); phones=[b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True).new_page() for _ in range(2)]
  h.goto(BASE+'/?release=orbit2');expect(h.locator('#nx-space')).to_have_attribute('data-renderer','webgl',timeout=12000);h.goto(BASE+'/?release=orbit2#mentor');expect(h.locator('h1')).to_contain_text('عادل العفيري');assert h.locator('.mentor-portrait img').evaluate('i=>i.complete && i.naturalWidth>0');expect(h.locator('footer')).to_contain_text('2027')
  h.goto(BASE+'/?release=orbit2#academy/tfidf');h.locator('#concept-next').click();expect(h.locator('#concept-out')).to_contain_text('Tokens')
  h.goto(BASE+'/?release=orbit2#presenter');h.locator('#ev-run').click();expect(h.locator('#ev-results')).to_contain_text('0.705',timeout=20000);h.locator('#ev-ink').click();h.wait_for_timeout(650);assert h.evaluate("document.querySelector('#board').getContext('2d').getImageData(0,0,200,150).data.some((v,i)=>i%4!=3 && v<120)");
  with h.expect_download() as capture: h.locator('#saveboard').click()
  assert capture.value.suggested_filename.endswith('.png')
  h.goto(BASE+'/?release=orbit2#account');h.locator('#acname').fill('host'+suffix);h.locator('#acpass').fill('campus-pass-112');h.locator('#ackey').fill(os.environ['NLP_TEST_HOST']);h.locator('#register').click();expect(h.locator('#me')).to_contain_text('presenter');h.goto(BASE+'/?release=orbit2#arena-live');h.locator('#arr-create').click();expect(h.locator('.qr-stage img')).to_be_visible();url=h.locator('.qr-stage a').get_attribute('href')
  png=tmp_path/'qr.png';png.write_bytes(h.request.get(BASE+h.locator('.qr-stage img').get_attribute('src')).body());decoded=subprocess.run(['zbarimg','--quiet','--raw',str(png)],capture_output=True,text=True,check=True).stdout.strip();assert decoded==url
  for i,phone in enumerate(phones):
   phone.goto(decoded if i==0 else BASE+'/?release=orbit2#arena-live');expect(phone.locator('#arr-new')).to_be_visible();phone.locator('#arr-name').fill('p'+str(i)+suffix);phone.locator('#arr-pass').fill('campus-test-phone');phone.locator('#arr-new').tap()
   if i: expect(phone.locator('#arr-new')).to_have_count(0);phone.locator('#arr-code').fill(url.split('/')[-1]);phone.locator('#arr-go').tap()
   expect(phone.locator('#arr-join')).to_be_visible();phone.locator('#arr-team').select_option('AB'[i]);phone.locator('#arr-join').tap();expect(phone.locator('#arrival-ranks')).to_contain_text('p'+str(i)+suffix)
  h.locator('#arrival-form summary').click();h.locator('#arr-secs').fill('14');h.locator('#arr-send').click();phones[0].locator('#arena-audio').check()
  for i,phone in enumerate(phones): phone.locator('#arr-v'+str(1 if i==0 else 0)).tap(timeout=8500)
  expect(h.locator('#arrival-presence')).to_contain_text('WebSocket',timeout=8000);expect(h.locator('#arrival-presence')).to_contain_text('2',timeout=8000);expect(h.locator('#arr-time')).to_contain_text('2 votes');expect(h.locator('#arrival-ranks')).to_contain_text('FIRST LIGHT',timeout=22000);expect(h.locator('.rank-gem')).to_have_count(2);b.close()
