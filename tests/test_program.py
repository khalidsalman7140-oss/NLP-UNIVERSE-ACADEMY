import os, json, subprocess, sys, secrets, time
import pytest, httpx
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
BASE=os.getenv('NLP_PROGRAM_URL','http://127.0.0.1:8042')

@pytest.mark.parametrize('lesson',range(1,13))
def test_course_code(lesson):
 root=Path(__file__).resolve().parents[1]
 items=json.loads(subprocess.check_output(['node','--input-type=module','-e',"import {program} from './public/program-data.js';console.log(JSON.stringify(program))"],cwd=root))
 row=items[lesson-1]
 p=subprocess.run([sys.executable,'-I','-c',row[-2]],encoding='utf8',capture_output=True,timeout=6)
 assert p.returncode==0,p.stderr
 assert row[-1] in p.stdout,(lesson,p.stdout,row[-1])

def test_mobile_guest_from_qr(tmp_path):
 host=httpx.Client(base_url=BASE); name='mentor-'+secrets.token_hex(4)
 assert host.post('/api/nexus/register',json={'name':name,'password':'test-abcdefgh','presenter_key':os.getenv('NLP_PROGRAM_HOST','academy-test-presenter')}).is_success
 code=host.post('/api/nexus/arenas',json={'title':'تجربة QR','mode':'solo'}).json()['code']; link=f'{BASE}/?release=academy1#join-class/{code}'
 image=tmp_path/'qr.png'; image.write_bytes(host.get('/api/qr',params={'value':link}).content)
 assert subprocess.check_output(['zbarimg','-q','--raw',str(image)],stderr=subprocess.DEVNULL).decode().strip()==link
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox']); phone=b.new_context(**p.devices['Pixel 7']).new_page();phone.goto(link,wait_until='domcontentloaded');expect(phone.locator('#arrival-ranks')).to_contain_text('طالب-',timeout=15000)
  assert host.post(f'/api/nexus/arenas/{code}/round',json={'prompt':'اختر ب','choices':['أ','ب'],'correct':1,'seconds':120,'explanation':'ب الخيار الصحيح'}).is_success
  expect(phone.locator('#arr-v1')).to_be_visible(timeout=20000);phone.locator('#arr-v1').tap()
  for _ in range(8):
   data=host.get('/api/nexus/program/roster/'+code).json(); row=data['participants'][0]
   if row['choice']:break
   time.sleep(.5)
  assert row['device']=='Android' and row['choice']=='ب' and row['points']==100 and data['correct']=='ب',data

def test_course_browser():
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox']); page=b.new_page(); page.on('console',lambda m:print(m.type,m.text) if m.type=='error' else None);page.on('pageerror',lambda e:print(e));page.goto(BASE+'/#program',wait_until='domcontentloaded');expect(page.locator('.program-tile')).to_have_count(12)
  nav=page.locator('#nav a');expect(nav.nth(nav.count()-1)).to_have_attribute('href','#mentor');expect(nav.nth(nav.count()-2)).to_have_attribute('href','#about');page.locator('.program-tile').first.click();page.locator('[data-prog-tab="3"]').click();page.locator('#prog-run').click(timeout=15000);expect(page.locator('#prog-output')).to_contain_text('الشحن',timeout=50000)
  page.locator('#prog-code').fill('print(21 * 2)');page.locator('#prog-run').click();expect(page.locator('#prog-output')).to_have_text('42',timeout=50000)
  page.locator('[data-prog-tab="5"]').click();page.locator('input[value="0"]').check();page.locator('#prog-quiz button').click();expect(page.locator('#prog-progress')).to_have_text('مكتملة');page.reload(wait_until='domcontentloaded');expect(page.locator('#prog-progress')).to_have_text('مكتملة')

def test_all_lessons_browser_and_materials():
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox']); ctx=b.new_context(accept_downloads=True); page=ctx.new_page()
  sources=[]
  for lesson in range(1,13):
   page.goto(f'{BASE}/?release=academy1#program/{lesson}',wait_until='domcontentloaded'); expect(page.locator('h1')).to_be_visible(); expect(page.locator('#prog-panel article')).to_have_count(3)
   if lesson==1:
    with page.expect_download() as dl: page.get_by_text('ملخص الدرس PDF').click()
    assert dl.value.path().read_bytes().startswith(b'%PDF-')
   page.locator('[data-prog-tab="3"]').click();page.locator('#prog-run').click(timeout=12000);expect(page.locator('#prog-runtime')).to_contain_text('تطابقت',timeout=50000)
  page.locator('#prog-code').fill('while True: pass');page.locator('#prog-run').click();page.locator('#prog-stop').click();expect(page.locator('#prog-runtime')).to_have_text('أوقف التنفيذ.')
  page.locator('#prog-code').fill('raise ValueError("check")');page.locator('#prog-run').click();expect(page.locator('#prog-output')).to_contain_text('ValueError: check',timeout=50000)
