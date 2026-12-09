import {useCallback,useEffect,useRef,useState} from 'react';

const TONES={
  kitchen:[{frequency:740,at:0,duration:.16},{frequency:740,at:.23,duration:.16}],
  waiter:[{frequency:880,at:0,duration:.13},{frequency:1046,at:.18,duration:.13},{frequency:1318,at:.36,duration:.2}],
};

export function useStaffAlert(events,ready,kind){
  const [enabled,setEnabled]=useState(false);
  const audioRef=useRef(null);
  const knownEvents=useRef(null);

  const play=useCallback(()=>{
    const audio=audioRef.current;
    if(!audio)return;
    const now=audio.currentTime;
    for(const tone of TONES[kind]||TONES.kitchen){
      const oscillator=audio.createOscillator();
      const gain=audio.createGain();
      oscillator.type='sine';
      oscillator.frequency.value=tone.frequency;
      gain.gain.setValueAtTime(.0001,now+tone.at);
      gain.gain.exponentialRampToValueAtTime(.16,now+tone.at+.015);
      gain.gain.exponentialRampToValueAtTime(.0001,now+tone.at+tone.duration);
      oscillator.connect(gain);gain.connect(audio.destination);
      oscillator.start(now+tone.at);oscillator.stop(now+tone.at+tone.duration);
    }
  },[kind]);

  useEffect(()=>{
    if(!ready)return;
    const current=new Set(events);
    if(knownEvents.current===null){knownEvents.current=current;return;}
    const hasNew=[...current].some(event=>!knownEvents.current.has(event));
    knownEvents.current=current;
    if(enabled&&hasNew)play();
  },[events,ready,enabled,play]);

  const toggle=useCallback(async()=>{
    if(enabled){setEnabled(false);return;}
    const AudioContextClass=window.AudioContext||window.webkitAudioContext;
    if(!AudioContextClass)return;
    try{
      if(!audioRef.current)audioRef.current=new AudioContextClass();
      await audioRef.current.resume();
      setEnabled(true);
      play();
    }catch{}
  },[enabled,play]);

  return {enabled,toggle,supported:Boolean(typeof window!=='undefined'&&(window.AudioContext||window.webkitAudioContext))};
}

