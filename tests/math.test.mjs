import test from 'node:test';
import assert from 'node:assert/strict';
import {matrix,examples,cooc,ngrams,attention,bigram,demo} from '../public/math.js';
const approx=(x,y)=>assert.ok(Math.abs(x-y)<1e-12,`${x} != ${y}`);
test('TF-IDF matches the scikit-learn Arabic sample and stays invariant under order changes',()=>{const m=matrix(demo);assert.deepEqual(m.v,['الاصطناعي','التعلم','الذكاء','العميق','جزء','مفيد','من']);approx(m.tfidf[0][5],.7049094889309326);approx(m.tfidf[1][0],.31779953783628945);assert.deepEqual(matrix(['learn NLP','NLP learn']).counts,[[1,1],[1,1]]);assert.notEqual(matrix([...demo,'مفيد']).idf[5],m.idf[5]);});
test('windows, co-occurrence and character n-grams derive from exact text',()=>{const m=matrix(['x y x']);let p=examples(m.ts,1);assert.deepEqual(cooc(m.v,p),[[0,2],[2,0]]);assert.ok(ngrams('test').includes('<te'));});
test('attention normalization and causal masking',()=>{let a=attention(['zero','one','two'],1,true);assert.equal(a.weights[2],0);approx(a.weights.reduce((x,y)=>x+y,0),1);assert.equal(a.out.length,4)});
test('trained bigram empirical probabilities',()=>{assert.deepEqual(bigram(['go home','go out','go home'],'go'),[['home',2,2/3],['out',1,1/3]])});
