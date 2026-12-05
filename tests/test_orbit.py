import os,pytest
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright,expect
import server
T='good|kind helpful service\ngood|excellent kind staff\nbad|terrible slow staff\nbad|broken rude service'
E='good|excellent helpful\nbad|terrible rude'
@pytest.mark.parametrize('kind',['nb','logistic','svm'])
def test_classifier(kind):
 c=TestClient(server.app);x={'algorithm':kind,'train':T,'test':E,'query':'excellent kind','ngram':1}; r=c.post('/api/explore/classify',json=x);assert r.is_success,r.text;d=r.json();assert d['prediction']=='good' and d['accuracy']==1 and sum(map(sum,d['confusion']))==2;assert (d['probabilities'] is None)==(kind=='svm');assert c.post('/api/explore/classify',json={**x,'test':T}).status_code==422

def test_browser_orbit():
 base=os.environ.get('NLP_ORBIT_URL');
 if not base:pytest.skip('Set NLP_ORBIT_URL to live preview')
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']);page=b.new_page(viewport={'width':1350,'height':890}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/?release=orbit2');expect(page.locator('#nx-space')).to_have_attribute('data-renderer','webgl',timeout=14000);page.locator('#nx-quality').click();expect(page.locator('#nx-quality')).to_contain_text('خفيف');page.locator('[data-station="0"]').click();page.locator('#nx-enter').click();expect(page.locator('#tok-in')).to_be_visible();page.locator('#tok-in').fill('hello, world!');page.locator('[data-t="1"]').drag_to(page.locator('#token-dock'));expect(page.locator('#token-dock')).to_contain_text('[5, 6)')
  page.goto(base+'/?release=orbit2#attention3d');page.locator('#tower-run').click();expect(page.locator('#tower-data')).to_contain_text('1.000000',timeout=22000);page.locator('#tower-open').click();page.locator('[data-n="1"]').click();expect(page.locator('#tower-data progress')).not_to_have_count(0)
  page.goto(base+'/?release=orbit2#mlbench');page.locator('#mx-run').click();expect(page.locator('#mx-out')).to_contain_text('scikit-learn');page.goto(base+'/?release=orbit2#models');page.locator('#modelrun').click();expect(page.locator('[aria-label="PCA embedding projection"]')).to_be_visible(timeout=18000)
  page.goto(base+'/?release=orbit2#research');page.locator('#paperfind').fill('BERT');expect(page.locator('#papers a')).to_have_count(1);page.locator('#lang').click();expect(page.locator('html')).to_have_attribute('dir','ltr');assert not errors,errors;b.close()
