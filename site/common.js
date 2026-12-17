
(function(){var d=document,h=d.documentElement;
var T=localStorage.getItem("bb-theme");if(T)h.dataset.theme=T;
var tb=d.getElementById("theme");if(tb)tb.addEventListener("click",function(){var cur=h.dataset.theme||(matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light");var n=cur==="dark"?"light":"dark";h.dataset.theme=n;try{localStorage.setItem("bb-theme",n)}catch(e){}});
var pb=d.querySelector(".progress");if(pb&&!CSS.supports("animation-timeline:scroll()")){var t=0;addEventListener("scroll",function(){if(!t){t=1;requestAnimationFrame(function(){var m=h.scrollHeight-innerHeight;pb.style.transform="scaleX("+(m>0?Math.min(1,scrollY/m):0)+")";t=0})}},{passive:true})}
var io="IntersectionObserver" in window?new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}})},{threshold:.08,rootMargin:"0px 0px -5% 0px"}):null;
d.querySelectorAll(".rv").forEach(function(e,i){e.style.setProperty("--d",(i%4)*.07+"s");io?io.observe(e):e.classList.add("in")});
d.querySelectorAll("[data-copy]").forEach(function(b){b.addEventListener("click",function(){var s=b.dataset.copy;(navigator.clipboard?navigator.clipboard.writeText(s):Promise.reject()).then(function(){b.textContent="Copied"},function(){b.textContent="Select and copy"});setTimeout(function(){b.textContent="Copy"},1600)})});
d.querySelectorAll(".tile,.mod").forEach(function(t){t.addEventListener("pointermove",function(e){var r=t.getBoundingClientRect();t.style.setProperty("--mx",e.clientX-r.left+"px");t.style.setProperty("--my",e.clientY-r.top+"px")})});
d.querySelectorAll("[data-count]").forEach(function(el){var to=parseFloat(el.dataset.count),suf=el.dataset.suffix||"",dec=(el.dataset.count.split(".")[1]||"").length;if(matchMedia("(prefers-reduced-motion:reduce)").matches)return;var t0=null;function f(t){if(!t0)t0=t;var p=Math.min(1,(t-t0)/900),e=1-Math.pow(1-p,3);el.textContent=(to*e).toFixed(dec)+suf;if(p<1)requestAnimationFrame(f)}requestAnimationFrame(f)});
})();
