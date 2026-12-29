'use strict';
const mode=11, fields=["Stock strength (%)","Target strength (%)","Final mass in grams"], action="Calculate masses"
const $ = id => document.getElementById(id)
function add(parent, tag, text='') {
  const el = document.createElement(tag)
  el.textContent = text
  parent.append(el)
  return el
}
const form = $('worksheet')
fields.forEach((field,i)=>{
  if(mode===0){
    const [q,...choices]=field.split('|')
    const box=add(form,'fieldset')
    add(box,'legend',q)
    choices.forEach((answer,j)=>{
      const label=add(box,'label')
      const radio=add(label,'input')
      Object.assign(radio,{type:'radio',name:'q'+i,value:String(j),required:true})
      label.append(' '+answer)
    })
    return
  }
  const numeric = mode===3 || mode===11 || ([7,9].includes(mode)&&i>0) || (mode===1&&i>=3)
  const input=add(add(form,'label',field),numeric||/URL|date|Date|CAS/.test(field)?'input':'textarea')
  Object.assign(input,{required:true,name:'q'+i,maxLength:3000})
  if(numeric){
    Object.assign(input,{type:'number',step:'any',min:'0',max:'1000000000000000'})
    if(field.includes('0–5')) Object.assign(input,{max:'5',step:'1'})
    if(field.includes('%')) input.max='100'
  }else if(field.includes('URL')) input.type='url'
  else if(/date/i.test(field)) input.type='date'
})
add(form,'button',action)
add(form,'button','Clear').type='reset'
form.onreset=()=>{ $('result').textContent=''; $('history').replaceChildren() }
const fmt=n=>Number(n.toPrecision(7)).toString()
function calculate(values){
  const [a,b,c,d,e,f]=values.map(Number)
  const [first,second]=values
  switch(mode){
    case 0: return values.filter((v,i)=>Number(v)===i).length+'/3 correct. '+fields.map((q,i)=>'\n'+(i+1)+'. '+q.split('|')[i+1]).join('')
    case 1: return first+' · '+d+' h · '+e+'/5\n'+second+'\nDisclosure — '+values[2]
    case 2: {
      if(!/^[1-9]\d{1,6}-\d{2}-\d$/.test(first)) return 'Use the format 00-00-0 with a nonzero first digit.'
      const digits=first.replaceAll('-','').split('').reverse().map(Number)
      return digits.reduce((n,v,i)=>n+i*v,0)%10===digits[0]?'Check digit matches. Confirm the identity in a reference.':'Check digit mismatch. Recheck the source.'
    }
    case 3: {
      const x=10-Math.abs(a-c)-Math.abs(b-d), y=10-Math.abs(a-e)-Math.abs(b-f)
      return 'A '+x+'/10 · B '+y+'/10. '+(x===y?'Equal fit.':(x>y?'A':'B')+' is closer.')+' Each point of difference costs one point on either scale.'
    }
    case 4: {
      const host=x=>new URL(x).hostname.replace(/^www\./,'')
      if(host(second)===host(values[2])) return 'Both sources use the same host. Find separate reporting.'
      break
    }
    case 5: {
      const age=Math.floor((Date.now()-Date.parse(values[2]))/86400000)
      if(age<0) return 'The check date is in the future.'
      return first+' · '+age+' days since check. '+(age>30?'Refresh the evidence.':'Reconfirm before travel.')+'\n'+values.slice(1).join('\n')
    }
    case 6: {
      const raw=second.split(',').map(s=>s.trim()), r=raw.map(Number)
      if(r.length<2||raw.some(x=>!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(x))||r.some(x=>!Number.isFinite(x)||Math.abs(x)>1e100)) return 'Enter at least two finite decimal readings within range.'
      const mean=r.reduce((x,y)=>x+y,0)/r.length
      return first+' · n = '+r.length+' · mean '+fmt(mean)+' · sample standard deviation '+fmt(Math.sqrt(r.reduce((n,x)=>n+(x-mean)**2,0)/(r.length-1)))
    }
    case 7: case 9: {
      if(c<1e-12||e<1e-12) return 'Both masses must be positive and at least 0.000000000001.'
      const rate=b/c, next=d/e
      return first+' · per '+(mode===7?'kg':'g')+' · '+fmt(rate)+' → '+fmt(next)+' · '+(rate===0?'Percentage undefined for a zero baseline.':fmt((next-rate)/rate*100)+'% change')
    }
    case 10: {
      const numbers=s=>(s.replace(/[٠-٩]/g,x=>String(x.charCodeAt(0)-1632)).match(/\d+/g)||[]).sort().join(',')
      if(!/[\u0600-\u06ff]/.test(values[2])||!/[a-z]/i.test(second))return 'Check the languages of both passages.'
      return (numbers(second)===numbers(values[2])?'Digit groups agree. Confirm units, signs and meaning manually.':'Numeric discrepancy. Hold for translation review.')+'\n'+first+'\n'+values[3]
    }
    case 11: {
      if(!a||!c||b>a) return 'Use positive stock strength and mass. Target cannot exceed stock.'
      const stock=c*(b/a)
      return 'Stock '+fmt(stock)+' g · diluent '+fmt(c-stock)+' g'
    }
  }
  return 'Unverified draft for review\n'+values.map((x,i)=>fields[i]+' — '+x).join('\n')
}
function clean(form){
  return Array.from(form.querySelectorAll('input:not([type=radio]),textarea,input:checked'),el=>el.value.trim())
}
function valid(v){return v.every(x=>x.length>0)}
function web(x){try{const u=new URL(x);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}}
form.onsubmit=event=>{
  event.preventDefault()
  const values=clean(form)
  const result=$('result')
  if(!valid(values)||fields.some((k,i)=>k.includes('URL')&&!web(values[i]))) { result.textContent='Fill each field and use HTTPS links without credentials.'; return }
  result.textContent=calculate(values)
  if(mode===1||mode===0) add($('history'),'li',result.textContent.split('\n')[0]+(mode===1?' · '+values[1]+' · '+values[2]:''))
}
$('correction').onsubmit=event=>{
  event.preventDefault()
  const v=clean(event.currentTarget)
  $('draft').textContent=valid(v)&&web(v[0])?'Correction request · copy to the publication’s contact channel\n'+v.join('\n'):'Add an HTTPS page address and complete both notes.'
}
if($('search')){
  const render=records=>{
    const query=$('search').value.toLowerCase().trim().split(/\s+/)
    const found=records.filter(r=>{
      const hay=[r.title,r.summary,...r.sources.map(s=>s.title),...(r.questions||[]).flatMap(x=>[x.q,x.a])].join(' ').toLowerCase()
      return query.every(word=>hay.includes(word)) && (!$('multi').checked||new Set(r.sources.map(x=>x.url)).size>1)
    })
    $('count').textContent=found.length+' matching records'
    $('matches').replaceChildren()
    for(const r of found){
      const article=add($('matches'),'article')
      add(add(article,'h3'),'a',r.title).href='/'+encodeURIComponent(r.id)
      add(article,'p',r.summary)
      for(const item of r.questions||[]){
        const details=add(article,'details')
        add(details,'summary',item.q)
        add(details,'p',item.a)
      }
      const list=add(article,'ul')
      for(const s of r.sources) if(web(s.url)) add(add(list,'li'),'a',s.title+' · '+s.accessed).href=s.url
    }
  }
  fetch('/reference.json').then(r=>r.json()).then(({records})=>{
    $('search').oninput=$('multi').onchange=()=>render(records)
    render(records)
  }).catch(()=>{$('count').textContent='References unavailable. Open the library from the homepage.'})
}
