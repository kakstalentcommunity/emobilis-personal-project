import React,{useEffect,useState} from 'react';

export function OrderClock({createdAt}){
  const [now,setNow]=useState(Date.now());
  useEffect(()=>{const timer=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(timer);},[]);
  const seconds=Math.max(0,Math.floor((now-new Date(createdAt).getTime())/1000));
  const hours=Math.floor(seconds/3600);const minutes=Math.floor(seconds%3600/60);const remainder=seconds%60;
  return <time dateTime={createdAt} aria-label={`Order elapsed time ${hours?`${hours} hours `:''}${minutes} minutes ${remainder} seconds`}>
    {hours?`${String(hours).padStart(2,'0')}:`:''}{String(minutes).padStart(2,'0')}:{String(remainder).padStart(2,'0')} elapsed
  </time>;
}
