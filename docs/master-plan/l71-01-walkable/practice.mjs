// Proposed common practice window: each UTC hour's first ten minutes.
// Device-clock preview only, not authoritative hosted session or attendance.
export function practiceWindow(now=Date.now()){
 if(!Number.isFinite(now))throw new RangeError('Invalid clock');
 const hour=Math.floor(now/3600000)*3600000,end=hour+600000,active=now<end,next=active?end:hour+3600000;
 return {active,sessionId:'resonance-'+new Date(hour).toISOString(),start:hour,end,next,seconds:Math.max(0,Math.ceil((next-now)/1000))};
}
export function clockLabel(seconds){const n=Math.max(0,Math.floor(seconds));return String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0');}
