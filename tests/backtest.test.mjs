import assert from 'node:assert/strict';
import test from 'node:test';
import {backtest} from '../web/static/js/backtest.js';

const bars=[10,11,12,9,8,7].map((close,i)=>({ts:i+1,close,open:[10,11,12,13,8,7][i]}));

test('signals at the close trade at the next open, charging each side',()=>{
  const result=backtest(bars,2,3,10);
  const [trade]=result.trades;
  // Day 3 averages are 11.5 and 11. Day 4 averages are 10.5 and 10.67.
  assert.equal(trade.time,4);
  assert.equal(trade.price,13);
  assert.equal(trade.end,5);
  assert.equal(trade.last,8);
  assert.ok(Math.abs(result.strategy.at(-1).value-100*(8/13*.999*.999-1))<1e-8);
  assert.ok(Math.abs(result.benchmark.at(-1).value-100*(7/13*.999-1))<1e-8);
});

test('unclosed trades use the last close, and flat prices stay in cash',()=>{
  const open=backtest(bars.slice(0,4),2,3,0).trades[0];
  assert.equal(open.end,undefined);
  assert.equal(open.last,9);
  assert.equal(backtest(bars.map(b=>({...b,close:10})),2,3,0).trades.length,0);
});

test('invalid moving averages and insufficient history are rejected',()=>{
  assert.throws(()=>backtest(bars,3,2,0));
  assert.throws(()=>backtest(bars,2,6,0));
});
