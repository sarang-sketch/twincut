// One seekable clock. Nothing depends on playback history or a wall clock.
const tl = gsap.timeline({paused:true});
window.__timelines = window.__timelines || {};
const refit = [];
const stage = document.getElementById("stage");
const W = stage.offsetWidth, H = stage.offsetHeight;
const ease = name => ({"ease-out":"power1.out","ease-in":"power1.in",
  "ease-in-out":"power1.inOut",linear:"none"}[name] || name || "none");

function animation(a, target, time, exit) {
  if (!a || !a.duration || a.type === "none") return;
  const d = a.distance_px ?? H*.06;
  const pose = {fade:{opacity:0},rise:{y:d},"fade-up":{opacity:0,y:d},
    "fade-down":{opacity:0,y:-d},"slide-left":{x:d,opacity:0},
    "slide-right":{x:-d,opacity:0},"scale-in":{scale:.72,opacity:0},
    "scale-out":{scale:1.3,opacity:0},"blur-in":{filter:"blur(16px)",opacity:0},
    "line-mask-reveal":{clipPath:"inset(100% 0% 0% 0%)"},
    "bounce-in":{scale:.6,opacity:0}}[a.type];
  if (a.type==="line-mask-reveal") target.style.clipPath="inset(0% 0% 0% 0%)";
  const opts = {...pose,duration:a.duration,ease:ease(a.easing || (a.type==="bounce-in"?"back.out(1.6)":"ease-out"))};
  if (exit) tl.to(target,opts,time-a.duration);
  else tl.from(target,opts,time);
}

for (const [id,start,dur,e] of layers) {
  const box=document.getElementById(id), item=box.firstElementChild;
  if (e.kind==="scene") {
    tl.set(box,{opacity:1},start);
    if (start+dur < lengthSeconds-1e-7) tl.set(box,{opacity:0},start+dur);
    continue;
  }
  if (e.kind==="transition") {
    const end=e.effect==="fade"?{opacity:0}:{clipPath:"inset(0 100% 0 0)"};
    tl.to(box,{...end,duration:dur,ease:"none"},start);
    continue;
  }
  const text=e.kind==="text";
  const w=W*(e.w_pct ?? (text ? 2*Math.min(e.x_pct,100-e.x_pct):100))/100;
  const h=H*(e.h_pct ?? (text ? e.size_pct*1.45*(e.user_text.split("\n").length):100))/100;
  Object.assign(box.style,{left:(W*e.x_pct/100-w/2)+"px",top:(H*e.y_pct/100-h/2)+"px",
    width:w+"px",height:h+"px",borderRadius:(e.border_radius_px||0)+"px",
    overflow:text?"visible":"hidden",boxShadow:e.shadow||"none",visibility:"hidden"});
  if (text) {
    const align=e.align||"center";
    item.textContent=e.user_text;
    Object.assign(item.style,{whiteSpace:"pre",display:"flex",alignItems:"center",
      justifyContent:{left:"flex-start",right:"flex-end",center:"center"}[align],
      textAlign:align,lineHeight:String(e.line_height??1.06),fontFamily:e.font_family||theme.font_family||"Arial",
      fontWeight:e.weight||700,letterSpacing:(e.tracking_px||0)+"px",color:e.colour||"#FFFFFF",
      backgroundColor:e.bg||"transparent",borderRadius:box.style.borderRadius,overflow:"visible"});
    const fit=()=>{
      let size=H*e.size_pct/100;
      item.style.fontSize=size+"px";
      while (size>4 && (item.scrollWidth>w+1 || item.scrollHeight>h+1)) {
        size-=.5; item.style.fontSize=size+"px";
      }
      item.dataset.fittedSize=String(size);
    };
    fit();
    refit.push(fit);
  } else if (e.kind==="shape") {
    item.style.backgroundColor=e.colour;
    item.style.border=e.border||"none";
    item.style.borderRadius=box.style.borderRadius;
  } else {
    item.style.objectFit=e.fit||"cover";
    item.style.objectPosition=(e.focus_x_pct??50)+"% "+(e.focus_y_pct??50)+"%";
    const m=e.motion;
    if (m) tl.fromTo(item,{scale:m.from_scale??1,x:m.from_x??0,y:m.from_y??0},
      {scale:m.to_scale??1,x:m.to_x??0,y:m.to_y??0,duration:dur,ease:ease(m.easing)},start);
  }
  tl.set(box,{visibility:"visible"},start);
  if (start+dur < lengthSeconds-1e-7) tl.set(box,{visibility:"hidden"},start+dur);
  animation(e.animation_in,box,start,false);
  animation(e.animation_out,box,start+dur,true);
  let prev=0;
  for (const {at,ease:curve,...pose} of e.keyframes||[]) {
    if (at===0) tl.set(box,pose,start);
    else tl.to(box,{...pose,ease:ease(curve),duration:at-prev},start+prev);
    prev=at;
  }
}
tl.to({},{duration:lengthSeconds},0);
document.fonts.ready.then(() => {
  for (const fit of refit) fit();
  window.__timelines.main = tl;
  if (typeof window.__hfForceTimelineRebind === "function") window.__hfForceTimelineRebind();
});
