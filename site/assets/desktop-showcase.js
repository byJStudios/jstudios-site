/* Skolary showcase: responsive layout and pointer-specific display magnification.
 * Static content and links remain usable without JavaScript. No external dependencies. */
(() => {
  'use strict';
  const root=document.querySelector('.sk-interactive');
  if(!root)return;
  const stage=root.querySelector('.sk-showcase-stage');
  const tabs=root.querySelector('.sk-showcase-tabs');
  const panels=[...root.querySelectorAll('.sk-showcase-panel')];
  const initial={"ll-live": [1, 50, 50], "ll-lenses": [2.4, 100, 16], "ll-controls": [2.4, 100, 55], "mc-overview": [1, 50, 50], "mc-analysis": [1.45, 17, 60], "mc-profiles": [2.1, 94, 58]};
  const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
  const setView=(view,zoom,x,y)=>{
    view.style.setProperty('--screen-zoom',String(zoom));
    view.style.setProperty('--screen-origin-x',clamp(x,0,100)+'%');
    view.style.setProperty('--screen-origin-y',clamp(y,0,100)+'%');
  };
  const reset=view=>{
    view.removeAttribute('data-zooming');
    for(const key of ['--screen-zoom','--screen-origin-x','--screen-origin-y'])view.style.removeProperty(key);
  };
  function position(screen,x,y){
    const r=screen.getBoundingClientRect();
    return [clamp((x-r.left)/Math.max(r.width,1)*100,0,100),clamp((y-r.top)/Math.max(r.height,1)*100,0,100)];
  }
  const items=panels.map(panel=>{
    const key=panel.dataset.feature;
    const figure=panel.querySelector('.sk-feature-media');
    const view=figure.querySelector('.sk-device-view');
    const screen=view.querySelector('.sk-device-screen');
    const btn=document.createElement('button');
    btn.type='button';btn.id='sk-tab-'+key;btn.textContent=panel.dataset.label;
    btn.setAttribute('role','tab');btn.setAttribute('aria-controls',panel.id);
    panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby',btn.id);
    panel.tabIndex=0;
    tabs.append(btn);stage.append(figure);
    const hover=e=>{
      // A tablet can use a mouse and a PC can use touch. Actual event type wins.
      if(e.pointerType!=='mouse'&&(e.pointerType!=='pen'||e.buttons!==0||e.pressure>0))return;
      if(e.buttons!==0)return;
      const [x,y]=position(screen,e.clientX,e.clientY);
      view.setAttribute('data-zooming','');
      // Map the pointer to the actual visible source pixel at the initial zoom.
      // Keep that pixel under the pointer while magnifying, even on pre-zoomed views.
      const [base,ox,oy]=initial[key];
      const z=key==='attendance'?4.2:Math.max(2.6,base*1.85);
      const origin=(f,o)=>(z*(f+(base-1)*o)/base-f)/(z-1);
      setView(view,z,origin(x,ox),origin(y,oy));
    };
    screen.addEventListener('pointerenter',hover);
    screen.addEventListener('pointermove',hover);
    screen.addEventListener('pointerleave',()=>reset(view));
    screen.addEventListener('pointercancel',()=>reset(view));
    view.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse')reset(view)});
    return {key,panel,figure,view,btn};
  });
  let active=0,dialog=null;
  function select(index,focus=false){
    active=(index+items.length)%items.length;
    items.forEach((item,i)=>{
      const selected=i===active;
      item.btn.setAttribute('aria-selected',String(selected));item.btn.tabIndex=selected?0:-1;
      item.panel.hidden=!selected;item.panel.inert=!selected;item.panel.setAttribute('aria-hidden',String(!selected));
      item.figure.hidden=!selected;reset(item.view);
    });
    if(focus)items[active].btn.focus({preventScroll:true});
  }
  tabs.setAttribute('role','tablist');const narrow=matchMedia('(max-width:900px)');const orient=()=>tabs.setAttribute('aria-orientation',narrow.matches?'horizontal':'vertical');orient();narrow.addEventListener('change',orient);
  items.forEach((item,i)=>{
    item.btn.addEventListener('click',()=>select(i));
    item.btn.addEventListener('keydown',e=>{
      const next={ArrowDown:i+1,ArrowRight:i+1,ArrowUp:i-1,ArrowLeft:i-1,Home:0,End:items.length-1}[e.key];
      if(next!==undefined){e.preventDefault();select(next,true)}
    });
  });
  root.classList.add('sk-showcase-ready');stage.hidden=false;tabs.hidden=false;select(0);
  document.querySelectorAll('[data-showcase-select]').forEach(a=>a.addEventListener('click',()=>{
    const i=items.findIndex(x=>x.key===a.dataset.showcaseSelect);
    if(i>=0)select(i,true);
  }));
  if(typeof HTMLDialogElement==='undefined'||!HTMLDialogElement.prototype.showModal)return;
  function open(item,returnFocus=item.view){
    if(dialog)return;
    reset(item.view);
    const d=document.createElement('dialog');dialog=d;d.className='sk-showcase-dialog';
    d.setAttribute('aria-labelledby','sk-showcase-dialog-title');
    d.innerHTML='<div class="sk-showcase-dialog-bar"><p class="sk-showcase-dialog-title" id="sk-showcase-dialog-title"></p><div class="sk-showcase-tools" aria-label="Bildzoom"><button type="button" data-action="out" aria-label="Verkleinern">−</button><button type="button" data-action="reset" aria-label="Originalgröße wiederherstellen">100 %</button><button type="button" data-action="in" aria-label="Vergrößern">+</button></div><a class="sk-showcase-original" target="_blank" rel="noopener">Originalaufnahme ↗</a><button type="button" data-action="close" aria-label="Bildansicht schließen">×</button></div><div class="sk-showcase-dialog-body"></div><p class="sk-showcase-dialog-note">Zoom mit + / − oder zwei Fingern · Ausschnitt durch Ziehen verschieben</p>';
    d.querySelector('p').textContent=item.panel.dataset.label;
    d.querySelector('.sk-showcase-original').href=item.view.href;
    const view=item.view.cloneNode(true);
    view.removeAttribute('href');view.removeAttribute('data-feature');view.removeAttribute('aria-label');
    view.setAttribute('role','img');view.setAttribute('aria-label',item.view.querySelector('.sk-screen-image').alt);view.tabIndex=0;
    view.querySelectorAll('img').forEach(img=>img.loading='eager');
    reset(view);d.querySelector('.sk-showcase-dialog-body').append(view);
    const screen=view.querySelector('.sk-device-screen'),pointers=new Map();
    const out=d.querySelector('[data-action=out]'),plus=d.querySelector('[data-action=in]'),readout=d.querySelector('[data-action=reset]');
    let zoom=1,x=50,y=50,gesture=null;
    function apply(z=zoom,ox=x,oy=y){
      zoom=clamp(z,1,5);x=clamp(ox,0,100);y=clamp(oy,0,100);
      if(zoom===1){x=50;y=50}
      setView(view,zoom,x,y);readout.textContent=Math.round(zoom*100)+' %';out.disabled=zoom<=1;plus.disabled=zoom>=5;
    }
    const pair=()=>[...pointers.values()].slice(0,2);
    function startGesture(){
      const p=pair();
      if(p.length===2){
        const mid=[(p[0].x+p[1].x)/2,(p[0].y+p[1].y)/2];
        const [fx,fy]=position(screen,...mid);
        gesture={mode:'pinch',distance:Math.max(1,Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y)),zoom,x,y,fx,fy,mid};
      }else if(p.length===1){gesture={mode:'pan',px:p[0].x,py:p[0].y,x,y}}
      else gesture=null;
      view.toggleAttribute('data-zooming',p.length>0);
    }
    screen.addEventListener('pointerdown',e=>{
      if(e.pointerType==='mouse'&&e.button!==0)return;
      if(pointers.size>=2)return;
      e.preventDefault();pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
      screen.setPointerCapture(e.pointerId);startGesture();
    });
    screen.addEventListener('pointermove',e=>{
      if(!pointers.has(e.pointerId)||!gesture)return;
      pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});const p=pair(),r=screen.getBoundingClientRect();
      if(gesture.mode==='pinch'&&p.length===2){
        const z=clamp(gesture.zoom*Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y)/gesture.distance,1,5);
        const mid=[(p[0].x+p[1].x)/2,(p[0].y+p[1].y)/2];
        const ox=z>1?(gesture.x*(gesture.zoom-1)+gesture.fx*(z-gesture.zoom)-(mid[0]-gesture.mid[0])*100/Math.max(r.width,1))/(z-1):50;
        const oy=z>1?(gesture.y*(gesture.zoom-1)+gesture.fy*(z-gesture.zoom)-(mid[1]-gesture.mid[1])*100/Math.max(r.height,1))/(z-1):50;
        apply(z,ox,oy);
      }else if(gesture.mode==='pan'&&zoom>1){
        apply(zoom,gesture.x-(e.clientX-gesture.px)*100/(Math.max(r.width,1)*(zoom-1)),gesture.y-(e.clientY-gesture.py)*100/(Math.max(r.height,1)*(zoom-1)));
      }
    });
    const finish=e=>{if(pointers.delete(e.pointerId))startGesture()};
    ['pointerup','pointercancel','lostpointercapture'].forEach(t=>screen.addEventListener(t,finish));
    screen.addEventListener('wheel',e=>{
      // Only intercept an explicit zoom gesture within the modal, not page scrolling.
      if(!e.ctrlKey&&!e.metaKey)return;
      e.preventDefault();const [fx,fy]=position(screen,e.clientX,e.clientY);
      const z=clamp(zoom*Math.exp(-e.deltaY*.008),1,5);
      apply(z,z>1?(x*(zoom-1)+fx*(z-zoom))/(z-1):50,z>1?(y*(zoom-1)+fy*(z-zoom))/(z-1):50);
    },{passive:false});
    d.addEventListener('keydown',e=>{
      if(e.key==='+'||e.key==='='){e.preventDefault();apply(zoom*1.35)}
      if(e.key==='-'){e.preventDefault();apply(zoom/1.35)}
      if(e.key==='0'){e.preventDefault();apply(1)}
      if(e.target===view&&zoom>1){
        const delta={ArrowLeft:[-10,0],ArrowRight:[10,0],ArrowUp:[0,-10],ArrowDown:[0,10]}[e.key];
        if(delta){e.preventDefault();apply(zoom,x+delta[0],y+delta[1])}
      }
    });
    plus.addEventListener('click',()=>apply(zoom*1.35));out.addEventListener('click',()=>apply(zoom/1.35));readout.addEventListener('click',()=>apply(1));
    const close=d.querySelector('[data-action=close]');close.addEventListener('click',()=>d.close());
    d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}});
    d.addEventListener('close',()=>{d.remove();dialog=null;returnFocus.focus({preventScroll:true})},{once:true});
    document.body.append(d);apply(1);d.showModal();close.focus();
  }
  document.querySelectorAll('[data-desktop-open]').forEach(a=>{
    const item=items.find(i=>i.key===a.dataset.desktopOpen);
    if(!item)return;
    a.setAttribute('aria-haspopup','dialog');
    a.addEventListener('click',e=>{
      if(e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();open(item,a);
    });
  });
  items.forEach(item=>{
    item.view.setAttribute('aria-haspopup','dialog');
    item.view.addEventListener('click',e=>{
      if(e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault();open(item);
    });
  });
})();
