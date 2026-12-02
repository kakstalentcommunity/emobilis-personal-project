document.addEventListener('DOMContentLoaded',()=>{
  const atmosphere=document.querySelector('[data-seasonal-atmosphere]');
  if(!atmosphere)return;
  const update=()=>{
    const now=new Date();
    const month=now.getMonth();
    const day=now.getDate();
    let season='spring';
    if(month===11&&day<26)season='festive';
    else if((month===11&&day>=26)||(month===0&&day<=7))season='new-year';
    else if(month===0||month===1||month===2)season='winter';
    else if(month>=3&&month<=4)season='spring';
    else if(month>=5&&month<=7)season='summer';
    else if(month>=8&&month<=10)season='autumn';
    atmosphere.dataset.seasonalAtmosphere=season;
    document.documentElement.dataset.season=season;
  };
  update();
  window.setInterval(update,60*60*1000);
});
