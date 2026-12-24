package xray
import("testing";"context";"time")
func TestOSS028DefaultExpiry(t *testing.T){
for kind,days:=range map[string]int{"hypothesis":1,"unknown":7}{
s:=newTestStore()
start:=time.Now()
r,msg:=s.Upsert(context.Background(),"",kind,"public","T","C","","","",nil,nil)
if msg!="" || r.Item.StaleAfter==nil {t.Fatalf("%s: %s or missing deadline",kind,msg)}
delta:=r.Item.StaleAfter.Sub(start)-time.Duration(days)*24*time.Hour
if delta < -time.Second || delta>time.Second {t.Fatalf("%s: unexpected delta %v",kind,delta)}
t.Logf("%s %d day(s)",kind,days)
}}
