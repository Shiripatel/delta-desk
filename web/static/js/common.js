/* Shared page helpers. Every page loads this before its own script and uses window.DD:
   formatting (fmt, pct, esc, pad), fetch (get), the IST clock and the index ticker. */
window.DD=(function(){
  var D={};
  D.fmt=function(n,d){return Number(n).toLocaleString('en-IN',{minimumFractionDigits:d==null?2:d,maximumFractionDigits:d==null?2:d})};
  D.esc=function(x){return String(x==null?'':x).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
  D.pct=function(x){return x==null?'—':(x>0?'+':'')+D.fmt(x)+' %'};
  D.cls=function(x,eps){eps=eps==null?0.005:eps;return x>eps?'up':x<-eps?'dn':''};
  D.pad=function(x){return (x<10?'0':'')+x};
  D.get=function(u){return fetch(u).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()})};
  /* IST clock in #clock */
  D.clock=function(){var el=document.getElementById('clock');if(!el)return;(function tick(){var n=new Date(),t=new Date(n.getTime()+(330+n.getTimezoneOffset())*60000);el.textContent=D.pad(t.getHours())+':'+D.pad(t.getMinutes())+' IST';setTimeout(tick,1000)})()};
  /* index ticker in #ticker: o.endpoint (/markets/indices or /markets/indicators), o.order (keys), o.every (ms) */
  D.ticker=function(o){var box=document.getElementById('ticker');if(!box)return;o=o||{};var endpoint=o.endpoint||'/markets/indices',order=o.order||['NIFTY50','BANKNIFTY','FINNIFTY','SENSEX','INDIAVIX'],every=o.every||10000;
    function link(c,ix){var q=ix.quote,d=ix.decimals!=null?ix.decimals:2;return '<a href="/analysis#'+D.esc(c)+'/3m" data-sym="'+D.esc(c)+'"><span class="n">'+D.esc(ix.name)+'</span><span class="v num">'+(q?D.fmt(q.ltp,d):'—')+'</span><span class="c num '+(q?D.cls(q.change_pct):'')+'">'+(q?D.pct(q.change_pct):'no data')+'</span></a>'}
    function paint(){return D.get(endpoint).then(function(list){var by={};list.forEach(function(i){by[i.code||i.key]=i});var have=order.filter(function(c){return by[c]}),links=box.querySelectorAll('a[data-sym]');
      /* same links as before: change the numbers in place, so a click that lands during an update is not lost */
      if(links.length===have.length&&have.every(function(c,i){return links[i].dataset.sym===c}))have.forEach(function(c,i){var n=document.createElement('div');n.innerHTML=link(c,by[c]);[1,2].forEach(function(k){var x=links[i].children[k],y=n.firstChild.children[k];if(x.textContent!==y.textContent)x.textContent=y.textContent;x.className=y.className})});
      else box.innerHTML=have.map(function(c){return link(c,by[c])}).join('')+'<span class="src"></span>';
      var src=box.querySelector('.src');if(src&&window.__src)src.textContent=window.__src}).catch(function(){})}
    function source(){return D.get('/markets/source').then(function(s){window.__live=!s.delay_min&&(s.name==='kite'||s.name==='upstox');window.__src=s.name+(s.delay_min?' · '+s.delay_min+' min delayed':window.__live?' · live':'')}).catch(function(){})}
    source().then(paint);setInterval(source,60000);
    (function loop(){setTimeout(function(){(document.hidden?Promise.resolve():paint()).then(loop)},window.__live?2000:every)})()};
  /* toast: one short confirmation at the bottom of the screen */
  D.toast=function(msg){var t=document.getElementById('ddToast');if(!t){t=document.createElement('div');t.id='ddToast';t.className='toast';t.setAttribute('role','status');document.body.appendChild(t)}t.textContent=msg;t.classList.add('on');clearTimeout(t._h);t._h=setTimeout(function(){t.classList.remove('on')},2200)};
  /* watchlist: the active list is the one last opened on the Watchlist page, else the first */
  D.wlActive=function(lists){var a=null;try{a=localStorage.getItem('dd.wl.active')}catch(e){}var names=Object.keys(lists||{});return (a&&names.indexOf(a)>=0)?a:names[0]};
  D.watchState=function(sym){return D.get('/markets/watchlist').then(function(d){var n=D.wlActive(d.lists);return {list:n,has:(d.lists[n]||[]).some(function(r){return r.key===sym})}})};
  D.watch=function(sym){return D.watchState(sym).then(function(st){return fetch('/markets/watchlist/'+encodeURIComponent(st.list)+'/'+encodeURIComponent(sym),{method:st.has?'DELETE':'POST'}).then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.detail||r.status);D.toast((st.has?'Removed '+sym+' from ':'Added '+sym+' to ')+st.list);document.dispatchEvent(new CustomEvent('dd:watchlist'));return {added:!st.has,list:st.list}})})}).catch(function(e){D.toast(String(e.message||e));throw e})};
  D.boot=function(){D.clock()};
  return D;
})();
