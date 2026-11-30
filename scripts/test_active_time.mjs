import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const w={};vm.runInNewContext(fs.readFileSync(new URL('../app/src/main/assets/active_time.js',import.meta.url),'utf8'),{window:w});
let passed=0;
function test(name,fn){fn();passed++;console.log('PASS',name);}
function fixture(opts={}){let t=0;const tracker=w.WOLFIE_ACTIVE_TIME.create({now:()=>t,idleMs:3000,maxGapMs:1500,...opts});return {tracker,go:(ms,mediaMs)=>{t+=ms;return tracker.sample({mediaMs});}};}
test('no activity, no credit',()=>{const {tracker,go}=fixture();tracker.setVisible(true);assert.equal(go(1000),0);});
test('exact idle cutoff',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();go(1000);go(1000);go(1000);assert.equal(go(1000),3000);});
test('partial interval at boundary',()=>{const {tracker,go}=fixture({idleMs:2500});tracker.setVisible(true);tracker.activate();go(1000);go(1000);assert.equal(go(1000),2500);});
test('background not credited',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();go(1000);tracker.setVisible(false);assert.equal(go(1000,1000),1000);});
test('no automatic resume after foreground',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();go(1000);tracker.setVisible(false);go(1000);tracker.setVisible(true);assert.equal(go(1000),1000);tracker.activate();assert.equal(go(1000),2000);});
test('suspend gap discarded',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();assert.equal(go(10000),0);assert.equal(go(1000),0);});
test('media alone',()=>{const {tracker,go}=fixture();tracker.setVisible(true);assert.equal(go(1000,800),800);});
test('no media plus interaction double count',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();assert.equal(go(1000,1000),1000);});
test('invalid media no credit',()=>{const {tracker,go}=fixture();tracker.setVisible(true);assert.equal(go(1000,-100),0);assert.equal(go(1000,Infinity),0);});
test('clamp media to elapsed',()=>{const {tracker,go}=fixture();tracker.setVisible(true);assert.equal(go(1000,5000),1000);});
test('persisted metric carried, not legacy time',()=>{const {tracker,go}=fixture({initialMs:12345});tracker.setVisible(true);tracker.activate();assert.equal(go(1000),13345);});
test('close is idempotent and final',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();go(1000);assert.equal(tracker.close(),1000);assert.equal(tracker.close(),1000);tracker.activate();assert.equal(go(1000,1000),1000);});
test('clock regression cannot add',()=>{const {tracker,go}=fixture();tracker.setVisible(true);tracker.activate();go(1000);assert.equal(go(-200),1000);assert.equal(go(1000),1000);});
test('bad persisted metric rejected',()=>{assert.throws(()=>fixture({initialMs:-1}));assert.throws(()=>fixture({initialMs:NaN}));});
console.log(`${passed}/14 PASS (core state machine, not Android or browser integration)`);
