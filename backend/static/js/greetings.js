document.addEventListener('DOMContentLoaded',()=>{
  const greeting=document.querySelector('[data-day-greeting]');
  if(!greeting)return;
  const tenantName=greeting.dataset.tenantName;
  const days=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const refresh=()=>{
    const now=new Date();
    const hour=now.getHours();
    const salutation=hour<12?'Good morning':hour<18?'Good afternoon':'Good evening';
    greeting.textContent=tenantName&&tenantName!=='TableTap'
      ?`${salutation} · Welcome to ${tenantName}`
      :`${salutation} · Happy ${days[now.getDay()]}`;
    greeting.setAttribute('aria-label',tenantName&&tenantName!=='TableTap'
      ?`${salutation}. Welcome to ${tenantName}. Today is ${days[now.getDay()]}.`
      :`${salutation}. Today is ${days[now.getDay()]}.`);
  };
  refresh();
  window.setInterval(refresh,60000);
});
