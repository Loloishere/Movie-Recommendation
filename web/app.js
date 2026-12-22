const $ = s => document.querySelector(s);
const app = $("#app"), status = $("#status"), tracking = $("#tracking");
let profile = localStorage.getItem("filmtrail-profile");
if (!profile) { profile = crypto.randomUUID(); localStorage.setItem("filmtrail-profile", profile); }
tracking.checked = localStorage.getItem("filmtrail-dwell") === "yes";
let visit = null, renderVersion = 0, statusTimer, lastActivity = performance.now();
let pending = new Set();
const palette = {"Science Fiction":"#dce6fb","Drama":"#ede4fb","Comedy":"#ffedcd","Romance":"#f8dce8","Mystery":"#dce7e7","Animation":"#e2f0cf","Crime":"#e6e6ee","Adventure":"#daece7"};
function note(message) { status.textContent=message; clearTimeout(statusTimer); statusTimer=setTimeout(()=>status.textContent="",3500); }
async function api(path, options={}) {
  const res = await fetch("/api" + path, {...options, headers:{"Content-Type":"application/json","X-Profile-Id":profile,...options.headers}});
  if (!res.ok) throw Error("Request failed (" + res.status + ")");
  return res.json();
}
const esc = x => String(x??"").replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function card(m) {
  const state=m.state||{}, tint=palette[m.genres[0]]||"#e6ecfa";
  return '<a class="movie" href="#movie/'+m.id+'" style="--tint:'+tint+'"><div class="movie-top"><span class="genre">'+esc(m.genres[0])+'</span><span class="year">'+m.year+'</span></div><div class="movie-body"><h2>'+esc(m.title)+'</h2><p>'+esc(m.description)+'</p>'+(m.reason?'<span class="reason">'+esc(m.reason)+'</span>':'')+((state.watched||state.watchlist||state.rating)?'<div class="movie-flags">'+[state.watched?"Watched":"",state.watchlist?"Watchlist":"",state.rating?state.rating+"/5 stars":""].filter(Boolean).join(" · ")+'</div>':'')+'</div></a>';
}
function grid(items) { return items.length ? '<div class="grid">'+items.map(card).join("")+'</div>' : '<p class="empty">No movies to show.</p>'; }
function flushDwell() {
  if (!visit || !tracking.checked) return Promise.resolve();
  const seconds = Math.min(15,Math.floor(visit.seconds));
  if (!seconds) return Promise.resolve();
  visit.seconds -= seconds;
  const entry=visit;
  const payload={event_id:crypto.randomUUID(),session_id:entry.session,seconds};
  // A unique event ID makes a retried event idempotent in the database.
  const promise=api("/movies/"+entry.id+"/dwell",{method:"POST",body:JSON.stringify(payload),keepalive:true})
    .catch(()=>{note("Could not save the last reading-time sample.");})
    .finally(()=>pending.delete(promise));
  pending.add(promise);
  return promise;
}
function clock() {
  const now=performance.now();
  if (visit) {
    const elapsed=Math.min((now-visit.tick)/1000,1.5);
    if (tracking.checked && document.visibilityState==="visible" && document.hasFocus() && now-lastActivity<60000) {
      visit.seconds+=elapsed; visit.display+=elapsed;
    }
    visit.tick=now;
    if (visit.seconds>=10) flushDwell();
    const counter=$("#read-counter");
    if(counter)counter.textContent=tracking.checked?Math.floor(visit.display)+"s":"Off";
  }
}
setInterval(clock,1000);
for (const event of ["pointerdown","pointermove","keydown","scroll","focus"]) {
  window.addEventListener(event,()=>{lastActivity=performance.now();},{passive:true});
}
document.addEventListener("visibilitychange",()=>{if(visit)visit.tick=performance.now(); if(document.hidden)flushDwell();});
window.addEventListener("blur",()=>{if(visit)visit.tick=performance.now();flushDwell();});
window.addEventListener("pagehide",()=>{flushDwell();});
tracking.addEventListener("change",()=>{
  localStorage.setItem("filmtrail-dwell",tracking.checked?"yes":"no");
  if(visit){visit.seconds=0;visit.display=0;visit.tick=performance.now();}
  if(!tracking.checked)note("Reading tracking paused. Clear previous samples anytime below.");
});
async function navigate() {
  const version=++renderVersion;
  const route=location.hash.replace(/^#/,"")||"browse";
  flushDwell(); visit=null;
  app.innerHTML='<p class="empty">Loading…</p>';
  document.querySelectorAll("[data-tab]").forEach(a=>{
    if(a.dataset.tab===route)a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current");
  });
  try {
    // Wait for queued dwell samples before refreshing recommendations.
    await Promise.all([...pending]);
    if(version!==renderVersion)return;
    if(route.startsWith("movie/")){
      const id=Number(route.split("/")[1]);
      const m=await api("/movies/"+id);
      if(version!==renderVersion)return;
      renderDetail(m);
    } else if(route==="recommendations"){
      const data=await api("/recommendations");
      if(version!==renderVersion)return;
      const affinities=Object.entries(data.affinity).filter(([,v])=>v!==0);
      app.innerHTML='<div class="topline"><div><h1>For you</h1><p class="subtitle">Discover movies ranked using your ratings, watchlist and optional reading time.</p></div></div><div class="card affinity"><h2>Your genre profile</h2><div class="affinity-list">'+(affinities.length?affinities.map(([g,s])=>'<span class="preference '+(s<0?'negative':'')+'">'+esc(g)+' '+(s>0?'+':'')+s.toFixed(2)+'</span>').join(""):'<p class="explainer">Rate or save a movie to personalize this list.</p>')+'</div></div>'+grid(data.movies);
    } else {
      const items=await api("/movies");
      if(version!==renderVersion)return;
      const history=route==="history";
      const displayed=history?items.filter(m=>m.state.watched||m.state.watchlist||m.state.rating||m.state.comment):items;
      app.innerHTML='<div class="topline"><div><h1>'+(history?"My movies":"Discover movies")+'</h1><p class="subtitle">'+(history?"Movies you have watched, saved, rated or commented on.":"Explore the catalog and teach FilmTrail what you like.")+'</p></div><input class="search" aria-label="Search movies" placeholder="Search title or genre…"></div><div id="movie-grid">'+grid(displayed)+'</div>';
      $(".search").addEventListener("input",e=>{const q=e.target.value.trim().toLowerCase();$("#movie-grid").innerHTML=grid(displayed.filter(m=>(m.title+" "+m.genres.join(" ")).toLowerCase().includes(q)));});
    }
  } catch(err) { if(version===renderVersion)app.innerHTML='<p class="empty">'+esc(err.message)+'</p>'; }
}
function renderDetail(m) {
  const state=m.state||{};
  const tint=palette[m.genres[0]]||"#e6ecfa";
  app.innerHTML='<a class="back" href="#browse">← Browse movies</a><div class="detail-hero" style="--tint:'+tint+'"><div>'+m.genres.map(g=>'<span class="genre">'+esc(g)+'</span>').join("")+'</div><h1>'+esc(m.title)+'</h1><p>'+m.year+' · '+esc(m.description)+'</p></div><div class="detail-layout"><section class="card"><h2>Your activity</h2><div class="actions"><button class="button" id="watched"></button><button class="button" id="watchlist"></button></div><label class="field">Your rating <select id="rating"><option value="">Not rated</option>'+[1,2,3,4,5].map(n=>'<option value="'+n+'">'+n+' / 5</option>').join("")+'</select></label><p class="explainer">Ratings guide recommendations more strongly than browsing time. Watched status is a weak signal; it is not proof you liked a movie.</p><div class="reading"><div><h2>Active reading time</h2><p class="explainer">Only counted in the visible, focused page while you are recently active, when enabled.</p></div><strong id="read-counter">0s</strong></div></section><section class="card"><h2>Your comment</h2><p class="explainer">Save your thoughts and optionally label your sentiment. Unlabeled text is not scored yet.</p><label class="field">Comment <textarea id="comment" maxlength="2000" placeholder="What did you think?"></textarea></label><label class="field">Comment sentiment <select id="sentiment"><option value="">Not specified</option><option value="positive">Positive</option><option value="neutral">Neutral</option><option value="negative">Negative</option></select></label><button class="button primary" id="save-comment">Save comment</button></section></div>';
  let current={...state};
  function sync() {
    for(const k of ["watched","watchlist"]){
      const b=$("#"+k), active=!!current[k];
      b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active));
      b.textContent=k==="watched"?(active?"✓ Watched":"Mark as watched"):(active?"✓ In watchlist":"+ Watchlist");
    }
    $("#rating").value=current.rating??"";
  }
  async function save(values, button) {
    const previous=profile;
    if(button)button.disabled=true;
    try{
      const updated=await api("/movies/"+m.id,{method:"PATCH",body:JSON.stringify(values)});
      if(visit?.id!==m.id || previous!==profile)return;
      current=updated;sync();note("Saved. Your recommendations will update.");
    } catch(e){note(e.message);if(visit?.id===m.id)sync();}
    finally{if(button)button.disabled=false;}
  }
  sync();
  $("#comment").value=state.comment||"";
  $("#sentiment").value=state.comment_sentiment||"";
  for(const k of ["watched","watchlist"])$("#"+k).addEventListener("click",e=>save({[k]:!current[k]},e.currentTarget));
  $("#rating").addEventListener("change",e=>save({rating:e.target.value?Number(e.target.value):null},e.currentTarget));
  $("#save-comment").addEventListener("click",e=>save({comment:$("#comment").value,comment_sentiment:$("#comment").value.trim()?$("#sentiment").value||null:null},e.currentTarget));
  visit={id:m.id,session:crypto.randomUUID(),seconds:0,display:0,tick:performance.now()};
  lastActivity=performance.now();
  $("#read-counter").textContent=tracking.checked?"0s":"Off";
}
async function stopAndClear(path) {
  if(visit){visit.seconds=0;visit.display=0;visit.tick=performance.now();}
  tracking.checked=false;localStorage.setItem("filmtrail-dwell","no");
  await Promise.all([...pending]);await api(path,{method:"DELETE"});await navigate();
}
$("#clear-dwell").onclick=async()=>{try{await stopAndClear("/dwell");note("Reading-time samples cleared; tracking is off.");}catch(e){note(e.message);}};
$("#reset").onclick=async()=>{if(confirm("Delete your saved ratings, comments, watch history and reading time?"))try{await stopAndClear("/profile");note("Profile cleared.");}catch(e){note(e.message);}};
window.addEventListener("hashchange",navigate);
navigate();
