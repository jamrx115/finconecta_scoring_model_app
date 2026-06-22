const $ = (id) => document.getElementById(id);
const money = (v) => new Intl.NumberFormat('es-CO',{style:'currency',currency:'COP',maximumFractionDigits:0}).format(Number(v||0));
const pct = (v) => v===null || v===undefined ? 'N/A' : (Number(v)*100).toFixed(2)+'%';
const api = '';
const form = $('scoreForm');

const cases = {
  good:{edad:42, ingreso:4200000, gastos:1500000, monto_solicitado:900000, antiguedad_laboral:8, tiempo_formulario:260, num_intentos:1},
  review:{edad:29, ingreso:2600000, gastos:1450000, monto_solicitado:1250000, antiguedad_laboral:2, tiempo_formulario:240, num_intentos:1},
  reject:{edad:24, ingreso:1800000, gastos:1350000, monto_solicitado:2400000, antiguedad_laboral:1, tiempo_formulario:120, num_intentos:3}
};
function fillCase(c){Object.entries(c).forEach(([k,v])=>form.elements[k].value=v)}
$('caseGood').onclick=()=>fillCase(cases.good);
$('caseReview').onclick=()=>fillCase(cases.review);
$('caseReject').onclick=()=>fillCase(cases.reject);

async function init(){
  try{const h=await fetch('/health').then(r=>r.json()); $('health').textContent=`API OK · ${h.model_version}`;}catch(e){$('health').textContent='API no disponible'}
  await loadModel(); await loadHistory(); fillCase(cases.good);
}
async function loadModel(){
 const data=await fetch('/api/model').then(r=>r.json());
 const m=data.metadata;
 $('model').innerHTML=`<div class="param">
  <div><small>Versión</small><b>${m.model_version}</b></div><div><small>Tipo</small><b>${m.model_type}</b></div>
  <div><small>AUC-ROC</small><b>${Number(m.auc_roc).toFixed(4)}</b></div><div><small>N entrenamiento</small><b>${m.training_records}</b></div>
 </div><h3>Coeficientes</h3><table><tbody>${data.coefficients.map(c=>`<tr><td>${c.feature_name}</td><td>${Number(c.coefficient).toFixed(6)}</td></tr>`).join('')}</tbody></table>`;
}
function payload(){return Object.fromEntries([...new FormData(form).entries()].map(([k,v])=>[k, k==='num_intentos'||k==='edad'?parseInt(v):parseFloat(v)]));}
form.onsubmit=async(e)=>{
 e.preventDefault();
 const res=await fetch('/api/score',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});
 if(!res.ok){alert(await res.text()); return;}
 const r=await res.json(); renderResult(r); await loadHistory();
};
function renderResult(r){
 $('resultEmpty').hidden=true; $('result').hidden=false;
 $('score').textContent=r.score===null?'—':Number(r.score).toFixed(0);
 $('decision').textContent=r.decision; $('decision').className='badge '+r.decision;
 $('pd').textContent=pct(r.prob_default); $('logit').textContent=r.logit?.toFixed?.(4) ?? r.logit;
 $('cupo').textContent=money(r.cupo_max_cop); $('tea').textContent=pct(r.tasa_ea);
 $('derived').textContent=JSON.stringify({dti:r.dti,rci:r.rci,score_digital:r.score_digital,codigo_rechazo:r.codigo_rechazo},null,2);
 $('rules').innerHTML=r.applied_rules.map(x=>`<li><b>${x.code}</b> · ${x.type} · ${x.message}</li>`).join('');
 const tbody=document.querySelector('#breakdown tbody');
 tbody.innerHTML=Object.keys(r.normalized_features).map(k=>`<tr><td>${k}</td><td>${Number(r.normalized_features[k]).toFixed(6)}</td><td>${Number(r.contributions[k]).toFixed(6)}</td></tr>`).join('')+`<tr><td><b>intercept</b></td><td>—</td><td><b>${Number(r.contributions.intercept).toFixed(6)}</b></td></tr>`;
}
async function loadHistory(){
 const rows=await fetch('/api/history').then(r=>r.json());
 document.querySelector('#history tbody').innerHTML=rows.map(x=>`<tr><td>${new Date(x.created_at).toLocaleString()}</td><td>${money(x.ingreso)}</td><td>${money(x.monto_solicitado)}</td><td>${Number(x.dti).toFixed(2)}</td><td>${Number(x.rci).toFixed(2)}</td><td>${x.score?Number(x.score).toFixed(0):'—'}</td><td><span class="badge ${x.decision}">${x.decision}</span></td><td>${x.codigo_rechazo||''}</td></tr>`).join('');
}
init();
