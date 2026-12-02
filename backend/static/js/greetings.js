document.addEventListener('DOMContentLoaded',()=>{
  const greeting=document.querySelector('[data-day-greeting]');
  if(!greeting)return;
  const days=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const refresh=()=>{
    const now=new Date();
    const hour=now.getHours();
    const salutation=hour<12?'Good morning':hour<18?'Good afternoon':'Good evening';
    greeting.textContent=`${salutation} · Happy ${days[now.getDay()]}`;
    greeting.setAttribute('aria-label',`${salutation}. Today is ${days[now.getDay()]}.`);
  };
  refresh();
  window.setInterval(refresh,60000);
});
