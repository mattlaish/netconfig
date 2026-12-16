"""Presentation-only NOC layout over the existing admitted Dashboard result."""
import html

WIDGETS = ("overview", "changes", "traffic", "correlation", "analysis")


def widget(key, content):
    if key not in WIDGETS:
        raise ValueError("Unknown Dashboard widget")
    return f'<section data-noc-widget="{key}">{content}</section>' if content else ""


def dashboard_content(sess, tabs, required, optional):
    # Mandatory cards and attention (including approval details) never enter the layout editor.
    user = html.escape(sess["username"], quote=True)
    role = html.escape(sess["role"], quote=True)
    return (f'<div id="noc-content" data-noc-user="{user}" data-noc-role="{role}">'
            f'{tabs}<div id="noc-required">{required}</div>'
            f'<div id="noc-widgets">{optional}</div></div>')


NOC_CSS = """
#noc-console:fullscreen{background:var(--bg);color:var(--text);padding:16px;overflow:auto;box-sizing:border-box}
#noc-console .noc-tools{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:8px 0}
#noc-console .noc-tools input,#noc-console .noc-tools select{width:auto;max-width:100%;margin:0}
#noc-console #noc-editor{margin:8px 0 16px}
#noc-console #noc-widget-controls>div{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0}
#noc-console #noc-widget-controls label{flex:1;min-width:160px;margin:0}
#noc-console #noc-widgets{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px;align-items:start}
#noc-console [data-noc-widget="overview"]{grid-column:1/-1}
#noc-console [data-noc-widget]{min-width:0;overflow-wrap:anywhere}
#noc-console #noc-refresh-status,#noc-console #noc-layout-status{margin:6px 0}
"""

