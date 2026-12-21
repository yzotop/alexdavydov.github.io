(()=>{
 const root=document.querySelector('.c6');
 if(!root)return;
 const opts=root.querySelectorAll('.opts'),buttons=[...root.querySelectorAll('.opts button')],samples=[...root.querySelectorAll('.sample')],drafts=[...root.querySelectorAll('.draft')];
 function pick(index){
  buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i%samples.length===index)));
  samples.forEach((el,i)=>{el.hidden=i!==index;drafts[i].hidden=i!==index});
 }
 buttons.forEach((b,i)=>b.addEventListener('click',()=>pick(i%samples.length)));
 pick(0);
 opts.forEach(o=>o.hidden=false);
 drafts.forEach(el=>{
  const field=el.querySelector('textarea'),button=el.querySelector('button'),status=el.querySelector('[role=status]');
  button.hidden=false;
  field.addEventListener('input',()=>status.textContent='');
  button.addEventListener('click',async()=>{
   const text=field.value.trim();
   if(!text){field.focus();status.textContent='Сначала напишите сообщение.';return}
   try{await navigator.clipboard.writeText(text);status.textContent='Скопировано. Вставьте текст в выбранный мессенджер или письмо.'}
   catch{field.focus();field.select();status.textContent='Текст выделен. Скопируйте его вручную.'}
  })
 });
 root.querySelectorAll('a[data-jump]').forEach(a=>a.addEventListener('click',event=>{
  event.preventDefault();
  root.querySelector('#'+a.dataset.jump).focus();
  root.querySelector('#'+a.dataset.jump).scrollIntoView({block:'start'});
 }))
})();
