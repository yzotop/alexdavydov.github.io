const article=document.querySelector('.p4');
if(article && article.querySelector(".choices")){
 const box=article.querySelector('.choices'),states=article.querySelectorAll('.state');
 function choose(n){
  article.querySelectorAll(".r5map g").forEach((g,i)=>g.classList.toggle("active",i===n));
  states.forEach((s,i)=>s.hidden=i!==n);
  box.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===n)));
 }
 choose(0);
 box.hidden=false;
 box.onclick=e=>{if(e.target.matches('button'))choose(Number(e.target.dataset.step))};
}