# A small, bounded, data-only preference model. No data records, cookies or session tokens are stored.
NOC_JS = r"""
(function(){
  'use strict';
  const ids=['overview','changes','traffic','correlation','analysis'];
  const labels={overview:'Network overview',changes:'Recent configuration changes',traffic:'Top traffic',correlation:'Incidents, alerts and correlation',analysis:'Analysis service health'};
  const defaultLayout=()=>({order:ids.slice(),hidden:[]});
  const validName=n=>typeof n==='string'&&n.trim()===n&&n.length>0&&n.length<=64&&!/[\x00-\x1f\x7f]/.test(n);
  function normalizeLayout(value){
    const v=value&&typeof value==='object'?value:{};
    const clean=a=>Array.isArray(a)?ids.filter(k=>a.includes(k)):[];
    const order=Array.isArray(v.order)?v.order.filter((k,i,a)=>ids.includes(k)&&a.indexOf(k)===i):[];
    return {order:order.concat(ids.filter(k=>!order.includes(k))),hidden:clean(v.hidden)};
  }
  function normalizeState(value){
    const v=value&&typeof value==='object'?value:{};
    const profiles=[];
    if(Array.isArray(v.profiles))for(const p of v.profiles.slice(0,12)){
      if(p&&validName(p.name)&&!profiles.some(x=>x.name===p.name))profiles.push({name:p.name,layout:normalizeLayout(p.layout)});
    }
    if(!profiles.some(p=>p.name==='Default')){profiles.splice(11);profiles.unshift({name:'Default',layout:defaultLayout()});}
    return {profiles,active:profiles.some(p=>p.name===v.active)?v.active:'Default'};
  }
  const root=document.getElementById('noc-console');
  if(!root)return;
  const $=id=>document.getElementById(id);
  const original=$('noc-content');
  const user=original.dataset.nocUser,role=original.dataset.nocRole;
  const key=user?'netconfig-noc-layout-v1:'+encodeURIComponent(user):null;
  const status=$('noc-layout-status'), editor=$('noc-editor'), selector=$('noc-profile'), name=$('noc-name');
  const controls=$('noc-widget-controls'), auto=$('noc-auto'), refreshStatus=$('noc-refresh-status');
  const signIn=$('noc-sign-in'), refreshButton=$('noc-refresh'), fullscreen=$('noc-fullscreen');
  let state=normalizeState(null),draft=defaultLayout(),busy=false,stopped=false,generation=0;
  try{if(key){const saved=localStorage.getItem(key);if(saved&&saved.length<=32768)state=normalizeState(JSON.parse(saved));}}
  catch(e){status.textContent='Saved layout unavailable; using defaults.';}
  function persist(){
    try{if(!key)throw Error('no user');localStorage.setItem(key,JSON.stringify(state));return true;}
    catch(e){return false;}
  }
  function loadDraft(){draft=normalizeLayout(state.profiles.find(p=>p.name===state.active).layout);}
  function profileList(){
    selector.replaceChildren();
    state.profiles.forEach(p=>{const o=document.createElement('option');o.value=p.name;o.textContent=p.name;selector.append(o);});
    selector.value=state.active;name.value=state.active;$('noc-delete').disabled=state.active==='Default';
  }
  function available(){return Array.from($('noc-widgets').children).filter(el=>ids.includes(el.dataset.nocWidget));}
  function apply(){
    const box=$('noc-widgets'), nodes=available();
    draft.order.forEach(k=>{const el=nodes.find(n=>n.dataset.nocWidget===k);if(el){el.hidden=draft.hidden.includes(k);box.append(el);}});
  }
  function buildControls(focusId){
    controls.replaceChildren();
    const present=new Set(available().map(el=>el.dataset.nocWidget));
    const visibleOrder=draft.order.filter(k=>present.has(k));
    visibleOrder.forEach((k,i)=>{
      const line=document.createElement('div'), label=document.createElement('label'), cb=document.createElement('input');
      cb.type='checkbox';cb.id='noc-show-'+k;cb.checked=!draft.hidden.includes(k);
      label.append(cb,document.createTextNode(' '+labels[k]));line.append(label);
      cb.addEventListener('change',()=>{draft.hidden=draft.hidden.filter(x=>x!==k);if(!cb.checked)draft.hidden.push(k);apply();status.textContent='Unsaved layout changes.';});
      [-1,1].forEach(step=>{
        const b=document.createElement('button');b.type='button';b.id='noc-move-'+k+(step<0?'-up':'-down');
        b.textContent=step<0?'Up':'Down';b.setAttribute('aria-label','Move '+labels[k]+(step<0?' up':' down'));
        b.disabled=i+step<0||i+step>=visibleOrder.length;
        b.addEventListener('click',()=>{
          const j=draft.order.indexOf(k),other=draft.order.indexOf(visibleOrder[i+step]);
          if(other<0)return;[draft.order[j],draft.order[other]]=[draft.order[other],draft.order[j]];
          apply();buildControls(b.id);status.textContent='Unsaved layout changes.';
        });line.append(b);
      });controls.append(line);
    });
    if(focusId){const b=$(focusId);if(b&&!b.disabled)b.focus();else if(b){const cb=b.parentElement.querySelector('input');if(cb)cb.focus();}}
  }
  function activate(){loadDraft();profileList();apply();buildControls();}
  selector.addEventListener('change',()=>{if(!state.profiles.some(p=>p.name===selector.value))return;
    state.active=selector.value;activate();status.textContent=persist()?'Layout loaded.':'Layout loaded for this page only; local storage unavailable.';});
  $('noc-save').addEventListener('click',()=>{
    const n=name.value.trim();if(!validName(n)){status.textContent='Enter a layout name of 1–64 characters.';return;}
    const existing=state.profiles.find(p=>p.name===n);
    if(!existing&&state.profiles.length>=12){status.textContent='At most 12 named layouts; delete one first.';return;}
    if(existing)existing.layout=normalizeLayout(draft);else state.profiles.push({name:n,layout:normalizeLayout(draft)});
    state.active=n;profileList();status.textContent=persist()?'Layout saved on this browser.':'Layout kept for this page only; local storage unavailable.';
  });
  $('noc-delete').addEventListener('click',()=>{if(state.active==='Default')return;
    if(!window.confirm('Delete the selected saved layout?'))return;
    state.profiles=state.profiles.filter(p=>p.name!==state.active);state.active='Default';activate();
    status.textContent=persist()?'Layout deleted.':'Layout removed for this page only; local storage unavailable.';});
  $('noc-reset').addEventListener('click',()=>{draft=defaultLayout();apply();buildControls();status.textContent='Default arrangement restored; Save to keep it.';});
  fullscreen.addEventListener('click',async()=>{
    try{if(document.fullscreenElement===root)await document.exitFullscreen();else if(root.requestFullscreen)await root.requestFullscreen();else throw Error('unsupported');}
    catch(e){status.textContent='Fullscreen unavailable in this browser.';}
  });
  document.addEventListener('fullscreenchange',()=>{fullscreen.textContent=document.fullscreenElement===root?'Exit fullscreen':'Fullscreen';});
  function stop(message,clear){
    stopped=true;generation++;auto.checked=false;auto.disabled=true;refreshButton.disabled=true;
    refreshStatus.textContent=message;signIn.hidden=false;editor.hidden=true;
    if(clear)$('noc-content').replaceChildren();
  }
  function paused(){return document.hidden||editor.open||$('noc-content').contains(document.activeElement);}
  async function refresh(){
    if(stopped||busy)return;
    if(paused()){refreshStatus.textContent='Refresh paused while this page is hidden or you use Dashboard controls.';return;}
    busy=true;const attempt=++generation;
    try{
      const response=await fetch('/dashboard',{headers:{'X-NetConfig-Dashboard':'refresh'},cache:'no-store',credentials:'same-origin',redirect:'manual'});
      if(response.type==='opaqueredirect'||response.status===401||response.status===403||response.redirected||response.status===303){stop('Session or access changed. Sign in again before refreshing.',true);return;}
      if(!response.ok)throw Error('refresh failed');
      const doc=new DOMParser().parseFromString(await response.text(),'text/html');
      const next=doc.getElementById('noc-content');
      if(!next||next.dataset.nocUser!==user||next.dataset.nocRole!==role||!next.querySelector('#noc-required')||!next.querySelector('#noc-widgets')){
        stop('Dashboard access or response changed. Reload by signing in again.',true);return;
      }
      if(next.querySelector('script,iframe,object,embed,form,style'))throw Error('unexpected fragment');
      if(attempt!==generation||paused())return;
      const old=$('noc-content'), details={};
      available().forEach(el=>{const d=el.querySelector('details');if(d)details[el.dataset.nocWidget]=d.open;});
      const windowX=window.scrollX,windowY=window.scrollY,rootX=root.scrollLeft,rootY=root.scrollTop;
      old.replaceWith(document.importNode(next,true));apply();buildControls();
      available().forEach(el=>{const d=el.querySelector('details');if(d&&Object.hasOwn(details,el.dataset.nocWidget))d.open=details[el.dataset.nocWidget];});
      root.scrollLeft=rootX;root.scrollTop=rootY;window.scrollTo(windowX,windowY);
      refreshStatus.textContent='Updated '+new Date().toLocaleTimeString()+' (display refresh, not evidence freshness).';
    }catch(e){if(attempt===generation&&!stopped){auto.checked=false;refreshStatus.textContent='Refresh failed. Last displayed results may be stale; use Refresh to retry.';}}
    finally{busy=false;}
  }
  refreshButton.addEventListener('click',refresh);
  auto.addEventListener('change',()=>{if(!auto.checked){generation++;refreshStatus.textContent='Automatic refresh paused.';}else{refreshStatus.textContent='Automatic passive refresh enabled.';refresh();}});
  setInterval(()=>{if(auto.checked)refresh();},30000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden&&auto.checked)refresh();});
  activate();
})();
"""


