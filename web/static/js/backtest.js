// Simulate the long/cash rule with the same starting open for both curves.
// Costs reduce capital on each fill. Open trades are marked at the last close.
export function backtest(bars, fast, slow, costBps){
  if(fast>=slow)throw Error('The fast average must be shorter than the slow average.');
  if(bars.length<=slow)throw Error('Not enough history. Select a longer period or a shorter slow average.');
  if(bars.some(b=>!(b.open>0 && b.close>0)))throw Error('Price history is incomplete.');
  const factor=1-costBps/10000;
  const sum=[0];
  for(const b of bars)sum.push(sum.at(-1)+b.close);
  const avg=(i,n)=>(sum[i]-sum[i-n])/n;
  const trades=[], strategy=[], benchmark=[];
  let cash=1, shares=0, peak=1, drawdown=0, entry=null;
  const holding=factor/bars[slow].open;
  for(let i=slow;i<bars.length;i++){
    const {open,close,ts}=bars[i];
    const time=Math.floor(ts);
    const long=avg(i,fast)>avg(i,slow);
    if(long && !entry){
      entry={time,price:open};
      shares=cash*factor/open;
      cash=0;
    }else if(!long && entry){
      cash=shares*open*factor;
      trades.push({...entry,end:time,last:open,net:100*(open/entry.price*factor*factor-1)});
      shares=0;
      entry=null;
    }
    const equity=cash+shares*close;
    peak=Math.max(peak,equity);
    drawdown=Math.max(drawdown,1-equity/peak);
    strategy.push({time,value:100*(equity-1)});
    benchmark.push({time,value:100*(holding*close-1)});
  }
  if(entry){
    const last=bars.at(-1).close;
    trades.push({...entry,last,net:100*(last/entry.price*factor-1)});
  }
  return {strategy,benchmark,drawdown:100*drawdown,trades};
}
