package main
import ("encoding/json";"fmt";"os";"regexp";"strings")
func main(){ var c [][]string; json.NewDecoder(os.Stdin).Decode(&c); o:=[]string{}
 for _,x:=range c { re,err:=regexp.Compile(x[1]); if err!=nil { o=append(o,"ERR "+err.Error()); continue }
  if x[0]=="rc" { m:=re.FindStringSubmatchIndex(x[2]); if m==nil { o=append(o,"none"); continue }
   s:=[]string{}; for i:=0;i<len(m);i+=2 { if m[i]<0 { s=append(s,"-") } else { s=append(s,fmt.Sprintf("%d-%d",m[i],m[i+1])) } }; o=append(o,strings.Join(s," ")); continue }
  // first-priority and longest spans; blood documents either depending on engine
  a:=re.FindAllStringIndex(x[2],-1); re.Longest(); b:=re.FindAllStringIndex(x[2],-1)
  f:=func(v [][]int) string { s:=fmt.Sprint(len(v)>0); for _,q:=range v { s+=fmt.Sprintf(" %d-%d",q[0],q[1]) }; return s }
  if f(a)!=f(b) { o=append(o,f(a)+" OR "+f(b)) } else { o=append(o,f(a)) } }
 json.NewEncoder(os.Stdout).Encode(o) }
