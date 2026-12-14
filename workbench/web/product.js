import {input} from './inputs.js'
export const theme='dues',title='Membership collections',table='Instalment review',columns=['Membership','Action','Scheduled and received'],start='Import membership dues',intro='Use the CiviCRM extension export and the matching GBP event list. Confirm minimum fees against contracts before making decisions. No payment or membership changes are sent.'
export function fields(root,d,change){
 input(root,'CiviCRM export','file','',text=>{let m=JSON.parse(text);d.members=Array.isArray(m)?m:m.values;d.events=[];change()})
 input(root,'Payment events','file','',text=>{d.events=JSON.parse(text);change()})
 input(root,'Statement date','date',d.as_of,v=>{d.as_of=v;change()})
 input(root,'Grace days','number',d.grace||5,v=>{d.grace=v;change()})
}
export function stage(root,j,{el}){
 el(root,'h2','Renewal calendar')
 for(let r of j.result.renewals.slice(0,6)){let d=el(root,'div');el(d,'small',r.end+' · '+r.membership);el(d,'b','£'+(r.pence/100).toFixed(2))}
 if(!j.result.renewals.length)el(root,'p','No upcoming terms ending within 90 days.')
}
export function inspect(root,row,j,{el}){
 el(root,'small','Provider events')
 for(let e of row.events){let line=el(root,'div','','transaction');el(line,'span',e.date+' · '+e.kind);el(line,'strong','£'+(e.pence/100).toFixed(2))}
 if(row.action&&row.action!=='None')el(root,'b',row.action)
}
