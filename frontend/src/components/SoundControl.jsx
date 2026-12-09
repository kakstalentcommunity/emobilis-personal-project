import React from 'react';

export function SoundControl({enabled,toggle,supported,kind}){
  return <button type="button" className="sound-control" onClick={toggle} disabled={!supported} aria-pressed={enabled}>
    <span aria-hidden="true">{enabled?'🔊':'🔈'}</span> {supported?(enabled?'Sound alerts on · turn off':'Enable sound alerts'):'Sound alerts unavailable'}
    <span className="sound-control-hint">{kind==='kitchen'?'New orders':'New orders and ready orders'}</span>
  </button>;
}
