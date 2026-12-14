{
const hd=document.getElementById('hd');
if(hd){const on=()=>hd.classList.toggle('on',scrollY>60||hd.hasAttribute('data-solid'));addEventListener('scroll',on,{passive:true});on();}
const f=document.getElementById('devis-form');
if(f)f.addEventListener('submit',e=>{
 const ok=document.getElementById('ok');
 if(!f.checkValidity()){e.preventDefault();const more=f.querySelector('details');const bad=f.querySelector(':invalid');if(more&&bad&&more.contains(bad))more.open=true;f.reportValidity();return}
 if(f.getAttribute('action').includes('{{')){e.preventDefault();ok.hidden=false;ok.textContent=f.dataset.mock}
});
}
{
// sélecteur de langue : fermer le menu au clic extérieur ou avec Échap
const L=document.querySelector('details.lang');
if(L){document.addEventListener('click',e=>{if(L.open&&!L.contains(e.target))L.open=false});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&L.open){L.open=false;L.querySelector('summary').focus()}})}
}
