import fs from 'fs'; import * as cm from 'commonmark'
const p=new cm.Parser(), r=new cm.HtmlRenderer()
fs.writeSync(1,JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(s=>r.render(p.parse(s)))))
