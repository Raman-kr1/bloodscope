local real={}; for k,v in pairs(_G) do real[k]=v end
local function copy(t) local r={}; for k,v in pairs(t) do r[k]=v end; return r end
for line in io.lines() do
  local src=line:gsub('%x%x',function(h) return string.char(tonumber(h,16)) end)
  local out={}; local env={}
  for _,k in ipairs{'type','tostring','tonumber','next','pairs','ipairs','select','unpack','rawget','rawset','rawequal','getmetatable','setmetatable','assert','error','pcall','xpcall'} do env[k]=real[k] end
  env.string=string; env.table=copy(table); env.math=copy(math); env._G=env; env._VERSION=_VERSION
  env.print=function(...) local t={}; for i=1,select('#',...) do t[i]=tostring((select(i,...))) end; out[#out+1]=table.concat(t,'\t') end
  local tail; local f,e=loadstring(src,'=s')
  if not f then tail='ERROR '..e else setfenv(f,env)
    debug.sethook(function() error('HANG') end,'',3000000)
    local ok,e=pcall(f); debug.sethook(); tail=ok and 'OK' or 'ERROR '..tostring(e) end
  out[#out+1]=tail
  io.write((table.concat(out,'\n'):gsub('.',function(c) return string.format('%02x',c:byte()) end)),'\n')
end
