package main

import (
	"bufio"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"math/rand"
	"os"
	"path/filepath"
	"time"

	xray "github.com/triageagent-dev/x-ray/v2/pkg/xray"
)

type Cell struct { ID, Kind, Scope, Subject, Title, Content, Confidence string; Tags []string }
type Query struct { QueryID string `json:"query_id"`; Scenario string `json:"scenario"`; Query string `json:"query"` }
type Receipt struct { Arm string `json:"arm"`; ID string `json:"id"`; Status string `json:"status"`; ReturnedID string `json:"returned_id"`; Error string `json:"error,omitempty"` }
type Retrieval struct {
	RunID string `json:"run_id"`; Arm string `json:"arm"`; Repetition int `json:"repetition"`; Order int `json:"order"`; K int `json:"k"`
	QueryID string `json:"query_id"`; Scenario string `json:"scenario"`; Query string `json:"query"`; Tool string `json:"tool"`; Endpoint string `json:"endpoint"`
	StartedAt string `json:"started_at"`; LatencyMS float64 `json:"latency_ms"`; Count int `json:"count"`; IDs []string `json:"ids"`; Items []xray.Item `json:"items"`
	Error string `json:"error,omitempty"`
}
func readJSONL[T any](p string) ([]T,error) { f,e:=os.Open(p); if e!=nil{return nil,e};defer f.Close();var out []T;s:=bufio.NewScanner(f);s.Buffer(make([]byte,4096),4*1024*1024);for s.Scan(){var x T;if e=json.Unmarshal(s.Bytes(),&x);e!=nil{return nil,e};out=append(out,x)};return out,s.Err() }
func writer(p string)(*os.File,*bufio.Writer,error){f,e:=os.Create(p);if e!=nil{return nil,nil,e};return f,bufio.NewWriter(f),nil}
func emit[T any](w *bufio.Writer,x T) error { b,e:=json.Marshal(x);if e!=nil{return e};_,e=w.Write(append(b,'\n'));return e }
func main(){
	url:=flag.String("url","http://127.0.0.1:19383/mcp","Native MCP streamable HTTP endpoint")
	arm:=flag.String("arm","A-lexical-shaping-on","Arm identifier")
	corpusPath:=flag.String("corpus","../datasets/corpus.jsonl","Frozen corpus JSONL")
	queriesPath:=flag.String("queries","../datasets/queries.jsonl","Frozen queries JSONL")
	outdir:=flag.String("out","../results","Output directory")
	reps:=flag.Int("repetitions",3,"Warm query order repetitions")
	seed:=flag.Int64("seed",20261217,"Deterministic query order seed")
	flag.Parse()
	ctx:=context.Background()
	cells,e:=readJSONL[Cell](*corpusPath);if e!=nil{fatal(e)}
	queries,e:=readJSONL[Query](*queriesPath);if e!=nil{fatal(e)}
	if e=os.MkdirAll(*outdir,0755);e!=nil{fatal(e)}
	runID:=fmt.Sprintf("%s-%s",time.Now().UTC().Format("20060102T150405Z"),*arm)
	rc,rw,e:=writer(filepath.Join(*outdir,"ingestion_receipts.jsonl"));if e!=nil{fatal(e)};defer func(){rw.Flush();rc.Close()}()
	rf,rwq,e:=writer(filepath.Join(*outdir,"retrieval_results.jsonl"));if e!=nil{fatal(e)};defer func(){rwq.Flush();rf.Close()}()
	c,e:=xray.Connect(ctx,*url,xray.WithClientInfo("oss-memory-quality-001",runID),xray.WithToken(os.Getenv("OSS001_MCP_TOKEN")),xray.WithTimeout(60*time.Second));if e!=nil{fatal(e)};defer c.Close()
	tools,e:=c.Tools(ctx);if e!=nil{fatal(e)}
	need:=map[string]bool{"upsert_memory":false,"search_memory":false,"fetch_memory":false}
	for _,t:=range tools{if _,ok:=need[t];ok{need[t]=true}}
	for t,ok:=range need{if !ok{fatal(fmt.Errorf("required MCP tool %q is not exposed (tools=%v)",t,tools))}}
	seedErrors:=0
	for _,cell:=range cells{
		time.Sleep(210*time.Millisecond)
		res,err:=c.Upsert(ctx,xray.Write{ID:cell.ID,Kind:cell.Kind,Scope:cell.Scope,Subject:cell.Subject,Title:cell.Title,Content:cell.Content,Confidence:cell.Confidence,Tags:cell.Tags})
		r:=Receipt{Arm:*arm,ID:cell.ID};if err!=nil{r.Error=err.Error()}else{r.Status=res.Status;r.ReturnedID=res.ID};if e=emit(rw,r);e!=nil{fatal(e)}
		if err!=nil{seedErrors++}
	}
	if e=rw.Flush();e!=nil{fatal(e)}
	if seedErrors>0{fatal(fmt.Errorf("%d of %d fixture writes failed; see ingestion receipts",seedErrors,len(cells)))}
	time.Sleep(210*time.Millisecond)
	var all []string;for _,cell:=range cells{all=append(all,cell.ID)}
	fetched,e:=c.Fetch(ctx,all,xray.WithSubject("synthetic-ops"));if e!=nil{fatal(fmt.Errorf("verify fixture fetch: %w",e))};if len(fetched)!=len(cells){fatal(fmt.Errorf("fixture count mismatch: expected=%d fetched=%d",len(cells),len(fetched)))}
	for rep:=1;rep<=*reps;rep++{
		order:=append([]Query(nil),queries...);rand.New(rand.NewSource(*seed+int64(rep))).Shuffle(len(order),func(i,j int){order[i],order[j]=order[j],order[i]})
		for oi,q:=range order{for _,k:=range []int{1,3,5,10}{
			time.Sleep(210*time.Millisecond)
			start:=time.Now();at:=start.UTC().Format(time.RFC3339Nano);items,err:=c.Search(ctx,q.Query,xray.WithLimit(k));lat:=time.Since(start).Seconds()*1000
			row:=Retrieval{RunID:runID,Arm:*arm,Repetition:rep,Order:oi+1,K:k,QueryID:q.QueryID,Scenario:q.Scenario,Query:q.Query,Tool:"search_memory",Endpoint:*url,StartedAt:at,LatencyMS:lat,Count:len(items),Items:items}
			for _,item:=range items{row.IDs=append(row.IDs,item.ID)};if err!=nil{row.Error=err.Error()}
			if e=emit(rwq,row);e!=nil{fatal(e)}
		}}
	}
	if e=rw.Flush();e!=nil{fatal(e)};if e=rwq.Flush();e!=nil{fatal(e)}
	fmt.Printf("run=%s arm=%s seeded=%d queries=%d repetitions=%d tool_names=%v\n",runID,*arm,len(cells),len(queries),*reps,tools)
}
func fatal(e error){fmt.Fprintln(os.Stderr,e);os.Exit(1)}
