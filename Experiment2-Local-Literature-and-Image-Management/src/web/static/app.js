const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const shapes={
 book:'M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1v14',
 photo:'M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2M3 17l5-5 4 4 5-6 4 5M8 8h.1',
 star:'M12 2l3.1 6.5 7 1-5 5 1.2 7L12 18l-6.3 3.5 1.2-7-5-5 7-1z',
 folder:'M3 6q0-2 2-2h5l2 3h7q2 0 2 2v9q0 2-2 2H5q-2 0-2-2zM3 10h18',
 reload:'M20 10a8 8 0 1 0-1 7M20 4v6h-6',
 search:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0m-2 6 6 6'
};
const icon=(key,size=19)=>'<svg width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+shapes[key]+'"/></svg>';
all('i').forEach(i=>i.innerHTML=icon(i.dataset.icon));
let view='paper',kind='paper',ref=null,serial=0,timer;
const names={paper:['文献检索','PAPER SEARCH'],image:['图像探索','IMAGE SEARCH'],fav:['我的收藏','FAVORITES'],demo:['智能归档','PAPER ORGANIZER']};
const examples={paper:['Transformer 的核心架构是什么？','如何检测图像中的物体？','扩散模型如何生成图片？'],image:['一辆公交车','一只猫','棒球比赛','a giraffe']};
function notice(text,delay=3600){
 clearTimeout(timer);$('#status').hidden=!text;$('#status').textContent=text;
 if(delay)timer=setTimeout(()=>$('#status').hidden=true,delay);
}
async function api(action,data={}){
 const r=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json','X-Local-Token':$('meta[name=local-token]').content},body:JSON.stringify(data)});
 const out=await r.json().catch(()=>({error:'操作未完成，请查看终端输出并刷新页面。'}));
 if(!r.ok)throw Error(out.error||'操作失败');
 return out;
}
window.addEventListener('unhandledrejection',e=>notice(e.reason.message,8000));
async function stats(data){
 const s=data||await api('stats');
 $('#np').textContent=s.paper;$('#ni').textContent=s.image;$('#nf').textContent=s.favorites;
}
function card(r){
 const url='/asset/'+r.id, asset=url+'?thumb=1';
 const star='<button class="star '+(r.favorite?'on':'')+'" data-star="'+r.id+'" title="切换收藏" aria-label="切换收藏">'+icon('star',18)+'</button>';
 const tag=r.score==null?'':'<span class="tag">匹配分 '+r.score.toFixed(3)+'</span>';
 if(r.kind==='image')return '<article class="tile"><button class="photo" data-open="'+r.id+'"><img loading="lazy" src="'+asset+'" alt="'+esc(r.filename)+'">'+tag+'</button><div class="imagefooter">'+esc(r.filename)+'<button class="similar" data-ref="'+r.id+'">找相似</button>'+star+'</div></article>';
 const a='<a target="_blank" rel="noopener" href="'+url+'#page='+(r.page||1)+'">';
 return '<article class="paper">'+a.replace('<a ','<a class="page" ')+'<img src="'+asset+'" loading="lazy" alt="首页"></a><div class="copy"><div class="row"><h3>'+a+esc(r.title)+'</a></h3>'+star+'</div><p>'+esc(r.snippet||r.filename)+'</p><div class="meta">'+tag+(r.page?'第 '+r.page+' 页':'PDF')+a+'打开原文 ↗</a></div></div></article>';
}
async function find(){
 const id=++serial,query=$('#q').value.trim();
 $('#summary').textContent='检索中…';$('#results').innerHTML='';
 $('#clear').hidden=!query&&!ref;
 const rows=await api('find',{kind,query,k:$('#k').value,similar:ref,fav:view==='fav'});
 if(id!==serial)return;
 const label=ref?'相似图片':query?'检索结果':view==='fav'?'已收藏':kind==='paper'?'全部论文':'全部图片';
 $('#summary').textContent=label+' · '+rows.length+(kind==='paper'?' 篇':' 张');
 $('#results').className=kind==='paper'?'':'grid';
 $('#results').innerHTML=rows.map(card).join('')||'<div class="empty">'+(view==='fav'?'点击星标即可收藏。':'没有可用文件。请将文件放到 data/'+kind+'s 后更新索引。')+'</div>';
}
function switchTo(next,k){
 view=next;kind=k||(view==='image'?'image':'paper');ref=null;serial++;
 all('nav button').forEach(b=>b.classList.toggle('active',b.dataset.view===view));
 $('#title').textContent=names[view][0];$('#label').textContent=names[view][1];
 $('#tabs').hidden=view!=='fav';$('#organizer').hidden=view!=='demo';
 $('#browse').hidden=view==='demo';$('#refresh').hidden=view==='demo'||view==='fav';
 if(view==='demo')return demo('tree');
 all('#tabs button').forEach(b=>b.classList.toggle('active',b.dataset.kind===kind));
 $('#q').value='';$('#q').placeholder=kind==='paper'?'输入研究问题、论文标题或关键词':'用中文或英文描述想找的画面';
 $('#tips').innerHTML='试试'+examples[kind].map(t=>'<button>'+t+'</button>').join('');
 $('#refresh').title='扫描 data/'+kind+'s 目录';
 find();
}
all('nav button').forEach(b=>b.onclick=()=>switchTo(b.dataset.view));
all('#tabs button').forEach(b=>b.onclick=()=>switchTo('fav',b.dataset.kind));
$('#form').onsubmit=e=>{e.preventDefault();ref=null;find()};
$('#tips').onclick=e=>{if(e.target.tagName==='BUTTON'){$('#q').value=e.target.textContent;ref=null;find()}};
$('#k').onchange=find;
$('#clear').onclick=()=>{$('#q').value='';ref=null;find()};
$('#q').oninput=()=>$('#clear').hidden=!$('#q').value&&!ref;
$('#results').onclick=async e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.star){
  await stats(await api('star',{id:+b.dataset.star}));
  if(view==='fav')find();else b.classList.toggle('on');
 }else if(b.dataset.ref){
  ref=+b.dataset.ref;$('#q').value='';find();window.scrollTo(0,0);
 }else if(b.dataset.open){
  $('#lightbox').innerHTML='<img src="/asset/'+Number(b.dataset.open)+'" alt="原图">';
  $('dialog').showModal();
 }
};
$('#refresh').onclick=async()=>{
 const b=$('#refresh');b.disabled=true;notice('正在扫描 data/'+kind+'s，首次编码可能需要几分钟…',0);
 try{
  const r=await api('refresh',{kind});
  notice('新增或更新 '+r.indexed+'，跳过 '+r.skipped+'，失败 '+r.errors.length+' '+r.errors.slice(0,2).join(' '),6500);
  await stats();if(view!=='demo')find();
 }finally{b.disabled=false}
};
const apply=$('[data-mode=apply]');
$('#topics').oninput=()=>apply.disabled=true;
async function demo(mode){
 all('[data-mode]').forEach(b=>b.disabled=true);
 const topics=$('#topics').value;
 if(mode!=='tree')notice('正在处理演示副本…',0);
 try{
  const r=await api('demo',{mode,topics});
  const preview=mode==='preview';
  const rows=preview?r.files.map(f=>[f.topic,f.source.split(/[\\/]/).pop()]):r.tree.map(t=>[t.includes('/')?t.split('/')[0]:'待整理',t.split('/').pop()]);
  $('#tree').innerHTML='<h2>'+(preview?'预览 · 尚未移动':'data/demo 目录结构')+'</h2>'+ (rows.map(([t,n])=>'<div class="folder">'+icon('folder')+'<b>'+esc(t)+'</b><span>'+esc(n)+'</span></div>').join('')||'<p class="empty">点击预览分类生成副本。请先准备课程论文。</p>');
  apply.disabled=!(preview&&rows.length&&topics===$('#topics').value);
  notice((r.errors||[]).join(' ')||(mode==='apply'?'已整理演示副本':mode==='undo'?'已还原 '+r.restored+' 篇':''));
 }finally{all('[data-mode]:not([data-mode=apply])').forEach(b=>b.disabled=false)}
}
all('[data-mode]').forEach(b=>b.onclick=()=>demo(b.dataset.mode));
stats();switchTo('paper');
