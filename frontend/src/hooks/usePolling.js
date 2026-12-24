import {useCallback,useEffect,useRef,useState} from 'react';
export function usePolling(load,ms,initial=null){
  const [data,setData]=useState(initial);const [error,setError]=useState('');const [loading,setLoading]=useState(true);
  const inFlight=useRef(false);const failures=useRef(0);
  const refresh=useCallback(async()=>{
    if(inFlight.current)return true;
    inFlight.current=true;
    try{setError('');setData(await load());failures.current=0;return true;}
    catch(problem){failures.current=Math.min(failures.current+1,5);setError(problem.message||'Could not load data.');return false;}
    finally{inFlight.current=false;setLoading(false);}
  },[load]);
  useEffect(()=>{
    let timer;let disposed=false;
    const schedule=()=>{if(disposed)return;const base=Math.min(ms*(2**failures.current),30000);const delay=Math.round(base*(.9+Math.random()*.2));timer=window.setTimeout(async()=>{if(!document.hidden)await refresh();schedule();},delay);};
    const visible=()=>{if(!document.hidden){window.clearTimeout(timer);refresh().finally(schedule);}};
    refresh().finally(schedule);document.addEventListener('visibilitychange',visible);
    return()=>{disposed=true;window.clearTimeout(timer);document.removeEventListener('visibilitychange',visible);};
  },[refresh,ms]);
  return {data,error,loading,refresh};
}
