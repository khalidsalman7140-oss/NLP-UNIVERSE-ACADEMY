import os
import secrets
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect

import nexus
import research_center as rc
import server


def test_research_account_boundaries(tmp_path, monkeypatch):
    monkeypatch.setattr(nexus,'DB',str(tmp_path/'test.db'))
    a,b,guest=[TestClient(server.app) for _ in range(3)]
    data={'key':'10.18653/v1/2022.wanlp-1.47','body':{'title':'Arabic sentiment','url':'https://aclanthology.org/2022.wanlp-1.47/'}}
    assert guest.post('/api/nexus/research/library',json=data).status_code==401
    for i,client in enumerate((a,b)):
        assert client.post('/api/nexus/register',json={'name':f'person{i}','password':'password-research-test'}).is_success
    assert a.post('/api/nexus/research/library',json=data).is_success
    assert not b.get('/api/nexus/research/library').json()['papers']
    assert a.get('/api/nexus/research/library').json()['papers'][0]['key']==data['key']
    assert a.post('/api/nexus/research/remove',json=data).is_success
    assert a.get('/api/nexus/research/library').json()['papers']==[]
    assert a.get('/api/nexus/research/read/acl',params={'key':'https://example.com/file'}).status_code==422
    assert a.post('/api/nexus/research/search',json={'query':'NLP','sources':['invalid']}).status_code==422


def test_verified_sources_and_extractive_evidence():
    if not os.getenv('NLP_RESEARCH_NETWORK'): pytest.skip('Enable live source network check')
    body={'query':'Arabic Sentiment Analysis','sources':['acl','crossref','arxiv','s2']}
    c=TestClient(server.app)
    result=c.post('/api/nexus/research/search',json=body).json()
    for s in ('crossref','arxiv','acl'): assert result['sources'][s]['status']=='ok' and result['sources'][s]['count']>0, result['sources']
    assert result['sources']['s2']['status'] in ('ok','limited'),result['sources']
    x={'kind':'acl','key':'2022.wanlp-1.47'}; y={'kind':'arxiv','key':'1810.04805'}
    r=c.get('/api/nexus/research/read/acl',params={'key':x['key']}).json()
    assert r['total_pages']==5 and 'Qaddoumi' in r['pages'][0]['text']
    a=c.post('/api/nexus/research/ask',json={'ref':x,'question':'ما النتائج ودرجة accuracy أو F1؟'}).json()
    assert a['evidence'] and all(z['url'].endswith(f"#page={z['page']}") for z in a['evidence'])
    r=c.post('/api/nexus/research/compare',json={'refs':[x,y]}).json()
    assert all(z.get('evidence',{}).get('methodology') for z in r['papers'])
    assert r['papers'][1]['total_pages']==16


@pytest.mark.parametrize('mobile',[False,True])
def test_research_browser(mobile):
    base=os.getenv('NLP_RESEARCH_URL')
    if not base: pytest.skip('Set preview URL to test browser flow')
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--no-sandbox']); context=b.new_context(**(p.devices['iPhone 13'] if mobile else {'viewport':{'width':1370,'height':880}})); page=context.new_page(); errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
        u='research_'+secrets.token_hex(5)
        req=context.request.post(base+'/api/nexus/register',data={'name':u,'password':secrets.token_urlsafe(24)})
        assert req.ok,req.text()
        page.goto(base+'/?release=scholar1#research-center');expect(page.locator('h1')).to_have_text('مركز الأبحاث العلمية')
        for s in ('s2','crossref','arxiv'): page.locator(f'[name=source][value={s}]').uncheck()
        page.locator('#rc-form button').click(); expect(page.locator('#rc-sources')).to_contain_text('ACL Anthology',timeout=18000)
        first=page.locator('.rc-paper').filter(has_text='Arabic Sentiment Analysis by Pretrained Ensemble');expect(first).to_have_count(1,timeout=18000)
        first.locator('[data-save]').click();expect(page.locator('#rc-status')).to_contain_text('حُفظت')
        if not mobile:
            first.locator('[data-pick]').check();page.locator('.rc-paper').filter(has_text='Emoji Sentiment Roles').first.locator('[data-pick]').check()
            page.locator('[data-tab=compare]').click();page.locator('#rc-store').check();page.locator('#rc-comparego').click();expect(page.locator('#rc-reportout details[open] blockquote').first).to_be_visible(timeout=28000)
            page.locator('[data-tab=reports]').click();expect(page.locator('#rc-reports > details')).to_have_count(1)
        page.locator('[data-tab=saved]').click();expect(page.locator('#rc-saved h3')).to_contain_text('Pretrained Ensemble');page.locator('#rc-saved [data-read]').click();expect(page.locator('#rc-readnote')).to_contain_text('5 من 5',timeout=20000)
        page.locator('#rc-ask [name=question]').fill('What are the results and F1?');page.locator('#rc-ask button').click();expect(page.locator('#rc-answer blockquote').first).to_be_visible(timeout=18000)
        page.reload();page.locator('[data-tab=history]').click();expect(page.locator('#rc-history button').first).to_contain_text('Arabic Sentiment Analysis');page.locator('#lang').click();expect(page.locator('html')).to_have_attribute('dir','ltr');expect(page.locator('h1')).to_have_text('Research Center');assert not errs,errs
        b.close()
