// Copied from lemuria-worlds app/src/shared/spatial/pace.ts.
// A browser lets a page hand over pictures faster than the graphics chip draws them. They pile up, the game runs a second ahead
// of what is seen, and then everything stands still until the pile is gone. So no new picture is begun while two are still waiting.
const MOST=2,PATIENCE=2000;
export class Pace{
 constructor(gl){this.gl=gl;this.line=[]}
 /** May the next picture begin? If not, leave this turn out, time included: the next one covers it. */
 ready(now=performance.now()){const g=this.gl;if(!g.fenceSync||g.isContextLost())return true;
  while(this.line.length&&(g.getSyncParameter(this.line[0].s,g.SYNC_STATUS)===g.SIGNALED||now-this.line[0].at>PATIENCE))g.deleteSync(this.line.shift().s);
  return this.line.length<MOST}
 /** The picture has been handed over. */
 drawn(now=performance.now()){const g=this.gl,s=g.fenceSync&&!g.isContextLost()?g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0):null;if(s){this.line.push({s,at:now});g.flush()}}
}
