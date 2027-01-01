(function(){
  try{
    var H=location.hostname.toLowerCase();
    if(H!=='x.aladdin.vn'&&H!=='aladdin.vn'&&H!=='www.aladdin.vn')return;
    if(location.pathname.indexOf('/admin')===0)return;
    if(navigator.webdriver)return;
    if(/bot|crawl|spider|headless|preview|facebookexternalhit|lighthouse/i.test(navigator.userAgent||''))return;

    var API='https://abacus.jasoncameron.dev';
    var NS='hcs-75584c4c69';
    var d=new Date(Date.now()+7*36e5).toISOString().slice(0,10).replace(/-/g,'');
    var ga4='';
    try{ ga4=document.currentScript&&document.currentScript.dataset?document.currentScript.dataset.ga4||'':''; }catch(e){}
    var GA=false;
    if(/^G-[A-Z0-9]+$/.test(ga4)){
      try{
        window.dataLayer=window.dataLayer||[];
        function gtag(){window.dataLayer.push(arguments);}
        window.gtag=gtag;
        gtag('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'granted'});
        gtag('js',new Date());
        gtag('config',ga4);
        var sc=document.createElement('script');
        sc.async=true;
        sc.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(ga4);
        (document.head||document.documentElement).appendChild(sc);
        GA=true;
      }catch(e){}
    }

    function hit(k){
      try{
        return fetch(API+'/hit/'+NS+'/'+k,{method:'GET',keepalive:true,referrerPolicy:'no-referrer',credentials:'omit'});
      }catch(e){ return Promise.reject(e); }
    }

    hit('xem-tong').then(function(r){return r.json();}).then(function(j){
      if(!j||typeof j.value!=='number')return;
      var t=Number(j.value).toLocaleString('vi-VN');
      var els=document.querySelectorAll('[data-dem-xem]');
      for(var i=0;i<els.length;i++){
        var el=els[i];
        el.textContent=t;
        var khung=el.closest?el.closest('[data-dem-khung]'):null;
        if(khung)khung.removeAttribute('hidden');
      }
    }).catch(function(){});
    hit('xem-'+d).catch(function(){});

    function once(k){
      try{
        if(sessionStorage.getItem(k))return;
        sessionStorage.setItem(k,'1');
      }catch(e){}
      hit(k).catch(function(){});
    }
    once('phien-tong');
    once('phien-'+d);

    document.addEventListener('click',function(ev){
      try{
        var t=ev.target;
        var a=t&&t.closest?t.closest('a[href]'):null;
        if(!a)return;
        var h=(a.href||'').toLowerCase();
        var n=null;
        if(h.indexOf('tel:')===0)n='goi';
        else if(h.indexOf('zalo.me')>-1)n='zalo';
        else if(h.indexOf('docs.google.com/forms')>-1)n='form';
        else if(/youtube\.com|youtu\.be/.test(h))n='youtube';
        else if(/facebook\.com|m\.me/.test(h))n='facebook';
        if(!n)return;
        hit(n+'-tong').catch(function(){});
        hit(n+'-'+d).catch(function(){});
        if(GA&&window.gtag)window.gtag('event',n);
      }catch(e){}
    },true);
  }catch(e){}
})();
