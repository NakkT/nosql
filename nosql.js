{
const $=id=>document.getElementById(id), copy=x=>JSON.parse(JSON.stringify(x));
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const USERS=[
 {_id:1,name:"Ana",age:34,address:{city:"Lisbon"},tags:["admin","python"]},
 {_id:2,name:"Ben",age:27,address:{city:"Boston"},tags:["python"]},
 {_id:3,name:"Chloe",age:41,address:{city:"Lisbon"}},
 {_id:4,name:"Dev",age:19,email:"dev@example.com"}];

// ---- Queries: the same rules as matches() in the Python version of this simulation
const isObj=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
function values(doc,path){
  let found=[doc];
  for(const key of path.split('.')){
    const next=[];
    for(const v of found){
      if(isObj(v)){if(Object.hasOwn(v,key))next.push(v[key])}
      else if(Array.isArray(v)){
        if(/^\d+$/.test(key)&&+key<v.length)next.push(v[+key]);
        v.forEach(x=>{if(isObj(x)&&Object.hasOwn(x,key))next.push(x[key])});
      }
    }
    found=next;
  }
  return found;
}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const has=(vs,x)=>vs.length?vs.some(v=>same(v,x)):x===null;
const order=t=>(vs,x)=>vs.some(v=>typeof v===typeof x&&['number','string'].includes(typeof v)&&t(v,x));
const list=(n,x)=>{if(!Array.isArray(x))throw Error(n+' needs a list');return x};
const OPS={$eq:has,$ne:(v,x)=>!has(v,x),$gt:order((a,b)=>a>b),$gte:order((a,b)=>a>=b),$lt:order((a,b)=>a<b),$lte:order((a,b)=>a<=b),
  $in:(v,x)=>list('$in',x).some(a=>has(v,a)),$nin:(v,x)=>!list('$nin',x).some(a=>has(v,a)),
  $regex:(v,x)=>{const r=new RegExp(x);return v.some(s=>typeof s==='string'&&r.test(s))}};
function matches(doc,q){
  if(!isObj(q))throw Error('a filter must be an object, such as {"age": 34}');
  return Object.entries(q).map(([k,c])=>{
    if(k==='$and')return list(k,c).map(x=>matches(doc,x)).every(Boolean);
    if(k==='$or')return list(k,c).map(x=>matches(doc,x)).some(Boolean);
    if(k[0]==='$')throw Error('unknown operator '+k);
    return field(doc,k,c);
  }).every(Boolean);
}
function field(doc,path,c){
  const found=values(doc,path), vs=found.concat(...found.filter(Array.isArray));
  if(!isObj(c)||!Object.keys(c).some(k=>k[0]==='$'))return has(vs,c);
  return Object.entries(c).map(([n,x])=>{
    if(n==='$exists')return !!found.length===!!x;
    if(n==='$not')return !field(doc,path,x);
    if(!Object.hasOwn(OPS,n))throw Error('unknown operator '+n);
    return OPS[n](vs,x);
  }).every(Boolean);
}

// ---- Part 1: find and change documents
const PRESETS=[['Over 30','{"age": {"$gt": 30}}','$gt means "greater than".'],
 ['Lives in Lisbon','{"address.city": "Lisbon"}','The dot looks inside the nested address.'],
 ['Tagged python','{"tags": "python"}','A list matches if any one of its items does.'],
 ['Has an email','{"email": {"$exists": true}}','$exists asks whether a field is there at all.'],
 ['Everyone','{}','An empty filter matches every document.']];
const CHANGES=[['Add 1 to age','{"$inc": {"age": 1}}',d=>{d.age=(d.age??0)+1}],
 ['Add the tag nosql','{"$push": {"tags": "nosql"}}',d=>{(d.tags??=[]).push('nosql')}],
 ['Set active to true','{"$set": {"active": true}}',d=>{d.active=true}],
 ['Remove the address','{"$unset": {"address": ""}}',d=>{delete d.address}]];
let S;
let before=null;
const pretty=(d,old)=>'{\n'+Object.entries(d).map(([k,v],i,a)=>{
  const line=esc(`  "${k}": ${JSON.stringify(v).replace(/([,:])(?=["\d{\[])/g,'$1 ')}${i<a.length-1?',':''}`);
  return old&&!same(old[k],v)?`<span class="new">${line}</span>`:line}).join('\n')+'\n}';
function hits(){return S.docs.map(d=>matches(d,JSON.parse(S.filter)))}
function drawDocs(){
  let h=S.docs.map(()=>false),bad=false;
  try{
    h=hits();const n=h.filter(Boolean).length,p=PRESETS.find(p=>p[1]===S.filter);
    $('found').textContent=`Checked ${S.docs.length} documents and found ${n}. ${p?p[2]:''}`;
  }catch(e){bad=true;$('found').textContent=e instanceof SyntaxError&&/JSON/.test(e.message+e.stack)&&!isJson(S.filter)?'This isn\'t a complete filter yet. Check the brackets, and put double quotes around names and text.':'Problem with the filter: '+e.message}
  $('docs').innerHTML=S.docs.map((d,i)=>`<pre class="${h[i]?'hit':''}"><b>${h[i]?'Match':'No match'}</b>${pretty(d,before?.[i])}</pre>`).join('');
  [...$('presets').children].forEach((b,i)=>b.setAttribute('aria-pressed',PRESETS[i][1]===S.filter));
  [...$('changes').children].forEach((b,i)=>b.disabled=i<CHANGES.length&&(bad||!h.some(Boolean)));
}
const isJson=t=>{try{JSON.parse(t);return true}catch{return false}};
$('presets').innerHTML=PRESETS.map(p=>`<button>${esc(p[0])}</button>`).join('');
[...$('presets').children].forEach((b,i)=>b.onclick=()=>{S.filter=$('filter').value=PRESETS[i][1];before=null;drawDocs()});
$('filter').oninput=()=>{S.filter=$('filter').value;before=null;drawDocs()};
$('changes').innerHTML=CHANGES.map(c=>`<button>${esc(c[0])}</button>`).join('')+'<button>Undo all changes</button>';
[...$('changes').children].forEach((b,i)=>b.onclick=()=>{
  if(i===CHANGES.length){S.docs=copy(USERS);before=null;$('changed').textContent='The four users are back to how they started.'}
  else{
    const h=hits();before=copy(S.docs);S.docs.forEach((d,j)=>h[j]&&CHANGES[i][2](d));
    const n=h.filter(Boolean).length,m=hits().filter(Boolean).length;
    $('changed').textContent=`Sent ${CHANGES[i][1]} and updated ${n} ${n===1?'document':'documents'}.`+(m!==n?` The filter now matches ${m}, because the data changed.`:'');
  }
  drawDocs();
});

// ---- Part 2: index. Entry i belongs to user i % 100, as in the Python program
// POS scatters the entries (a fixed shuffle) so that one user's are easy to see
const POS=Array.from({length:10000},(_,i)=>i);
for(let i=9999,seed=7;i>0;i--){seed=seed*16807%2147483647;const j=seed%(i+1);[POS[i],POS[j]]=[POS[j],POS[i]]}
function drawDots(){
  $('uname').textContent='user'+S.user;
  const css=getComputedStyle($('c0')),ink=css.color;
  const probe=document.createElement('span');probe.style.color='var(--line)';document.body.append(probe);
  const pale=getComputedStyle(probe).color;probe.style.color='var(--mark)';const mark=getComputedStyle(probe).color;probe.remove();
  ['c0','c1'].forEach((id,indexed)=>{
    const c=$(id),r=devicePixelRatio||1,w=c.width=c.clientWidth*r,h=c.height=c.clientHeight*r,g=c.getContext('2d');
    const sx=w/200,sy=h/50;
    for(let i=0;i<10000;i++){
      const p=POS[i],hit=i%100===S.user,x=p%200,y=p/200|0;
      if(hit)continue;
      g.fillStyle=indexed?pale:ink;
      g.fillRect((x+.2)*sx,(y+.2)*sy,sx*.55,sy*.55);
    }
    g.fillStyle=indexed?ink:mark;
    for(let i=S.user;i<10000;i+=100){const p=POS[i];g.fillRect((p%200-.2)*sx,((p/200|0)-.2)*sy,sx*1.6,sy*1.6)}
  });
}
$('user').oninput=()=>{S.user=+$('user').value;drawDots()};

// ---- Part 3: cluster. SHARD[id] is md5(id) mod 3, worked out ahead of time
const SHARD='01012000220222200112210112221022202002001', MAX=40, NAMES=['a','b'];
const freshNodes=()=>[0,1,2].map(s=>[0,1].map(()=>({on:true,v:0,docs:{}})));
let hot={shards:[],nodes:[],ids:[]};
const primary=s=>S.nodes[s].findIndex(n=>n.on);
const nm=(s,n)=>`shard${s}-${NAMES[n]}`;
function write(s,fn){S.nodes[s].forEach(n=>{if(n.on){fn(n.docs);n.v++}})}
function insert(id){write(+SHARD[id],d=>d[id]={total:id*10})}
function say(cmd,text,h={}){$('cmd').textContent=cmd;$('what').textContent=text;hot={shards:[],nodes:[],ids:[],...h};S.say=[cmd,text,hot];drawCluster()}
$('shards').innerHTML=[0,1,2].map(s=>`<div><h3>shard${s}</h3>${[0,1].map(n=>`<div class="node" id="n${s}${n}"><header><b>${nm(s,n)}</b><span></span></header><div class="chips"></div><button></button></div>`).join('')}</div>`).join('');
function drawCluster(){
  S.nodes.forEach((pair,s)=>pair.forEach((node,n)=>{
    const el=$(`n${s}${n}`),key=`${s}${n}`;
    el.className='node'+(node.on?'':' down')+(hot.nodes.includes(key)?' hot':'');
    el.querySelector('span').textContent=!node.on?'Offline':primary(s)===n?'Primary':'Replica';
    el.querySelector('.chips').innerHTML=Object.entries(node.docs).map(([id,d])=>`<i class="${d.shipped?'ship ':''}${hot.nodes.includes(key)&&hot.ids.includes(+id)?'sel':''}">${+id}</i>`).join('');
    const b=el.querySelector('button');b.textContent=node.on?'Crash':'Recover';b.setAttribute('aria-label',b.textContent+' '+nm(s,n));
  }));
  document.querySelectorAll('#wires path').forEach((p,s)=>p.setAttribute('class',hot.shards.includes(s)?'hot':''));
  $('add').disabled=S.last>=MAX;
}
function pick(){
  const id=+$('num').value;
  if(!Number.isInteger(id)||id<1||id>S.last){say('',`Type an order number from 1 to ${S.last}.`);return 0}
  return id;
}
const down=(cmd,s)=>say(cmd,`shard${s} is down: both of its servers are offline, so the database can't answer. Recover one of them to continue.`,{shards:[s]});
function findOne(){
  const id=pick();if(!id)return;
  const s=+SHARD[id],p=primary(s),cmd=`cluster.find("orders", {"_id": ${id}})`;
  if(p<0)return down(cmd,s);
  const d=S.nodes[s][p].docs[id];
  say(cmd,`Hashing ${id} gives shard${s}, so only that shard is asked. Its primary, ${nm(s,p)}, returns order ${id}: total ${d.total}${d.shipped?', shipped':''}.${p===1?` It answers because ${nm(s,0)} is offline.`:''}`,{shards:[s],nodes:[`${s}${p}`],ids:[id]});
}
$('find').onclick=findOne;
$('num').onkeydown=e=>{if(e.key==='Enter')findOne()};
$('ship').onclick=()=>{
  const id=pick();if(!id)return;
  const s=+SHARD[id],cmd=`cluster.update_many("orders", {"_id": ${id}}, {"$set": {"status": "shipped"}})`;
  if(primary(s)<0)return down(cmd,s);
  write(s,d=>{d[id].shipped=true});
  const on=[0,1].filter(n=>S.nodes[s][n].on),miss=[0,1].filter(n=>!S.nodes[s][n].on);
  say(cmd,`Order ${id} is now shipped on ${on.map(n=>nm(s,n)).join(' and ')}.`+(miss.length?` ${nm(s,miss[0])} is offline and missed the change, so its copy is out of date.`:' The primary took the write and the replica copied it.'),{shards:[s],nodes:on.map(n=>`${s}${n}`),ids:[id]});
};
$('all').onclick=()=>{
  const cmd='cluster.find("orders", {"total": {"$gt": 250}})',bad=[0,1,2].find(s=>primary(s)<0);
  if(bad!==undefined)return down(cmd,bad);
  const ids=[];[0,1,2].forEach(s=>Object.entries(S.nodes[s][primary(s)].docs).forEach(([i,d])=>d.total>250&&ids.push(+i)));
  say(cmd,`The hash works on _id, not on totals, so the database can't tell which shard to ask. It asks all three and joins the ${ids.length} results. That is more work than finding one order by its _id.`,{shards:[0,1,2],nodes:[0,1,2].map(s=>`${s}${primary(s)}`),ids});
};
$('add').onclick=()=>{
  const id=S.last+1,s=+SHARD[id],cmd=`cluster.insert_one("orders", {"_id": ${id}, "total": ${id*10}})`;
  if(primary(s)<0)return down(cmd,s);
  S.last=id;insert(id);
  const on=[0,1].filter(n=>S.nodes[s][n].on);
  say(cmd,`Hashing ${id} gives shard${s}. The new order is stored on ${on.map(n=>nm(s,n)).join(' and copied to ')}.`+(id===MAX?` That's the last one: this page stops at ${MAX} orders.`:''),{shards:[s],nodes:on.map(n=>`${s}${n}`),ids:[id]});
};
function power(s,n){
  const node=S.nodes[s][n],other=S.nodes[s][1-n],name=nm(s,n),was=primary(s);
  if(node.on){
    node.on=false;const p=primary(s);
    return say(`cluster.fail("${name}")`,p<0?`${name} crashed, and it was the last server of shard${s}. Its orders can't be reached until one comes back.`:was===n?`${name} crashed. ${nm(s,p)} has the same orders, so it becomes the primary. This is a failover, and no data is lost.`:`${name} crashed. It was only the replica, so ${nm(s,p)} carries on. But there is no spare copy now.`,p<0?{}:{nodes:[`${s}${p}`]});
  }
  const cmd=`cluster.recover("${name}")`,behind=node.v<other.v;
  if(behind&&!other.on)return say(cmd,`${name} has old data, because it missed changes while it was offline. Recover ${nm(s,1-n)} first, since it has the newest copy.`);
  const missed=other.v-node.v;
  if(behind){node.docs=copy(other.docs);node.v=other.v}
  node.on=true;
  say(cmd,behind?`${name} is back. It missed ${missed} ${missed===1?'write':'writes'}, so it copied the current data from ${nm(s,1-n)}. Both servers agree again.`:`${name} is back. Nothing changed while it was away, so its data is already up to date.`,{nodes:[`${s}${n}`]});
}
[0,1,2].forEach(s=>[0,1].forEach(n=>$(`n${s}${n}`).querySelector('button').onclick=()=>power(s,n)));
function startCluster(){S.nodes=freshNodes();S.last=30;for(let i=1;i<=30;i++)insert(i)}
$('reset').onclick=()=>{startCluster();$('num').value=7;findOne()};

// ---- Start, keeping what the visitor did if the page is updated
function start(saved){
  const back=saved&&saved.docs&&saved.nodes;
  S=back?saved:{docs:copy(USERS),filter:PRESETS[0][1],user:42};
  $('filter').value=S.filter;$('user').value=S.user;
  if(back&&S.num)$('num').value=S.num;
  drawDocs();
  if(back)say(...S.say);else{startCluster();findOne()}
  drawDots();
  const ro=new ResizeObserver(drawDots);ro.observe($('c0'));
  const mo=new MutationObserver(drawDots);mo.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  matchMedia('(prefers-color-scheme:dark)').addEventListener('change',drawDots);
}
const live=window.claude?.hot;
live?.snapshot?.(()=>({...S,num:$('num').value}));
if(live?.ready)live.ready(start);else start(live?.data);
}
