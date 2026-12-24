{
const hd=document.getElementById('hd');
if(hd){const on=()=>hd.classList.toggle('on',scrollY>8||hd.hasAttribute('data-solid'));addEventListener('scroll',on,{passive:true});on();}
// mesure d'audience : un échec d'Umami ne doit jamais faire passer pour perdue une demande bien reçue
const track=n=>{try{Promise.resolve(window.umami&&umami.track(n)).catch(()=>{})}catch(e){}};
const f=document.getElementById('devis-form');
if(f)f.addEventListener('submit',e=>{
 const ok=document.getElementById('ok');
 if(!f.checkValidity()){e.preventDefault();const more=f.querySelector('details');const bad=f.querySelector(':invalid');if(more&&bad&&more.contains(bad))more.open=true;f.reportValidity();return}
 // envoi sans quitter la page ; sans JavaScript (ou pour un agent), le POST classique reste possible
 e.preventDefault();
 const btn=f.querySelector('button[type=submit]');btn.disabled=true;
 const show=(msg,good)=>{ok.hidden=false;ok.textContent=msg;ok.classList.toggle('err',!good)};
 fetch(f.action,{method:'POST',body:new FormData(f),headers:{Accept:'application/json'}})
  .then(r=>{if(!r.ok)throw r;show(f.dataset.sent,true);f.reset();track('Demande de devis envoyée')})
  .catch(()=>show(f.dataset.err,false))
  .finally(()=>{btn.disabled=false});
});
}
{
// sélecteur de langue et menu mobile : fermer au clic extérieur, au choix d'un lien ou avec Échap
for(const L of document.querySelectorAll('details.lang')){L.querySelector('.menu').addEventListener('click',e=>{if(e.target.closest('a'))L.open=false});document.addEventListener('click',e=>{if(L.open&&!L.contains(e.target))L.open=false});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&L.open){L.open=false;L.querySelector('summary').focus()}})}
}
