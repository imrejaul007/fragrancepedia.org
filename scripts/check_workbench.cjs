// Run from repository root with node scripts/check_workbench.cjs
const assert=require('node:assert/strict');
const code=require('node:fs').readFileSync('learning.py','utf8').split('id="workbench"')[1].split('<script>')[1].split('</script>')[0];
const panels=[7,11,3].map(n=>({inputs:Array.from({length:n},()=>({value:''})),output:{},querySelectorAll(){return this.inputs},querySelector(){return this.output}}))
let update;const buttons=[{},{},{}];const document={getElementById:()=>({querySelectorAll:s=>s==='details'?panels:buttons,addEventListener:(e,f)=>update=f})};
require('node:vm').runInNewContext(code,{document});
buttons[0].onclick();assert.match(panels[0].output.textContent,/150.*155.*5/);
function check(n,values,re){values.forEach((value,i)=>panels[n].inputs[i].value=value);update();assert.match(panels[n].output.textContent,re)}
check(2,['test','0','1'],/undefined/);check(2,['test','100','105'],/5%/);check(2,['test','','105'],/required/);
check(1,['P','A','B','wax','1','odor','day','2026-01-01','A','2026-01-02','B'],/differ/);
buttons[2].onclick(); assert.match(panels[0].output.textContent,/Enter/);