{
const T={"Lois et décrets":"#9A4410","Recommandations":"#0b5d63","Études et pratiques":"#16213D","Actualité régionale":"#C2560F"};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fd=d=>new Date(d+"T12:00:00").toLocaleDateString("fr-FR",{day:"numeric",month:"long",year:"numeric"});
const box=document.getElementById("actus"),lim=+box.dataset.limit||0,pas=+box.dataset.pas||0,chips=document.getElementById("chips");
fetch("actualites.json",{cache:"no-cache"}).then(r=>r.json()).then(a=>{
 a.sort((x,y)=>y.date.localeCompare(x.date));
 const vues={};a.forEach(n=>{const k=vues[n.date]=(vues[n.date]||0)+1;n.ancre="a-"+n.date+(k>1?"-"+k:"")});
 // actualité à la une : prioritaire, sinon "une":true, sinon la plus récente
 const une=a.find(n=>n.une==="prioritaire")||a.find(n=>n.une)||a[0],ban=document.getElementById("une-actu");
 if(ban&&une){const autres=[...document.querySelectorAll(".une")].filter(u=>u!==ban);
  if(une.une==="prioritaire")autres.forEach(u=>u.hidden=true);
  if(autres.every(u=>u.hidden)){ban.querySelector(".une-txt").innerHTML=`<strong>${esc(une.une_titre||une.titre)}</strong>`;ban.hidden=false}}
 let vus=pas;const cible=()=>/^#a-/.test(location.hash)?a.findIndex(n=>"#"+n.ancre===location.hash):-1;
 const draw=f=>{const tout=a.filter(n=>!f||n.theme===f),l=tout.slice(0,lim||vus||999);box.innerHTML=l.map(n=>`<article class="card actu"${n===une?' id="une"':""}><div class="when"><span class="tag" style="background:${T[n.theme]||"#16213D"}">${esc(n.theme)}</span> ${fd(n.date)}</div><h3 id="${n.ancre}">${esc(n.titre)}</h3><p>${esc(n.texte)}</p><a href="${esc(n.url)}" rel="noopener">Source : ${esc(n.source)} →</a></article>`).join("")||"<p>Aucune actualité pour ce thème.</p>";
  document.getElementById("actus-plus")?.remove();
  if(pas&&tout.length>l.length){const p=document.createElement("p");p.className="plus";p.id="actus-plus";p.innerHTML=`<button type="button" class="btn ghost">Afficher les ${tout.length-l.length} actualités plus anciennes</button>`;p.firstChild.onclick=()=>{const n=l.length;vus=999;draw(f);const h=box.children[n]?.querySelector("a");h&&h.focus({preventScroll:true})};box.after(p)}};
 const va=()=>{if(cible()<0)return;if(pas&&cible()>=vus)vus=999;draw("");document.getElementById(location.hash.slice(1))?.scrollIntoView()};
 draw("");va();addEventListener("hashchange",va);
 if(location.hash==="#une")document.getElementById("une")?.scrollIntoView();
 if(chips){chips.innerHTML=["Tous",...Object.keys(T)].map((t,i)=>`<button type="button" class="chip${i?"":" on"}" data-t="${i?t:""}">${t}</button>`).join("");chips.onclick=e=>{const b=e.target.closest(".chip");if(!b)return;chips.querySelectorAll(".chip").forEach(c=>c.classList.toggle("on",c===b));vus=pas;draw(b.dataset.t)}}
}).catch(()=>{box.innerHTML='<p>Les actualités n\'ont pas pu être chargées.</p>'});
}
