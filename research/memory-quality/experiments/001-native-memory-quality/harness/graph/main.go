package main

import (
 "bufio"
 "context"
 "encoding/json"
 "flag"
 "fmt"
 "os"
 "time"
 xray "github.com/triageagent-dev/x-ray/v2/pkg/xray"
)
type row struct{ Arm string `json:"arm"`; Repetition int `json:"repetition"`; Mode string `json:"mode"`; Query string `json:"query"`; Anchor string `json:"anchor,omitempty"`; Tool string `json:"tool"`; IDs []string `json:"ids"`; Items any `json:"items"`; LatencyMS float64 `json:"latency_ms"`; Error string `json:"error,omitempty"` }
func main(){url:=flag.String("url","http://127.0.0.1:19383/mcp","Native MCP endpoint");out:=flag.String("out","../results/graph/graph_results.jsonl","Output JSONL");flag.Parse();f,e:=os.Create(*out);if e!=nil{fatal(e)};defer f.Close();w:=bufio.NewWriter(f);defer w.Flush();ctx:=context.Background();c,e:=xray.Connect(ctx,*url,xray.WithToken(os.Getenv("OSS001_MCP_TOKEN")),xray.WithClientInfo("oss-memory-quality-001-graph","graph-v1"));if e!=nil{fatal(e)};defer c.Close();query:="What configuration drift caused cache churn during the Vela rollout, and what stable deployment invariant should prevent recurrence?";emit:=func(v row){b,_:=json.Marshal(v);w.Write(append(b,'\n'));w.Flush()};for rep:=1;rep<=3;rep++{time.Sleep(220*time.Millisecond);t:=time.Now();items,err:=c.Search(ctx,query,xray.WithLimit(10));r:=row{Arm:"GQ-lexical-search",Repetition:rep,Mode:"search",Query:query,Tool:"search_memory",LatencyMS:float64(time.Since(t).Microseconds())/1000,Items:items};for _,it:=range items{r.IDs=append(r.IDs,it.ID)};if err!=nil{r.Error=err.Error()};emit(r);if err!=nil{fatal(err)};time.Sleep(220*time.Millisecond);t=time.Now();ctxItems,err:=c.Context(ctx,"graph-chain-pattern",3);cr:=row{Arm:"GQ-explicit-context",Repetition:rep,Mode:"get_memory_context",Query:query,Anchor:"graph-chain-pattern",Tool:"get_memory_context",LatencyMS:float64(time.Since(t).Microseconds())/1000,Items:ctxItems};for _,it:=range ctxItems{cr.IDs=append(cr.IDs,it.ID)};if err!=nil{cr.Error=err.Error()};emit(cr);if err!=nil{fatal(err)}};fmt.Printf("graph runs complete; search and explicit context over 3 repetitions\n")}
func fatal(e error){fmt.Fprintln(os.Stderr,e);os.Exit(1)}
