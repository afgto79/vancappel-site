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
