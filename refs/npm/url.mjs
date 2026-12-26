import fs from 'fs'
const q=JSON.parse(fs.readFileSync(0,'utf8'))
fs.writeSync(1,JSON.stringify(q.map(([s,b])=>{try{const u=b===null?new URL(s):new URL(s,b);return [u.href,u.protocol.slice(0,-1),u.username,u.password,u.hostname,u.port,u.pathname,u.search,u.hash,u.origin]}catch(e){return null}})))
