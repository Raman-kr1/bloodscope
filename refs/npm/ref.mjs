import fs from 'fs'; import semver from 'semver'; import * as Y from 'yaml'; import {CronExpressionParser} from 'cron-parser'
const q=JSON.parse(fs.readFileSync(0,'utf8')); let o
if(q.k==='semver') o=[...q.a.map(([x,y])=>['Less','Equal','Greater'][semver.compare(x,y)+1]),...q.b.map(([r,v])=>{try{return String(new semver.Range(r.replaceAll(', ',' ')).test(v))}catch(e){return 'ERR '+e.message}})]
if(q.k==='cron') o=q.c.map(([e,t])=>{try{return String(CronExpressionParser.parse(e,{currentDate:new Date(t*1000),tz:'UTC'}).next().getTime()/1000)}catch(x){return 'ERR '+x.message}})
const esc=s=>s.replace(/\\/g,'\\\\').replace(/\0/g,'\\0').replace(/\x07/g,'\\a').replace(/\x08/g,'\\b').replace(/\t/g,'\\t').replace(/\n/g,'\\n').replace(/\r/g,'\\r').replace(/\x1b/g,'\\e')
if(q.k==='yaml') o=q.c.map(src=>{try{
  const docs=Y.parseAllDocuments(src,{version:'1.2',uniqueKeys:false,keepSourceTokens:true,strict:true,logLevel:'silent',schema:'failsafe',merge:false}); let r='+STR\n'
  const T={'!!str':1}
  const pr=n=>(n.anchor?' &'+n.anchor:'')+(n.tag&&n.srcToken!==undefined&&n._t?' <'+n.tag+'>':'')
  const w=(n,)=>{ if(n==null||n===undefined){r+='=VAL :\n';return}
    if(Y.isAlias(n)){r+='=ALI *'+n.source+'\n';return}
    const p=(n.anchor?' &'+n.anchor:'')+(n.tag&&!/^tag:yaml.org,2002:(map|seq)$/.test(n.tag)||n.tag&&n.explicitTag?' <'+n.tag+'>':'')
    if(Y.isMap(n)){r+='+MAP'+(n.flow?' {}':'')+p+'\n';for(const i of n.items){w(i.key);w(i.value)}r+='-MAP\n';return}
    if(Y.isSeq(n)){r+='+SEQ'+(n.flow?' []':'')+p+'\n';for(const i of n.items){if(Y.isPair(i)){r+='+MAP {}\n';w(i.key);w(i.value);r+='-MAP\n'}else w(i)}r+='-SEQ\n';return}
    const t={PLAIN:':',QUOTE_DOUBLE:'"',QUOTE_SINGLE:"'",BLOCK_LITERAL:'|',BLOCK_FOLDED:'>'}[n.type]??':'
    r+='=VAL'+p+' '+t+esc(n.source??String(n.value??''))+'\n'}
  for(const d of docs){ if(d.errors.length) return 'ERR '+d.errors[0].message.split('\n')[0]; r+='+DOC'+(d.directives.docStart?' ---':'')+'\n'; w(d.contents); r+='-DOC'+(d.directives.docEnd?' ...':'')+'\n'}
  return r+'-STR\n'}catch(e){return 'ERR '+e.message}})
fs.writeSync(1,JSON.stringify(o))