def dashboard_shell(content):
    return (f'<style>{NOC_CSS}</style><div id="noc-console">'
            '<div class="noc-tools"><button type="button" id="noc-fullscreen" class="ghost">Fullscreen</button>'
            '<label><input type="checkbox" id="noc-auto"> Auto refresh (30 s)</label>'
            '<button type="button" id="noc-refresh" class="ghost">Refresh</button>'
            '<a id="noc-sign-in" href="/login?next=%2Fdashboard" hidden>Sign in again</a></div>'
            '<p id="noc-refresh-status" class="muted" role="status">Automatic refresh paused. Passive updates do not extend session lifetime.</p>'
            '<details id="noc-editor" class="panel"><summary><b>Dashboard layout</b></summary>'
            '<p class="muted">Saved in this browser for this account only. Layout names are labels, not site filters or access permissions. Do not put secrets in names. Required attention and approvals cannot be hidden.</p>'
            '<div class="noc-tools"><label for="noc-profile">Saved layout</label><select id="noc-profile"></select>'
            '<label for="noc-name">Layout name</label><input id="noc-name" maxlength="64" autocomplete="off">'
            '<button type="button" id="noc-save">Save</button><button type="button" id="noc-delete" class="ghost">Delete</button>'
            '<button type="button" id="noc-reset" class="ghost">Reset arrangement</button></div>'
            '<div id="noc-widget-controls"></div><p role="status" id="noc-layout-status" class="muted"></p></details>'
            f'{content}</div><script>{NOC_JS}</script>')
